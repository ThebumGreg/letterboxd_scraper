"""The verify gate: everything that must be true before an original is deleted.

A finished copy or conversion is judged from the record its job left behind (the sizes, the hash the worker computed while writing, what ffprobe and the
decoder saw in the new file, the quality score), plus what Jellyfin lists now. Every check ends in one of four states:

- ok: it passed;
- fail: it cannot be fixed by waiting, so the source is kept and the file shows under "Needs you";
- pending: something that may still happen (Jellyfin has not listed the new file yet); the source waits;
- skipped: it does not apply, or cannot be measured here (for example a score for an HDR picture); it is shown, and blocks nothing unless the setting says so.

The result (passed, blocked or failed) is saved on the file and every change of result is added to `library_verification`, so there is one record of
what was checked and when. A plain copy needs no separate picture check: the worker hashed the source while reading it and the new file after writing
it back (cache dropped), so equal hashes mean the same streams. The delete job on the worker repeats the size and hash check and the "source is
still the file that was copied" check when it runs.
"""
import json

from synchub import db, settings, storage

DURATION_TOLERANCE = 1.0           # seconds, or half a percent of the film, whichever is more: the same rule the worker applies to a converted file
TINY_SHARE = 0.02                  # a converted file under this share of the original is not believable
GROWTH_ALLOWED = 1.05              # a converted file may not be bigger than the original by more than this (an added compatible audio track costs a little)
FULL_DECODE = "Full Decode Passed"  # agent/media_analysis.INT_FULL: the worker's word for "the whole file was decoded without an error"
OK, FAIL, PENDING, SKIPPED = "ok", "fail", "pending", "skipped"


def _setting(conn, key):
    return settings.get(key, conn=conn)


def _check(name, status, detail):
    return {"name": name, "status": status, "detail": detail}


def _json(value):
    try:
        return json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return None


def finished_job(conn, record_id):
    """The newest finished migration job of a record: (job row as a dict, result dict). Both are empty when there is none."""
    row = conn.execute("SELECT id, plan, result FROM job WHERE ref_type = 'library_file' AND ref_id = ? AND status = 'done' ORDER BY id DESC LIMIT 1", (record_id,)).fetchone()
    if row is None:
        return {}, {}
    result = _json(row["result"])
    return {"id": row["id"], "plan": _json(row["plan"]) or {}}, result if isinstance(result, dict) else {}


def evaluate(conn, rec):
    """Runs every check for one library file whose copy or conversion is finished. Returns {"result", "checks", "message", "job_id"}; nothing is saved."""
    job, result = finished_job(conn, rec["id"])
    how = rec.get("migrated_how")
    checks = []

    # ---- the migration itself
    if rec.get("migration_status") != "completed" or how not in ("copy", "convert") or not rec.get("migration_destination_path") or ":" not in rec["migration_destination_path"]:
        checks.append(_check("copied", FAIL, "There is no finished copy or conversion of this file on record."))
        return _outcome(checks, job)
    checks.append(_check("copied", OK, f"A {how} finished and was recorded at {rec['migration_destination_path']}."))
    if rec.get("migrated_source_revision") != rec.get("source_revision"):
        checks.append(_check("source_unchanged", FAIL, "The original changed after it was copied, so the copy is not of this file any more."))
    else:
        checks.append(_check("source_unchanged", OK, "The original is the file that was copied."))
    if rec.get("missing_since"):
        checks.append(_check("source_present", SKIPPED, "The original is already gone from its share."))

    # ---- the destination was written whole, and read back
    if not job or not result:
        checks.append(_check("written", FAIL, "The job's result is not on record, so nothing can be proved about the new file."))
        return _outcome(checks, job)
    digest, size = rec.get("migrated_dest_sha256"), rec.get("migrated_dest_size")
    if result.get("verified") != "sha256" or not digest or result.get("sha256") != digest:
        checks.append(_check("hash", FAIL, "The new file was checked by size only (the worker's verify setting is 'size'), or its hash is missing. Only a hash read back from the destination counts."))
    elif not size or result.get("bytes") != size:
        checks.append(_check("hash", FAIL, "The size on record does not match what the worker wrote."))
    else:
        checks.append(_check("hash", OK, f"The new file was read back after writing and its sha256 matches ({size:,} bytes)."))

    if how == "convert":
        checks.extend(_convert_checks(conn, rec, result))

    checks.extend(_offload_checks(conn, rec, result))
    checks.append(_jellyfin_check(conn, rec))
    return _outcome(checks, job, dest=(rec["migration_destination_path"], size, digest))


