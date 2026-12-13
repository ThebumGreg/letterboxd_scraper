"""Offload batches: move a folder of the library to another share (the NAS), exactly as the files are, a few at a time, at night.

A batch is a source share + folder, a destination share and the built-in **Move only** profile. Creating one approves every eligible file with that
profile (a byte-for-byte copy: no re-encode, no Dolby Vision change, no audio or track change, no extra versions) and files it under the batch. The
approved files are NOT queued by the normal paths (`migrate.release_throttled` and `queue_approved` skip them): only `tick` releases them, a few at a time,
and only while the night window is open, nothing is paused, nobody is watching Jellyfin and the destination has room. Every finished copy then goes through
the normal verify gate (`gate.py`; it also wants the snapshot confirmation of the batch) and the normal "Approve deletion" step. Nothing here deletes a file.

A **pilot** batch takes a handful of titles spread over the folder's sizes, stops when they are done (status `review`) and waits for a person to release the rest.
Files that have an exact duplicate, need a manual review or are already approved for something else are left out and counted, never moved silently.
"""
import csv
import io
import logging
import time
from datetime import datetime, timedelta

from synchub import db, jobs, settings, storage
from synchub.library import migrate, store
from synchub.library import vocab as v

logger = logging.getLogger(__name__)

ACTIVE = ("queued", "running", "needs_review")
STATUSES = ("running", "paused", "review", "done", "stopped")
PILOT_DEFAULT = 5
PILOT_MAX = 10
PLAYING_CACHE_SECONDS = 60
_playing_cache = {"at": 0.0, "value": False}


class OffloadError(ValueError):
    pass


# ---- the rules that decide whether anything may start now

def _minutes(text, default):
    try:
        hours, minutes = str(text).split(":")
        return int(hours) * 60 + int(minutes)
    except (TypeError, ValueError):
        return default


def window_state(conn, now=None):
    """{"on", "open", "night", "start", "end"}: whether the night window is open at `now` (a naive local time), and the date the window opened (the night's key)."""
    now = now or datetime.now()
    start, end = settings.get("offload_window_start", conn=conn), settings.get("offload_window_end", conn=conn)
    a, b = _minutes(start, 22 * 60), _minutes(end, 90)
    on = settings.get("offload_window_on", conn=conn) == "1" and a != b
    cur = now.hour * 60 + now.minute
    if not on:
        return {"on": False, "open": True, "night": now.date().isoformat(), "start": start, "end": end}
    if a < b:
        is_open, night = a <= cur < b, now.date()
    else:                                                    # the window runs past midnight
        is_open, night = (cur >= a or cur < b), (now.date() if cur >= a else now.date() - timedelta(days=1))
    return {"on": True, "open": is_open, "night": night.isoformat(), "start": start, "end": end}


def jellyfin_playing(conn):
    """True when someone is watching something on Jellyfin (a question asked at most once a minute). A Jellyfin that cannot be asked counts as quiet."""
    if settings.get("offload_pause_playing", conn=conn) != "1" or settings.get("disable_jellyfin_connection", conn=conn) == "1":
        return False
    if time.monotonic() - _playing_cache["at"] < PLAYING_CACHE_SECONDS:
        return _playing_cache["value"]
    value = False
    try:
        from synchub.clients.jellyfin import JellyfinClient
        value = any(isinstance(s, dict) and s.get("NowPlayingItem") for s in JellyfinClient().sessions(active_within=300) or [])
    except Exception as exc:
        logger.debug(f"[offload] could not ask Jellyfin who is watching: {exc}")
    _playing_cache.update(at=time.monotonic(), value=value)
    return value


def root_free_bytes(conn, root_name):
    """The most free space any online worker reports for a share, or None when none does."""
    from synchub import workers
    best = None
    for w in workers.list_all(conn):
        info = ((w.get("status") or {}).get("roots") or {}).get(root_name)
        if w.get("online") and isinstance(info, dict) and info.get("ok") is True and isinstance(info.get("free_bytes"), (int, float)):
            best = max(best or 0, info["free_bytes"])
    return best


def concurrency(conn):
    try:
        return max(1, min(2, int(settings.get("offload_concurrency", conn=conn))))
    except (TypeError, ValueError):
        return 1


def night_cap_bytes(conn):
    try:
        return max(0, int(settings.get("offload_gb_per_night", conn=conn))) * 10 ** 9
    except (TypeError, ValueError):
        return 0


def active_jobs(conn):
    return conn.execute("SELECT COUNT(*) FROM job j JOIN library_file f ON f.id = j.ref_id WHERE j.ref_type = 'library_file' AND j.status IN ('queued', 'running', 'needs_review') "
                        "AND f.offload_batch_id IS NOT NULL").fetchone()[0]


