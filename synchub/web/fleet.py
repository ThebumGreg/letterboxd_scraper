"""Pages for the worker fleet: the Workers page, its live fragment and the actions behind its buttons."""
import logging

from flask import jsonify, render_template, request

from synchub import __version__, buildinfo
from synchub import db, jobs, protect, settings, storage, versions, webhooks, workdrive, workers
from synchub.library import cleanup, links, migrate

logger = logging.getLogger(__name__)

# What each worker button does: setting, new value.
WORKER_ACTIONS = {"pause": ("paused", True), "resume": ("paused", False), "drain": ("draining", True),
                  "undrain": ("draining", False), "enable": ("enabled", True), "disable": ("enabled", False)}


def _gb(value):
    return f"{value / 1024 ** 3:,.1f} GB" if isinstance(value, (int, float)) else None


def _duration(seconds):
    if not isinstance(seconds, (int, float)) or seconds < 0:
        return None
    minutes = int(seconds // 60)
    if minutes >= 1440:
        return f"{minutes // 1440} d {minutes % 1440 // 60} h"
    if minutes >= 60:
        return f"{minutes // 60} h {minutes % 60} min"
    return f"{max(minutes, 1)} min"


def _text(value, limit=200):
    return str(value).strip()[:limit] if value not in (None, "") else None


def _items(value, limit=40):
    """A list the agent sent, or an empty one when it sent something else: a report is trusted to be a report, never to be well formed."""
    return list(value)[:limit] if isinstance(value, (list, tuple)) else []


def _whole(value):
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


# The video encoders the Worker Status tab names: ffmpeg name -> (codec, how it encodes). The agent tests the ones it can with a real frame;
# whatever it reports that is not here is still shown, under its own name.
ENCODERS = {
    "libx264": ("H.264", "Software (CPU)"), "libx265": ("HEVC (H.265)", "Software (CPU)"), "libsvtav1": ("AV1", "Software (CPU)"),
    "libaom-av1": ("AV1", "Software (CPU)"), "librav1e": ("AV1", "Software (CPU)"), "libvpx-vp9": ("VP9", "Software (CPU)"),
    "h264_nvenc": ("H.264", "NVIDIA NVENC"), "hevc_nvenc": ("HEVC (H.265)", "NVIDIA NVENC"), "av1_nvenc": ("AV1", "NVIDIA NVENC"),
    "h264_qsv": ("H.264", "Intel Quick Sync"), "hevc_qsv": ("HEVC (H.265)", "Intel Quick Sync"), "av1_qsv": ("AV1", "Intel Quick Sync"),
    "h264_vaapi": ("H.264", "VAAPI (Intel / AMD GPU)"), "hevc_vaapi": ("HEVC (H.265)", "VAAPI (Intel / AMD GPU)"), "av1_vaapi": ("AV1", "VAAPI (Intel / AMD GPU)"),
    "h264_amf": ("H.264", "AMD AMF"), "hevc_amf": ("HEVC (H.265)", "AMD AMF"), "av1_amf": ("AV1", "AMD AMF"),
    "h264_videotoolbox": ("H.264", "Apple VideoToolbox"), "hevc_videotoolbox": ("HEVC (H.265)", "Apple VideoToolbox"),
}


# The worker's "features" list in words, so nothing it can do is hidden from the page.
FEATURE_NAMES = {"profiles": "Conversion profiles", "scale": "Scaling", "audio_add": "Add audio track", "benchmark": "Benchmark", "two_outputs": "Two outputs",
                 "aside": "Keep originals aside", "preview": "Previews", "compress_test": "Compression test", "quality": "Quality check", "damage": "Damage check",
                 "quality_ai": "AI quality", "dovi": "Dolby Vision"}

# What the agent tests with a real frame (agent/synchub_agent.py, detect_capabilities).
TESTED = {"libx265", "libx264", "libsvtav1", "hevc_nvenc", "h264_nvenc", "av1_nvenc", "hevc_qsv", "h264_qsv", "av1_qsv", "hevc_vaapi", "h264_vaapi", "av1_vaapi"}


def describe_encoders(working, built):
    """One row per encoder the worker has: it works (a test frame was encoded), is built into ffmpeg but did not work, or was not tested."""
    working = [str(e) for e in _items(working)]
    built = [str(e) for e in _items(built)]
    rows = []
    for name in list(dict.fromkeys(working + built)):
        codec, kind = ENCODERS.get(name, ("-", "-"))
        if name in working:
            state, color, note = "works", "success", "Encoded a test frame."
        elif name in TESTED:
            state, color, note = "built in, but failed", "warning", "ffmpeg has it but the test frame failed: usually the GPU, its driver or /dev/dri is not available here."
        else:
            state, color, note = "built in, not tested", "secondary", "ffmpeg has it; the agent does not test this one."
        rows.append({"name": name, "codec": codec, "kind": kind, "state": state, "color": color, "note": note})
    return sorted(rows, key=lambda r: (r["color"] != "success", r["kind"] != "Software (CPU)", r["kind"], r["codec"], r["name"]))


def describe_host(w):
    """What the Worker Status tab shows for one worker: the hardware it reported at registration and the live numbers from its last poll.
    `known` is False for an agent too old to report the details."""
    caps, live = w["capabilities"], w["status"]
    host = caps.get("host") if isinstance(caps.get("host"), dict) else None
    dynamic = live.get("host") if isinstance(live.get("host"), dict) else {}
    ffmpeg = host.get("ffmpeg") if host and isinstance(host.get("ffmpeg"), dict) else {}
    cpu = host.get("cpu") if host and isinstance(host.get("cpu"), dict) else {}
    threads, cores = _whole(cpu.get("threads")) or _whole(caps.get("cores")), _whole(cpu.get("cores"))
    load = [x for x in _items(dynamic.get("load"), 3) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    temps = dynamic.get("temps") if isinstance(dynamic.get("temps"), dict) else {}
    gpus = []
    for gpu in _items((host or {}).get("gpus"), 8):
        if isinstance(gpu, dict) and gpu.get("name"):
            memory = _whole(gpu.get("memory_mb"))
            gpus.append({"name": _text(gpu["name"]), "driver": _text(gpu.get("driver"), 40), "memory": f"{memory / 1024:,.1f} GB" if memory else None, "source": _text(gpu.get("source"), 20)})
    cpu_lines = [f"{cores} cores, {threads} threads" if cores and threads else f"{threads} threads" if threads else None,
                 f"{cpu['mhz'] / 1000:.2f} GHz" if isinstance(cpu.get("mhz"), (int, float)) and cpu["mhz"] > 0 else None]
    container = _text((host or {}).get("container"), 20)
    return {
        "known": host is not None, "arch": _text((host or {}).get("arch"), 20), "kernel": _text((host or {}).get("kernel"), 60),
        "cpu_model": _text(cpu.get("model")) or ("unknown" if host else None), "cpu_size": ", ".join(x for x in cpu_lines if x) or None,
        "cpu_flags": [str(f)[:16] for f in _items(cpu.get("flags"))], "cpu_percent": round(dynamic["cpu_percent"]) if isinstance(dynamic.get("cpu_percent"), (int, float)) else None,
        "load": " ".join(f"{x:.2f}" for x in load) or None, "memory_total": _gb((host or {}).get("memory_bytes")), "memory_free": _gb(dynamic.get("mem_available_bytes")),
        "gpus": gpus, "render_devices": [str(d)[:40] for d in _items((host or {}).get("render_devices"), 8)],
        "temps": " · ".join(f"{label} {t:.0f} °C" for label, t in (("CPU", temps.get("cpu")), ("Drive", temps.get("nvme")), ("GPU", temps.get("gpu")), ("Other", temps.get("other")))
                            if isinstance(t, (int, float)) and not isinstance(t, bool)) or None,
        "temp_cpu": temps.get("cpu") if isinstance(temps.get("cpu"), (int, float)) else None,
        "gpu_clock": " · ".join(x for x in (f"{_whole(dynamic.get('gpu_mhz'))} of {_whole(dynamic.get('gpu_max_mhz'))} MHz" if _whole(dynamic.get("gpu_mhz")) is not None and _whole(dynamic.get("gpu_max_mhz")) else None,
                                            f"{_whole(dynamic.get('gpu_percent'))}% busy" if _whole(dynamic.get("gpu_percent")) is not None else None,
                                            f"encoder {_whole(dynamic.get('gpu_encoder_percent'))}%" if _whole(dynamic.get("gpu_encoder_percent")) is not None else None,
                                            f"{_whole(dynamic.get('gpu_vram_used_mb'))} of {_whole(dynamic.get('gpu_vram_total_mb'))} MB memory" if _whole(dynamic.get("gpu_vram_used_mb")) is not None and _whole(dynamic.get("gpu_vram_total_mb")) else None,
                                            f"{_whole(dynamic.get('gpu_power_w'))} W" if _whole(dynamic.get("gpu_power_w")) is not None else None,
                                            f"{_whole(dynamic.get('gpu_temp_c'))} °C" if _whole(dynamic.get("gpu_temp_c")) is not None else None) if x) or None,
        "gpu_busy": _whole(dynamic.get("gpu_percent")),
        "gpu_encodes": _whole(live.get("gpu_encodes")),
        "container": container, "host_uptime": _duration(dynamic.get("host_uptime_seconds")), "agent_uptime": _duration(live.get("uptime_seconds")),
        "python": _text(caps.get("python"), 20), "ffmpeg": _text(caps.get("ffmpeg"), 120), "ffprobe": _text(caps.get("ffprobe"), 120),
        "hwaccels": [str(h)[:24] for h in _items(ffmpeg.get("hwaccels"), 20)], "vmaf": bool(caps.get("vmaf")), "vmaf_hdr": bool(caps.get("vmaf_hdr")), "features": [FEATURE_NAMES.get(str(f), str(f))[:40] for f in _items(caps.get("features"), 30)], "ops": [str(o)[:24] for o in _items(caps.get("ops"), 20)],
        "encoders": describe_encoders(caps.get("encoders"), ffmpeg.get("encoders_built")), "work_free": _gb(live.get("work_free_bytes")),
        "slots": caps.get("agent_slots"),
    }


# What a worker reports for a share, and how the page shows it.
ROOT_STATES = {"ok": ("ready", "success"), "not_mounted": ("not mounted", "danger"), "no_marker": ("no marker file", "danger"),
               "wrong_marker": ("wrong share", "danger"), "read_only": ("read-only", "warning"), "error": ("error", "danger")}


def describe_roots(w, names):
    """One entry per share the site defines: what this worker says about it (or that it has not said)."""
    reported = w["status"].get("roots") if isinstance(w["status"].get("roots"), dict) else {}
    out = []
    for name in names:
        info = reported.get(name) if isinstance(reported.get(name), dict) else None
        if info is None:
            out.append({"name": name, "label": "not reported", "color": "secondary", "message": None, "free": None})
            continue
        label, color = ROOT_STATES["ok"] if info.get("ok") is True else ROOT_STATES.get(info.get("state"), (str(info.get("state") or "unknown")[:24], "secondary"))
        out.append({"name": name, "label": label, "color": color, "message": str(info.get("message") or "")[:300] or None, "free": _gb(info.get("free_bytes")), "total": _gb(info.get("total_bytes"))})
    return out


def describe_update(report):
    """The last automatic update as a short line for the Workers page, or None."""
    if not report:
        return None
    if report.get("status") == "current":
        return {"ok": True, "text": f"checked, already up to date on {workers._build(report.get('version'), report.get('commit'))} ({webhooks.ago(report['at']) if report.get('at') else 'earlier'})", "error": None}
    if report.get("status") == "waiting":
        return {"ok": False, "text": f"{workers.waiting_text(report)} ({webhooks.ago(report['at']) if report.get('at') else 'earlier'})", "error": None}
    if report.get("status") == "problem":
        return {"ok": False, "text": f"problem, see the log ({webhooks.ago(report['at']) if report.get('at') else 'earlier'})", "error": report.get("error"), "log": report.get("log")}
    ok = report.get("status") == "ok"
    what = f"updated to {workers._build(report.get('version'), report.get('commit')) if (report.get('version') or report.get('commit')) else 'the newest code'}" if ok else f"update to {report.get('commit') or 'the newest code'} failed"
    return {"ok": ok, "text": f"{what} ({webhooks.ago(report['at']) if report.get('at') else 'earlier'})", "error": None if ok else report.get("error"), "log": report.get("log")}


def describe_relay(w):
    """A short badge for the worker that runs the camera relay: None on every other worker."""
    if w["id"] != protect.relay_worker_id() or not protect.enabled():
        return None
    seen = (w["status"] or {}).get("relay")
    if not seen:
        return {"text": "Camera relay: not reporting yet", "color": "secondary"}
    if not seen.get("up"):
        return {"text": "Camera relay: down", "color": "danger", "title": seen.get("error") or ""}
    return {"text": f"Camera relay: {len(seen.get('streams') or [])} camera(s)", "color": "success" if not seen.get("error") else "warning", "title": seen.get("error") or ""}


def describe_worker(w, root_names=(), update=None, host_seen=False, heat=None):
    """The worker plus what the page shows: a state, encoders, space, its shares and when it was last heard from."""
    if w["revoked"]:
        state, color = "Revoked", "danger"
    elif not w["enabled"]:
        state, color = "Disabled", "secondary"
    elif not w["online"]:
        state, color = "Offline", "secondary"
    elif w["paused"]:
        state, color = "Paused", "warning"
    elif w["draining"]:
        state, color = "Draining", "info"
    else:
        state, color = "Online", "success"
    status = w["status"]
    held = status.get("originals_count")
    w.update(state=state, state_color=color, encoders=", ".join(str(e) for e in _items(w["capabilities"].get("encoders"))),
             free=_gb(status.get("work_free_bytes")), originals=(f"{held} held, {_gb(status.get('originals_bytes')) or '?'}" if held else None),
             seen=webhooks.ago(w["last_seen"]) if w["last_seen"] else "never", roots=describe_roots(w, root_names), host=describe_host(w), auto_update=describe_update(update),
             remote={"seen": host_seen, "request": w.get("host_request"), "settings": {k: workers.setting(w, k) for k in workers.SETTINGS}})
    w["commit"], w["built"] = w["capabilities"].get("commit") or "", w["capabilities"].get("built") or ""
    w["build_differs"] = bool(w["commit"] and buildinfo.get()["commit"] and w["commit"] != buildinfo.get()["commit"] and w["version"] == __version__)
    w["benchmark"] = describe_benchmark(w)
    w["relay"] = describe_relay(w)
    w["heat"] = heat or {"alerted": False, "throttled": False}
    return w


def describe_benchmark(w):
    """The 'Last benchmark' block of a worker row: what the newest report says, and whether a run is waiting."""
    last = (w.get("benchmark_last") or None)
    out = {"pending": bool(w.get("benchmark_requested")), "can_run": "benchmark" in (w["capabilities"].get("features") or []), "last": None}
    if last:
        out["last"] = {"ok": bool(last["ok"]), "when": webhooks.ago(last["created_at"]), "summary": last["summary"], "report": last["report"]}
    return out


def describe_job(j):
    j["lifecycle"] = dict(zip(("code", "label"), jobs.lifecycle(j)))
    j["percent"] = None if j["progress"] is None else round(j["progress"] * 100)
    j["eta"] = None
    if j["eta_seconds"]:
        minutes = j["eta_seconds"] // 60
        j["eta"] = f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{max(minutes, 1)} min"
    j["updated"] = webhooks.ago(j["updated_at"]) if j["updated_at"] else ""
    return j


TASK_LABELS = {"queued": ("Queued", "secondary"), "running": ("Running", "primary"), "done": ("Completed", "success"), "failed": ("Failed", "danger"), "cancelled": ("Cancelled", "secondary")}


TASK_TITLES = {"update": "Update worker", "benchmark": "Benchmark worker", "restart": "Restart worker", "relay": "Set up camera relay on", "shutdown": "Shut down PC of", "reboot": "Restart PC of"}


def describe_task(t):
    """A worker update or benchmark as the Jobs page shows it."""
    t["label"], t["color"] = TASK_LABELS.get(t["status"], (t["status"], "secondary"))
    t["title"] = TASK_TITLES.get(t["kind"], "Worker task") + (f" {t['worker_name']}" if t.get("worker_name") else "")
    t["updated"] = webhooks.ago(t["updated_at"]) if t["updated_at"] else ""
    t["how"] = "automatic" if t["source"] == "auto" else (f"asked by {t['requested_by']}" if t.get("requested_by") else "asked on the Workers page")
    return t


def _waiting_for(job, able):
    """Why a queued job is not being picked up: a share no online worker has ready."""
    if job["status"] != "queued" or not able:
        return None
    wanted = [r for r in dict.fromkeys((job["source_root"], job["dest_root"])) if r]
    missing = [r for r in wanted if not any(jobs.roots_ready(w, {"source_root": r, "dest_root": None}) for w in able)]
    if missing:
        return f"No online worker has {', '.join(missing)} mounted and ready."
    if wanted and not any(jobs.roots_ready(w, job) for w in able):
        return "No single online worker has all of its shares ready."
    return None


_ROW_RANK = {"running": 0, "needs_review": 1, "queued": 2}


def merged_rows(jobs_list, tasks_list):
    """Jobs and worker tasks as one list for the Jobs page: running first, then waiting, then finished, newest first inside each group."""
    items = [{"is_task": False, "item": j, "status": j["status"], "stamp": j.get("updated_at") or ""} for j in jobs_list]
    items += [{"is_task": True, "item": t, "status": t["status"], "stamp": t.get("updated_at") or ""} for t in tasks_list]
    items.sort(key=lambda r: r["stamp"], reverse=True)
    items.sort(key=lambda r: _ROW_RANK.get(r["status"], 3))
    return items


def snapshot(conn):
    counts = jobs.counts(conn)
    summary = " \u00b7 ".join(f"{counts[s]} {s.replace('_', ' ')}" for s in ("running", "needs_review", "queued", "done", "failed", "cancelled") if counts.get(s))
    root_names = [r["name"] for r in storage.list_all(conn)]
    raw = workers.list_all(conn)
    for w in raw:
        w["benchmark_last"] = workers.last_benchmark(conn, w["id"])
    able = [w for w in raw if w["enabled"] and not w["revoked"] and w["online"]]
    running = {}
    for r in conn.execute("SELECT worker_id, kind, plan FROM job WHERE status = 'running'"):
        counts_by = running.setdefault(r["worker_id"], {"encode": 0, "light": 0})
        counts_by[jobs.job_class({"kind": r["kind"], "plan": jobs._load(r["plan"], {})})] += 1
    for w in raw:
        w["role"], w["role_label"] = workers.role(w), workers.ROLE_LABELS[workers.role(w)]
        w["role_chosen"] = workers.setting(w, "role") != "auto"
        w["running_classes"] = running.get(w["id"], {"encode": 0, "light": 0})
    queued_encodes = sum(1 for r in conn.execute("SELECT kind, plan FROM job WHERE status = 'queued' AND cancel_requested = 0")
                         if jobs.job_class({"kind": r["kind"], "plan": jobs._load(r["plan"], {})}) == "encode")
    no_encoder = bool(queued_encodes) and not any(workers.takes_encodes(w) and w["enabled"] and not w["revoked"] and w["online"] and not w["paused"] and not w["draining"] for w in raw)
    listed = [describe_job(j) for j in jobs.recent(conn, 50)]
    for j in listed:
        j["waiting_for"] = _waiting_for(j, able)
        j["record_id"] = links.record_for_job(conn, j)
    tasks = [describe_task(t) for t in workers.recent_tasks(conn, 30)]
    return {"workers": [describe_worker(w, root_names, workers.last_update(conn, w["id"]), workers.host_seen(conn, w["id"]), workers.heat_state(conn, w["id"])) for w in raw], "jobs": listed, "tasks": tasks, "rows": merged_rows(listed, tasks), "counts": counts, "summary": summary, "encode_warning": (f"{queued_encodes} job{'s' if queued_encodes != 1 else ''} that encode video {'are' if queued_encodes != 1 else 'is'} waiting, and no worker that takes encodes is online. Bring one online, or set a worker's role to Encodes allowed on Edit worker." if no_encoder else None), "root_names": root_names, "app_version": __version__, "app_build": buildinfo.get()}


def _setup(conn, name, token=None):
    """The setup files for a worker. Right after a token is made they hold it; afterwards a placeholder, since the token cannot be read again."""
    url = request.host_url.rstrip("/")
    shown = token or "<the token shown when this worker was added>"
    files = {storage.QUICK_SETUP: storage.quick_setup(url, shown), **storage.setup_files(name, url, shown, storage.list_all(conn), relay=protect.is_relay_name(conn, name))}
    return {"url": url, "files": files, "order": [storage.QUICK_SETUP, *storage.SETUP_ORDER], "has_token": bool(token), "shares": len(storage.list_all(conn))}


def _who(conn):
    from synchub.web import current_profile
    profile = current_profile(conn)
    return profile["name"] if profile else "guest"


def _fail(message, status=400):
    return jsonify(ok=False, message=message), status


def register(app):
    @app.route("/workers")
    def workers_page():
        from synchub.web import media
        return media.render_media("workers")

    @app.route("/workers/fragment")
    def workers_fragment():
        with db.connection() as conn:
            data = snapshot(conn)
        return render_template("_fleet.html", **data)

    @app.route("/jobs")
    def jobs_page():
        from synchub.web import media
        return media.render_media("jobs")

    @app.route("/jobs/fragment")
    def jobs_fragment():
        with db.connection() as conn:
            data = snapshot(conn)
        return render_template("_jobs_live.html", **data)

    @app.route("/api/workers")
    def api_workers():
        with db.connection() as conn:
            data = snapshot(conn)
        return jsonify(ok=True, **data)

    @app.route("/api/workers", methods=["POST"])
    def api_worker_create():
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                worker_id, token = workers.create(conn, data.get("name"), data.get("tags") or [], data.get("slots") or 1, settings=data.get("settings"))
        except workers.WorkerError as exc:
            return _fail(str(exc))
        name = " ".join(str(data.get("name")).split())
        config = f"[synchub]\nurl = {request.host_url.rstrip('/')}\ntoken = {token}\nname = {name}\n"
        with db.connection() as conn:
            setup = _setup(conn, name, token)
        return jsonify(ok=True, id=worker_id, token=token, config=config, setup=setup, message=f"Added {name}. Copy its token now: it is not shown again.")

    @app.route("/api/workers/<int:worker_id>/update", methods=["POST"])
    def api_worker_update(worker_id):
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                workers.update(conn, worker_id, name=data.get("name"), tags=data.get("tags"), slots=data.get("slots"), settings=data.get("settings"))
        except workers.WorkerError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message="Saved.")

    @app.route("/api/workers/<int:worker_id>/<action>", methods=["POST"])
    def api_worker_action(worker_id, action):
        try:
            with db.connection() as conn:
                if action in WORKER_ACTIONS:
                    workers.set_flag(conn, worker_id, *WORKER_ACTIONS[action])
                    return jsonify(ok=True, message="Done.")
                if action == "log":
                    workers.request_log(conn, worker_id)
                    online = workers.get(conn, worker_id)["online"]
                    return jsonify(ok=True, online=online, message="Asked the worker for its log." if online
                                   else "Asked. The worker is offline, so the log arrives when it is back.")
                if action in ("host_shutdown", "host_shutdown_now", "host_reboot"):
                    what = action[len("host_"):]
                    workers.request_host(conn, worker_id, what, by=_who(conn))
                    busy = workers.idle(conn, worker_id)
                    note = "" if workers.host_seen(conn, worker_id) else " The update timer on that PC has not checked in recently, so this waits until it does."
                    word = "restart" if what == "reboot" else "shut down"
                    if what == "shutdown_now":
                        return jsonify(ok=True, message="Asked the PC to shut down now, whatever is running. It happens within a minute or two; unfinished jobs resume when the PC is started again." + note)
                    return jsonify(ok=True, message=(f"Asked the PC to {word}. It is running {busy} job(s), so it happens when the worker is idle." if busy else f"Asked the PC to {word}. It happens within a minute or two.") + note)
                if action in ("host_update", "host_restart"):
                    what = action.split("_", 1)[1]
                    workers.request_host(conn, worker_id, what, by=_who(conn))
                    seen = workers.host_seen(conn, worker_id)
                    busy = workers.idle(conn, worker_id)
                    note = "" if seen else " The update timer on that PC has not checked in recently, so this waits until it does (install it once with agent/auto-update.sh --install)."
                    if what == "restart":
                        return jsonify(ok=True, message="Asked the PC to restart the worker. It happens within a minute; unfinished jobs resume." + note)
                    return jsonify(ok=True, message=("Asked the PC to update the worker. It is running " + str(busy) + " job(s), so the update starts when it is idle." if busy
                                                     else "Asked the PC to update the worker. It starts within a minute.") + note)
                if action == "host_disks":
                    workers.request_disks(conn, worker_id)
                    seen = workers.host_seen(conn, worker_id)
                    return jsonify(ok=True, message="Asked the PC to list its drives. They appear within a minute." if seen
                                   else "Asked. The update timer on that PC has not checked in recently, so the drives appear when it does (install it once with agent/auto-update.sh --install).")
                if action == "benchmark":
                    workers.request_benchmark(conn, worker_id, by=_who(conn))
                    return jsonify(ok=True, message="Asked the worker to run a benchmark. It starts when the worker has no job running, and the result appears here when it is done (a few minutes).")
                if action == "rotate":
                    token = workers.rotate_token(conn, worker_id)
                    name = workers.get(conn, worker_id)["name"]
                    config = f"[synchub]\nurl = {request.host_url.rstrip('/')}\ntoken = {token}\nname = {name}\n"
                    return jsonify(ok=True, token=token, config=config, setup=_setup(conn, name, token), message="New token. The old one no longer works; copy this one now.")
                if action == "revoke":
                    workers.revoke(conn, worker_id)
                    return jsonify(ok=True, message="Token revoked. The worker's history stays; rotate the token to let it back in.")
                if action == "delete":
                    workers.delete(conn, worker_id)
                    return jsonify(ok=True, message="Worker removed.")
        except workers.WorkerError as exc:
            return _fail(str(exc))
        return _fail("Unknown action.", 404)

    @app.route("/api/workers/<int:worker_id>/disks")
    def api_worker_disks(worker_id):
        """The PC's drives as last reported, what the helper did about the chosen work folder, and the largest queued jobs' space needs."""
        with db.connection() as conn:
            worker = workers.get(conn, worker_id)
            if worker is None:
                return _fail("That worker no longer exists.", 404)
            needs = [r["need_bytes"] for r in conn.execute("SELECT need_bytes FROM job WHERE status = 'queued' AND need_bytes > 0 ORDER BY need_bytes DESC LIMIT 5")]
            return jsonify(ok=True, name=worker["name"], work_dir=workers.setting(worker, "work_dir"), disks=workers.disks_of(conn, worker_id),
                           report=workers.workdir_report(conn, worker_id), asking=settings.get(workers.DISKS_WANT_KEY.format(worker_id), "", conn=conn) == "1", queued_needs=needs)

    @app.route("/api/workers/<int:worker_id>/work")
    def api_worker_work(worker_id):
        """What is using the worker's work folder (the Work drive window)."""
        with db.connection() as conn:
            worker = workers.get(conn, worker_id)
            if worker is None:
                return _fail("That worker no longer exists.", 404)
            return jsonify(ok=True, name=worker["name"], online=worker["online"], **workdrive.overview(conn, worker_id))

    @app.route("/api/workers/<int:worker_id>/purge", methods=["POST"])
    def api_worker_purge(worker_id):
        """Deletes job folders on the worker: {ids: [...]} or {which: 'finished' | 'failed_old'}."""
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                if workers.get(conn, worker_id) is None:
                    return _fail("That worker no longer exists.", 404)
                done = workdrive.request(conn, worker_id, data.get("ids"), data.get("which"))
        except workdrive.WorkDriveError as exc:
            return _fail(str(exc), 400)
        logger.info(f"[workers] deleting {done['count']} job folder(s) on worker {worker_id} ({done['bytes']} bytes), asked in SyncHub")
        return jsonify(ok=True, message=f"Asked the worker to delete {done['count']} job folder(s), about {done['bytes'] / 1073741824:.1f} GB. It does it at its next check-in.", **done)

    @app.route("/api/workers/<int:worker_id>/history")
    def api_worker_history(worker_id):
        """The worker's health history (CPU, temperature, free work space, jobs) for the Stats window: ?hours=24 up to 336 (14 days)."""
        try:
            hours = int(request.args.get("hours", 24))
        except ValueError:
            hours = 24
        with db.connection() as conn:
            worker = workers.get(conn, worker_id)
            if worker is None:
                return _fail("That worker no longer exists.", 404)
            return jsonify(ok=True, name=worker["name"], hours=hours, points=workers.history(conn, worker_id, hours),
                           limits={"alert_c": workers.setting(worker, "temp_alert_c"), "throttle_c": workers.setting(worker, "throttle_c") if workers.setting(worker, "throttle") else None},
                           heat=workers.heat_state(conn, worker_id), drives=workers.drive_problems(conn, worker_id))

    @app.route("/api/workers/<int:worker_id>/log")
    def api_worker_log(worker_id):
        with db.connection() as conn:
            worker = workers.get(conn, worker_id)
            if worker is None:
                return _fail("That worker no longer exists.", 404)
            log = workers.stored_log(conn, worker_id)
            updater = workers.updater_log(conn, worker_id)
        if log:
            log["received"] = webhooks.ago(log["received_at"])
        if updater:
            updater["received"] = webhooks.ago(updater["at"])
        return jsonify(ok=True, log=log, updater_log=updater, pending=bool(worker["log_requested"]), name=worker["name"], online=worker["online"], version=worker["version"])

    @app.route("/api/workers/<int:worker_id>/setup")
    def api_worker_setup(worker_id):
        with db.connection() as conn:
            worker = workers.get(conn, worker_id)
            if worker is None:
                return _fail("That worker no longer exists.", 404)
            return jsonify(ok=True, name=worker["name"], setup=_setup(conn, worker["name"]))

    @app.route("/api/jobs/test-copy", methods=["POST"])
    def api_test_copy():
        data = request.get_json(silent=True) or {}
        try:
            worker_id = int(data["worker_id"]) if str(data.get("worker_id") or "").isdigit() else None
            with db.connection() as conn:
                job_id = storage.queue_test_copy(conn, str(data.get("source_root") or "").strip(), data.get("source_rel"), str(data.get("dest_root") or "").strip(),
                                                 data.get("dest_rel"), worker_id)
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, id=job_id, message=f"Queued test copy #{job_id}. A worker picks it up within seconds.")

    @app.route("/api/jobs/<int:job_id>/log")
    def api_job_log(job_id):
        with db.connection() as conn:
            if jobs.get(conn, job_id) is None:
                return _fail("That job no longer exists.", 404)
            log = jobs.stored_log(conn, job_id)
            holder_id = jobs.log_holder(conn, job_id)
            holder = workers.get(conn, holder_id) if holder_id else None
            pending = bool(conn.execute("SELECT log_requested FROM job WHERE id = ?", (job_id,)).fetchone()[0])
        if log:
            log["received"] = webhooks.ago(log["received_at"])
        return jsonify(ok=True, log=log, pending=pending, holder=holder["name"] if holder else None, holder_online=bool(holder and holder["online"]))

    @app.route("/api/worker-tasks/<int:task_id>")
    def api_worker_task(task_id):
        with db.connection() as conn:
            task = workers.get_task(conn, task_id)
        return jsonify(ok=True, task=describe_task(task)) if task else _fail("That task no longer exists.", 404)

    @app.route("/api/worker-tasks/<int:task_id>/cancel", methods=["POST"])
    def api_worker_task_cancel(task_id):
        try:
            with db.connection() as conn:
                workers.cancel_task(conn, task_id)
        except workers.WorkerError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message="Cancelled: the request was taken back.")

    @app.route("/api/jobs/<int:job_id>")
    def api_job(job_id):
        with db.connection() as conn:
            job = jobs.detail(conn, job_id)
            if job:
                job["record_id"] = links.record_for_job(conn, job)       # the file's report in the Library, for the Open record button
        return jsonify(ok=True, job=describe_job(job)) if job else _fail("That job no longer exists.", 404)

    @app.route("/api/jobs/<int:job_id>/<action>", methods=["POST"])
    def api_job_action(job_id, action):
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                by = _who(conn)
                if action == "cancel":
                    result = jobs.cancel(conn, job_id, by)
                    migrate.sync(conn, job_id)
                    versions.sync(conn, job_id)
                    cleanup.sync(conn, job_id)
                    return jsonify(ok=True, message="Cancelling: the worker stops at its next report." if result == "cancelling" else "Cancelled.")
                if action == "log":
                    holder = workers.get(conn, jobs.request_log(conn, job_id))
                    return jsonify(ok=True, holder=holder["name"] if holder else None, holder_online=bool(holder and holder["online"]),
                                   message="Asked the worker for the log." if holder and holder["online"] else "Asked. The worker is offline, so the log arrives when it is back.")
                if action == "retry":
                    job = jobs.get(conn, job_id)
                    if job and job["status"] == "needs_review":
                        jobs.decide(conn, job_id, "retry", by, data.get("note"))
                    else:
                        jobs.retry(conn, job_id, by)
                    migrate.sync(conn, job_id)
                    versions.sync(conn, job_id)
                    cleanup.sync(conn, job_id)
                    return jsonify(ok=True, message="Queued again.")
                if action in ("approve", "skip", "reject"):
                    jobs.decide(conn, job_id, action, by, data.get("note"))
                    migrate.sync(conn, job_id)
                    versions.sync(conn, job_id)
                    cleanup.sync(conn, job_id)
                    return jsonify(ok=True, message={"approve": "Approved: it carries on.", "skip": "Skipped: the file is left as it is.", "reject": "Rejected."}[action])
        except jobs.JobError as exc:
            return _fail(str(exc))
        return _fail("Unknown action.", 404)