def _offload_checks(conn, rec, result):
    """Extra checks for a file moved by an offload batch: a person must have confirmed a snapshot of the destination taken after the copies were verified
    (the original is the only other copy until then), and a source that has other hard links is reported (deleting it frees no space until they go)."""
    if not rec.get("offload_batch_id"):
        return []
    checks = []
    batch = conn.execute("SELECT name, snapshot_confirmed_at FROM offload_batch WHERE id = ?", (rec["offload_batch_id"],)).fetchone()
    if batch is None or not batch["snapshot_confirmed_at"]:
        checks.append(_check("snapshot", PENDING, "Waiting for you to confirm a snapshot of the NAS taken after this batch was verified (Library > Offload)."))
    else:
        checks.append(_check("snapshot", OK, f"A snapshot was confirmed on {batch['snapshot_confirmed_at']}."))
    links = result.get("source_links")
    if isinstance(links, int) and links > 1:
        checks.append(_check("links", SKIPPED, f"The original has {links} hard links (a download client may still seed it), so deleting this name frees no space until the others are gone."))
    return checks


def _convert_checks(conn, rec, result):
    out, checks = result.get("output") or {}, []
    source_bytes, out_bytes = result.get("source_bytes"), result.get("bytes")
    # size sanity
    if not source_bytes or not out_bytes:
        checks.append(_check("size", FAIL, "The sizes of the original and the new file are not on record."))
    elif out_bytes < source_bytes * TINY_SHARE:
        checks.append(_check("size", FAIL, f"The new file is only {out_bytes / source_bytes:.1%} of the original: too small to be the whole film."))
    elif out_bytes > source_bytes * GROWTH_ALLOWED:
        checks.append(_check("size", FAIL, f"The new file ({out_bytes:,} bytes) is bigger than the original ({source_bytes:,})."))
    else:
        checks.append(_check("size", OK, f"The new file is {out_bytes / source_bytes:.0%} of the original."))
    # length
    wanted, got = rec.get("duration_seconds"), out.get("duration")
    if not wanted or got is None:
        checks.append(_check("duration", FAIL, "The length of the original or of the new file is not on record."))
    elif abs(got - wanted) > max(DURATION_TOLERANCE, wanted * 0.005):
        checks.append(_check("duration", FAIL, f"The new file is {got:.0f} s long and the original {wanted:.0f} s."))
    else:
        checks.append(_check("duration", OK, f"Both are {got:.0f} s long (within the allowed difference)."))
    # layout: the worker refused a conversion whose tracks were not as planned, so what is on record must show a video and audio track
    if (out.get("video") or 0) < 1 or (out.get("audio") or 0) < 1:
        checks.append(_check("streams", FAIL, f"The new file has {out.get('video') or 0} video and {out.get('audio') or 0} audio track(s)."))
    else:
        checks.append(_check("streams", OK, f"{out['video']} video, {out['audio']} audio and {out.get('subtitle') or 0} subtitle track(s), as planned."))
    # decode
    if _setting(conn, "gate_full_decode") == "1":
        status = out.get("integrity")
        if status == FULL_DECODE:
            checks.append(_check("decode", OK, "The whole new file was decoded without an error."))
        else:
            checks.append(_check("decode", FAIL, f"The new file was not decoded all the way through ({status or 'no decode check on record'}). Run a damage check on it, or convert it again."))
    else:
        checks.append(_check("decode", SKIPPED, "A full decode is not required (Options)."))
    # quality score
    info = result.get("vmaf") or {}
    mean = info.get("mean")
    if mean is None:
        why = info.get("skipped") or "no score was measured for this conversion"
        checks.append(_check("quality", FAIL if _setting(conn, "gate_require_vmaf") == "1" else SKIPPED, f"No quality score: {why}."))
    else:
        from synchub import compression_test
        verdict = compression_test.verdict_for(mean, info.get("min"), info.get("floor"), compression_test.margin(conn))
        if verdict == "pass":
            checks.append(_check("quality", OK, f"Quality score (VMAF) {mean:.1f}, worst part {info.get('min', mean):.1f}; the floor is {info.get('floor'):g}."))
        else:
            label = "Borderline" if verdict == "borderline" else "Under the floor"
            checks.append(_check("quality", FAIL, f"{label}: quality score (VMAF) {mean:.1f}, worst part {info.get('min', mean):.1f}, the floor is {info.get('floor'):g}."))
    return checks