def night_bytes(conn, night):
    return conn.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM library_file WHERE offload_night = ?", (night,)).fetchone()[0]


def why_not_now(conn, now=None):
    """[reason, ...] the offload may not start another file right now; empty when it may. (Playing is asked last: it is the only one that needs the network.)"""
    reasons = []
    if settings.get("offload_paused", conn=conn) == "1":
        reasons.append("The offload is paused (switch on the Offload page).")
    state = window_state(conn, now)
    if not state["open"]:
        reasons.append(f"Outside the night window ({state['start']} to {state['end']}).")
    if not reasons and jellyfin_playing(conn):
        reasons.append("Someone is watching Jellyfin.")
    return reasons


# ---- choosing the files

def move_only_id(conn):
    r = conn.execute("SELECT id FROM conversion_profile WHERE move_only = 1 AND builtin = 1 AND name = 'Move only' ORDER BY id LIMIT 1").fetchone()
    if r is None:
        raise OffloadError("The built-in Move only profile is missing.")
    return r["id"]


def eligible(conn, source_root, folder=""):
    """(files that can be moved, {reason: count} for those that cannot) among the Library files of a share under a folder."""
    folder = v.clean_relative(folder)
    rows = [dict(r) for r in conn.execute(
        "SELECT id, file_name, relative_path, size_bytes, approval_status, review_status, analysis_status, migration_status, missing_since, unreadable_reason, duplicate_status, offload_batch_id, "
        "recommended_action, base_action FROM library_file WHERE root_name = ? ORDER BY id", (source_root,)) if v.under(r["relative_path"], folder)]
    ok, skipped = [], {}

    def skip(why):
        skipped[why] = skipped.get(why, 0) + 1
    for r in rows:
        action = r["recommended_action"] if r["recommended_action"] in v.MIGRATABLE_ACTIONS else r["base_action"]
        if r["offload_batch_id"]:
            skip("already in an offload batch")
        elif r["missing_since"] or r["unreadable_reason"]:
            skip("missing or unreadable")
        elif r["migration_status"] == v.MIGRATION_COMPLETED:
            skip("already copied")
        elif r["approval_status"] != v.APPROVAL_PENDING:
            skip("already decided on the Library page")
        elif r["analysis_status"] != v.ANALYSIS_COMPLETED:
            skip("not analysed yet (scan the share first)")
        elif r["review_status"] == v.REVIEW_MANUAL:
            skip("needs a manual review first")
        elif r["duplicate_status"] in (v.DUP_PRIMARY, v.DUP_OTHER, v.DUP_INCOMPLETE):
            skip("has an exact duplicate (resolve duplicates first)")
        elif action not in v.MIGRATABLE_ACTIONS:
            skip("nothing to copy for it")
        else:
            ok.append(r)
    return ok, skipped


