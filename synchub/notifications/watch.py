"""Notices about conditions rather than one-off happenings: a worker going quiet or coming back, a share that stops working, a TV that has not
accepted SyncHub's ADB key. Run on a timer; each call compares what is true now with what was true last time and raises an event only for a change,
so a worker that has been offline for a week says so once. The first look at anything records it without saying anything (no flood on first start)."""
import json
import logging

from synchub import db, settings, storage, workers
from synchub.notifications import emit

logger = logging.getLogger(__name__)
KEY = "notify_watch_state"


def _load(conn):
    try:
        got = json.loads(settings.get(KEY, conn=conn) or "{}")
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _tv_states():
    """{tv id: (name, True when its ADB key is not accepted)} for the TVs SyncHub drives. Reads state already in memory; asks no TV anything."""
    try:
        from synchub.tv import runtime
        devices = runtime.get().devices
    except Exception as exc:
        logger.debug(f"TV state not available: {exc.__class__.__name__}")
        return {}
    found = {}
    for dev_id, d in list(devices.items()):
        adb = getattr(d, "adb", None) or d
        found[dev_id] = (getattr(d, "name", None) or dev_id, getattr(adb, "adb_auth", None) == "unauthorized")
    return found


def check(now=None):
    """One pass. Returns how many events were raised (for tests)."""
    now = now or db.now()
    raised = 0
    with db.connection() as conn:
        before = _load(conn)
        after, announced = {}, set()
        space_limits = {r["name"]: (r["alert_free_gb"], r["alert_free_percent"]) for r in storage.list_all(conn) if r.get("alert_free_gb") or r.get("alert_free_percent")}
        for w in workers.list_all(conn, now):
            if w.get("revoked"):
                continue
            name = w.get("name") or f"worker {w['id']}"
            wk = f"worker:{w['id']}"
            was = before.get(wk)
            after[wk] = bool(w["online"])
            if was is not None and was != after[wk]:
                kind = "worker_online" if after[wk] else "worker_offline"
                raised += bool(emit.notify(conn, kind, f"{wk}:{kind}:{now}", {"worker": name}, now=now))
            roots = w["status"].get("roots") if isinstance(w["status"].get("roots"), dict) else {}
            for root, info in roots.items():
                if not isinstance(info, dict) or not w["online"]:
                    if f"{wk}:root:{root}" in before:
                        after[f"{wk}:root:{root}"] = before[f"{wk}:root:{root}"]       # offline: say nothing new about its shares
                    continue
                rk = f"{wk}:root:{root}"
                ok = info.get("ok") is True
                after[rk] = ok
                limits = space_limits.get(root)
                if ok and limits and isinstance(info.get("free_bytes"), (int, float)):
                    sk = f"root:{root}:lowspace"
                    free, total = info["free_bytes"], info.get("total_bytes")
                    gb, pct = limits
                    slack = 1.1 if before.get(sk) else 1.0                  # 10% slack before it counts as recovered
                    low = bool((gb and free < gb * 1e9 * slack) or (pct and isinstance(total, (int, float)) and total and free < total * pct / 100 * slack))
                    if sk not in after or low:
                        after[sk] = low or after.get(sk, False)
                    if low and not before.get(sk) and sk not in announced:
                        announced.add(sk)
                        limit = " and ".join(part for part in (f"under {gb} GB" if gb else "", f"under {pct}% of its size" if pct else "") if part)
                        raised += bool(emit.notify(conn, "share_low_space", f"{sk}:{now}", {"root": root, "free_gb": round(free / 1e9), "limit": limit}, now=now))
                if rk in before and before[rk] != ok:
                    payload = {"worker": name, "root": root, "state": str(info.get("state") or "not ready").replace("_", " ")}
                    kind = "share_recovered" if ok else "share_problem"
                    raised += bool(emit.notify(conn, kind, f"{rk}:{kind}:{now}", payload, now=now))
        for dev_id, (name, bad) in _tv_states().items():
            tk = f"tv:{dev_id}"
            after[tk] = bad
            if bad and before.get(tk) is not True:
                raised += bool(emit.notify(conn, "tv_adb_unauthorized", f"{tk}:{now}", {"tv": name}, now=now))
        for w in workers.list_all(conn, now):
            if w.get("revoked") or not w["online"]:
                continue
            name, wk = w.get("name") or f"worker {w['id']}", f"worker:{w['id']}"
            heat = workers.heat_state(conn, w["id"])
            after[f"{wk}:hot"] = heat["alerted"]
            if heat["alerted"] != bool(before.get(f"{wk}:hot")) and (heat["alerted"] or f"{wk}:hot" in before):
                temp = ((w["status"].get("host") or {}).get("temps") or {}).get("cpu") if isinstance(w["status"], dict) else None
                payload = {"worker": name, "temp": round(temp) if isinstance(temp, (int, float)) else "?", "minutes": workers.setting(w, "temp_alert_minutes"), "throttle": heat["throttled"]}
                kind = "worker_hot" if heat["alerted"] else "worker_cooled"
                raised += bool(emit.notify(conn, kind, f"{wk}:{kind}:{now}", payload if heat["alerted"] else {"worker": name}, now=now))
            free, limit = (w["status"] or {}).get("work_free_bytes"), workers.setting(w, "disk_low_gb")
            if isinstance(free, (int, float)) and limit:
                low = (before.get(f"{wk}:lowdisk") is True and free < limit * 1e9 * 1.1) or free < limit * 1e9      # 10% slack before it counts as recovered
                after[f"{wk}:lowdisk"] = low
                if low and not before.get(f"{wk}:lowdisk"):
                    raised += bool(emit.notify(conn, "worker_disk_low", f"{wk}:lowdisk:{now}", {"worker": name, "free_gb": round(free / 1e9), "limit_gb": limit}, now=now))
            for drive in (workers.drive_problems(conn, w["id"])):
                dk = f"{wk}:drive:{drive['device']}"
                after[dk] = True
                if not before.get(dk):
                    raised += bool(emit.notify(conn, "drive_health", f"{dk}:{now}", {"worker": name, **drive}, now=now))
        from synchub import jobs
        stuck = jobs.stuck(conn, now)
        after["queue:stuck"] = bool(stuck)
        if stuck and not before.get("queue:stuck"):                    # said once when it starts, not every minute
            raised += bool(emit.notify(conn, "queue_stuck", f"queue:stuck:{now}", {"count": len(stuck), "reason": f"Job {stuck[0]['id']}: {stuck[0]['reason']}"}, now=now))
        settings.set_value(KEY, json.dumps(after), conn=conn)
    return raised