def _jellyfin_check(conn, rec):
    if _setting(conn, "gate_require_jellyfin") != "1":
        return _check("jellyfin", SKIPPED, "Jellyfin does not have to list the new file (Options).")
    dest_root, dest_rel = rec["migration_destination_path"].split(":", 1)
    root = storage.by_name(conn, dest_root)
    path = storage.to_app_path(root, dest_rel) if root else None
    if not path:
        return _check("jellyfin", SKIPPED, f"The share '{dest_root}' has no Jellyfin path on the Storage page, so Jellyfin's list cannot be compared.")
    if not conn.execute("SELECT 1 FROM src_jellyfin_item WHERE removed_at IS NULL AND path IS NOT NULL LIMIT 1").fetchone():
        return _check("jellyfin", PENDING, "SyncHub has no list of Jellyfin's items yet (run a Jellyfin sync).")
    found = conn.execute("SELECT 1 FROM src_jellyfin_item WHERE removed_at IS NULL AND lower(path) = lower(?) LIMIT 1", (path,)).fetchone()
    if found:
        return _check("jellyfin", OK, "Jellyfin lists the new file.")
    return _check("jellyfin", PENDING, f"Jellyfin does not list {path} yet. Scan the library, then it is checked again.")


def _outcome(checks, job, dest=None):
    failed = [c for c in checks if c["status"] == FAIL]
    pending = [c for c in checks if c["status"] == PENDING]
    result = "failed" if failed else "blocked" if pending else "passed"
    message = {"failed": "; ".join(c["detail"] for c in failed)[:500], "blocked": "; ".join(c["detail"] for c in pending)[:500],
               "passed": "Every check passed."}[result]
    return {"result": result, "checks": checks, "message": message, "job_id": job.get("id") if job else None, "dest": dest}


def record(conn, rec, outcome, now=None):
    """Saves an outcome on the file, and adds a line to the history when the result or the reasons changed since the last one. Returns the outcome."""
    from synchub.library import store
    now = now or db.now()
    changes = {"gate_status": outcome["result"], "gate_checked_at": now, "gate_message": outcome["message"]}
    store._update(conn, rec["id"], changes)
    last = conn.execute("SELECT result, checks_json FROM library_verification WHERE library_file_id = ? ORDER BY id DESC LIMIT 1", (rec["id"],)).fetchone()
    checks_json = json.dumps(outcome["checks"])
    if last is None or last["result"] != outcome["result"] or last["checks_json"] != checks_json:
        path, size, digest = outcome["dest"] or (rec.get("migration_destination_path"), None, None)
        conn.execute("INSERT INTO library_verification (library_file_id, job_id, checked_at, result, checks_json, dest_path, dest_bytes, dest_sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (rec["id"], outcome["job_id"], now, outcome["result"], checks_json, path, size, digest))
    return outcome


def history(conn, record_id, limit=20):
    rows = conn.execute("SELECT id, job_id, checked_at, result, checks_json, dest_path, dest_bytes, dest_sha256 FROM library_verification WHERE library_file_id = ? ORDER BY id DESC LIMIT ?", (record_id, limit)).fetchall()
    return [{**dict(r), "checks": _json(r["checks_json"]) or []} for r in rows]