def pilot_pick(items, count):
    """`count` files spread evenly over the folder's sizes (smallest to largest), so a pilot is a fair sample and not just the first ones found."""
    count = max(1, min(PILOT_MAX, int(count)))
    ordered = sorted(items, key=lambda r: (r["size_bytes"] or 0, r["id"]))
    if len(ordered) <= count:
        return ordered
    return [ordered[round(i * (len(ordered) - 1) / (count - 1))] if count > 1 else ordered[len(ordered) // 2] for i in range(count)]


def preview(conn, source_root, folder="", pilot=True, count=PILOT_DEFAULT):
    items, skipped = eligible(conn, source_root, folder)
    chosen = pilot_pick(items, count) if pilot else items
    return {"eligible": len(items), "eligible_bytes": sum(r["size_bytes"] or 0 for r in items), "skipped": skipped,
            "chosen": [{"id": r["id"], "file_name": r["file_name"], "path": r["relative_path"], "size_bytes": r["size_bytes"] or 0} for r in chosen[:50]],
            "chosen_count": len(chosen), "chosen_bytes": sum(r["size_bytes"] or 0 for r in chosen)}


# ---- batches

def _approve(conn, batch_id, rows, by, profile_id):
    done, failed = 0, []
    for r in rows:
        try:
            store.set_approval(conn, r["id"], v.APPROVAL_APPROVED, by, action=v.ACTION_COPY_RENAME, profile_id=profile_id, note=f"Offload batch {batch_id}")
        except (ValueError, v.StateError) as exc:
            failed.append((r["id"], str(exc)))
            continue
        conn.execute("UPDATE library_file SET offload_batch_id = ? WHERE id = ?", (batch_id, r["id"]))
        done += 1
    return done, failed


def create_batch(conn, name, source_root, folder, dest_root, by, pilot=True, count=PILOT_DEFAULT):
    """Makes a batch and approves its files with the Move only profile. Returns {"id", "files", "skipped", "failed"}. Raises OffloadError."""
    name = (name or "").strip() or f"Offload {source_root}"
    source, dest = storage.by_name(conn, source_root), storage.by_name(conn, dest_root)
    if source is None or dest is None:
        raise OffloadError("Choose a source share and a destination share from the Storage page.")
    if source["id"] == dest["id"]:
        raise OffloadError("The source and the destination are the same share.")
    folder = v.clean_relative(folder)
    items, skipped = eligible(conn, source["name"], folder)
    if not items:
        raise OffloadError("There is nothing to move there: " + ("; ".join(f"{n} {why}" for why, n in skipped.items()) or "no files were found. Scan the share first."))
    chosen = pilot_pick(items, count) if pilot else items
    store.begin(conn)
    batch_id = conn.execute("INSERT INTO offload_batch (name, source_root, folder, dest_root, profile_id, status, pilot_limit, created_at, created_by) VALUES (?, ?, ?, ?, ?, 'running', ?, ?, ?)",
                            (name, source["name"], folder, dest["name"], move_only_id(conn), len(chosen) if pilot else None, db.now(), by)).lastrowid
    done, failed = _approve(conn, batch_id, chosen, by, move_only_id(conn))
    if not done:
        conn.execute("DELETE FROM offload_batch WHERE id = ?", (batch_id,))
        raise OffloadError("No file could be approved: " + (failed[0][1] if failed else "unknown reason"))
    logger.info(f"[offload] batch {batch_id} '{name}' made by {by}: {done} file(s) {'(pilot)' if pilot else ''} {source['name']}:{folder or '/'} -> {dest['name']}")
    return {"id": batch_id, "files": done, "skipped": skipped, "failed": [{"id": i, "why": w} for i, w in failed]}


def get(conn, batch_id):
    r = conn.execute("SELECT * FROM offload_batch WHERE id = ?", (batch_id,)).fetchone()
    if r is None:
        raise OffloadError("There is no such batch.")
    return dict(r)


def release_rest(conn, batch_id, by):
    """After a pilot: adds every other eligible file of the folder to the batch and lets the batch run. Returns how many files were added."""
    batch = get(conn, batch_id)
    if batch["status"] not in ("review", "running", "paused"):
        raise OffloadError("This batch is finished or stopped.")
    items, _ = eligible(conn, batch["source_root"], batch["folder"])
    store.begin(conn)
    added, _failed = _approve(conn, batch_id, items, by, batch["profile_id"])
    conn.execute("UPDATE offload_batch SET pilot_limit = NULL, status = 'running', finished_at = NULL WHERE id = ?", (batch_id,))
    logger.info(f"[offload] batch {batch_id}: {by} released the rest ({added} more file(s))")
    return added


def set_status(conn, batch_id, status):
    if status not in ("running", "paused", "stopped"):
        raise OffloadError("Unknown action.")
    batch = get(conn, batch_id)
    if batch["status"] in ("done",) or (batch["status"] == "stopped" and status != "running"):
        raise OffloadError("This batch is already finished.")
    if status == "running" and batch["status"] == "review":
        raise OffloadError("Check the pilot, then release the rest.")
    conn.execute("UPDATE offload_batch SET status = ? WHERE id = ?", (status, batch_id))
    if status == "stopped":                                  # files that were approved but never started go back to undecided; running jobs finish on their own
        for r in conn.execute("SELECT id FROM library_file WHERE offload_batch_id = ? AND migration_status = 'pending'", (batch_id,)).fetchall():
            migrate.cancel_waiting(conn, r["id"])
            try:
                store.set_approval(conn, r["id"], v.APPROVAL_PENDING, "offload")
            except (ValueError, v.StateError):
                continue
            conn.execute("UPDATE library_file SET offload_batch_id = NULL, offload_queued_at = NULL, offload_night = NULL WHERE id = ?", (r["id"],))


def confirm_snapshot(conn, batch_id, by):
    """A person says they took a snapshot of the destination after this batch's copies were verified. The verify gate waits for this (gate.py)."""
    batch = get(conn, batch_id)
    done = conn.execute("SELECT COUNT(*) FROM library_file WHERE offload_batch_id = ? AND migration_status = 'completed'", (batch_id,)).fetchone()[0]
    if not done:
        raise OffloadError("Nothing in this batch has been copied yet.")
    conn.execute("UPDATE offload_batch SET snapshot_confirmed_at = ?, snapshot_confirmed_by = ? WHERE id = ?", (db.now(), by, batch["id"]))
    logger.info(f"[offload] batch {batch_id}: {by} confirmed a snapshot")


def retry_failed(conn, batch_id, cfg):
    """Queues the batch's failed files again right away (a person pressed the button; the worker still takes them one at a time). Returns how many."""
    batch = get(conn, batch_id)
    n = 0
    for r in conn.execute("SELECT id FROM library_file WHERE offload_batch_id = ? AND migration_status = 'failed'", (batch_id,)).fetchall():
        try:
            n += 1 if migrate.queue(conn, r["id"], cfg, "offload retry", force=True, dest_root=batch["dest_root"]) is not None else 0
        except ValueError as exc:
            logger.warning(f"[offload] retry of file {r['id']} failed: {exc}")
    return n


# ---- the nightly release

def _pending_rows(conn, batch_id):
    return conn.execute(
        """SELECT id, size_bytes FROM library_file WHERE offload_batch_id = ? AND approval_status = 'approved' AND migration_status = 'pending' AND migration_cancelled_at IS NULL
             AND missing_since IS NULL AND id NOT IN (SELECT ref_id FROM job WHERE ref_type = 'library_file' AND status IN ('queued', 'running', 'needs_review')) ORDER BY id""",
        (batch_id,)).fetchall()


def settle(conn, batch):
    """Moves a running batch to `review` (pilot finished) or `done` (everything finished) when nothing is left to start or running."""
    if batch["status"] != "running":
        return
    left = conn.execute("SELECT COUNT(*) FROM library_file WHERE offload_batch_id = ? AND migration_status IN ('pending', 'in_progress') AND migration_cancelled_at IS NULL", (batch["id"],)).fetchone()[0]
    if left:
        return
    status = "review" if batch["pilot_limit"] else "done"
    conn.execute("UPDATE offload_batch SET status = ?, finished_at = ? WHERE id = ?", (status, db.now(), batch["id"]))
    logger.info(f"[offload] batch {batch['id']} '{batch['name']}' is {status}")


def tick(conn, cfg, now=None):
    """Releases the next files of the running batches as jobs, when the rules allow (see why_not_now). Returns how many jobs were made. Call it at every worker poll."""
    batches = [dict(r) for r in conn.execute("SELECT * FROM offload_batch WHERE status = 'running' ORDER BY id")]
    if not batches:
        return 0
    for batch in batches:
        settle(conn, batch)
    batches = [b for b in batches if conn.execute("SELECT status FROM offload_batch WHERE id = ?", (b["id"],)).fetchone()["status"] == "running"]
    room = concurrency(conn) - active_jobs(conn)
    if not batches or room <= 0 or not any(_pending_rows(conn, b["id"]) for b in batches) or why_not_now(conn, now):
        return 0
    night, cap, reserve = window_state(conn, now)["night"], night_cap_bytes(conn), int(settings.get("offload_reserve_gb", conn=conn) or 0) * 10 ** 9
    used, made = night_bytes(conn, night), 0
    for batch in batches:
        free = root_free_bytes(conn, batch["dest_root"])
        for r in _pending_rows(conn, batch["id"]):
            size = r["size_bytes"] or 0
            if room <= 0 or (cap and used and used + size > cap):
                return made
            if free is not None and free - size < reserve:
                logger.warning(f"[offload] batch {batch['id']}: {batch['dest_root']} has too little free space for the next file; waiting")
                break
            job_id = migrate.queue(conn, r["id"], cfg, f"offload batch {batch['id']}", dest_root=batch["dest_root"])
            if job_id is None:
                continue
            job = jobs.get(conn, job_id)
            if (job["plan"] or {}).get("op") != "copy":          # the Move only profile only ever copies; anything else is a bug, never a conversion
                jobs.cancel(conn, job_id, "offload")
                logger.error(f"[offload] job {job_id} was not a plain copy and was cancelled")
                continue
            conn.execute("UPDATE library_file SET offload_queued_at = ?, offload_night = ? WHERE id = ?", (db.now(), night, r["id"]))
            used, room, made = used + size, room - 1, made + 1
            free = free - size if free is not None else None
    return made


# ---- what the page shows

def _batch_counts(conn, batch):
    rows = conn.execute(
        """SELECT f.id, f.size_bytes, f.migration_status, f.migration_cancelled_at, f.source_delete_status, f.gate_status, f.delete_approved_at,
                  (SELECT status FROM job WHERE ref_type = 'library_file' AND ref_id = f.id ORDER BY id DESC LIMIT 1) AS job_status
           FROM library_file f WHERE f.offload_batch_id = ?""", (batch["id"],)).fetchall()
    c = {"files": len(rows), "bytes": sum(r["size_bytes"] or 0 for r in rows), "waiting": 0, "queued": 0, "running": 0, "copied": 0, "copied_bytes": 0, "failed": 0, "cancelled": 0,
         "deleted": 0, "gate_passed": 0, "gate_blocked": 0, "gate_failed": 0, "approved_delete": 0}
    for r in rows:
        if r["migration_status"] == "completed":
            c["copied"] += 1
            c["copied_bytes"] += r["size_bytes"] or 0
        elif r["migration_status"] == "failed":
            c["failed"] += 1
        elif r["migration_cancelled_at"]:
            c["cancelled"] += 1
        elif r["job_status"] == "running":
            c["running"] += 1
        elif r["job_status"] in ("queued", "needs_review"):
            c["queued"] += 1
        else:
            c["waiting"] += 1
        if r["source_delete_status"] == "deleted":
            c["deleted"] += 1
        elif r["migration_status"] == "completed":
            key = {"passed": "gate_passed", "blocked": "gate_blocked", "failed": "gate_failed"}.get(r["gate_status"])
            if key:
                c[key] += 1
            c["approved_delete"] += 1 if r["delete_approved_at"] else 0
    return c


def overview(conn, now=None):
    state = window_state(conn, now)
    cap = night_cap_bytes(conn)
    out = {"paused": settings.get("offload_paused", conn=conn) == "1", "window": state, "concurrency": concurrency(conn), "cap_gb": cap // 10 ** 9,
           "night_gb": round(night_bytes(conn, state["night"]) / 1e9, 1), "active": active_jobs(conn), "reasons": why_not_now(conn, now),
           "settings": {k: settings.get(k, conn=conn) for k in ("offload_paused", "offload_window_on", "offload_window_start", "offload_window_end", "offload_concurrency",
                                                              "offload_gb_per_night", "offload_pause_playing", "offload_reserve_gb", "hold_days_copy", "source_delete_after_days")},
           "batches": []}
    for r in conn.execute("SELECT * FROM offload_batch ORDER BY id DESC"):
        b = dict(r)
        free = root_free_bytes(conn, b["dest_root"])
        b.update(counts=_batch_counts(conn, b), dest_free_gb=round(free / 1e9) if free is not None else None)
        out["batches"].append(b)
    out["roots"] = [{"name": r["name"], "label": r.get("label") or r["name"]} for r in storage.list_all(conn)]
    return out


def inventory(conn):
    """What is on each share by top folder: files, size, and how many are already in a batch, copied, or have an exact duplicate (the TFiles inventory)."""
    rows = conn.execute(
        """SELECT root_name, CASE WHEN instr(relative_path, '/') > 0 THEN substr(relative_path, 1, instr(relative_path, '/') - 1) ELSE '' END AS top,
                  COUNT(*) AS files, COALESCE(SUM(size_bytes), 0) AS bytes, SUM(offload_batch_id IS NOT NULL) AS in_batch, SUM(migration_status = 'completed') AS copied,
                  SUM(duplicate_status IN (?, ?)) AS duplicates, SUM(analysis_status != ?) AS not_analysed, SUM(missing_since IS NOT NULL) AS missing
           FROM library_file GROUP BY root_name, top ORDER BY root_name, bytes DESC""", (v.DUP_PRIMARY, v.DUP_OTHER, v.ANALYSIS_COMPLETED)).fetchall()
    return [{"root": r["root_name"], "folder": r["top"] or "(top level)", "files": r["files"], "gb": round(r["bytes"] / 1e9, 1), "in_batch": r["in_batch"] or 0, "copied": r["copied"] or 0,
             "duplicates": r["duplicates"] or 0, "not_analysed": r["not_analysed"] or 0, "missing": r["missing"] or 0} for r in rows]


def report_csv(conn, batch_id):
    """The per-title log of one batch as CSV text."""
    get(conn, batch_id)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["file", "source", "size_gb", "copy", "destination", "verified_by", "gate", "gate_message", "original", "delete_approved", "error"])
    for r in conn.execute("SELECT * FROM library_file WHERE offload_batch_id = ? ORDER BY id", (batch_id,)):
        writer.writerow([r["file_name"], f"{r['root_name']}:{r['relative_path']}", round((r["size_bytes"] or 0) / 1e9, 3), r["migration_status"], r["migration_destination_path"] or "",
                         r["migration_verification_status"] or "", r["gate_status"] or "", r["gate_message"] or "", r["source_delete_status"] or "", r["delete_approved_at"] or "",
                         r["migration_last_error"] or ""])
    return out.getvalue()
