"""The Offload page (Library > Offload): move whole folders of a share to another share at night, a pilot first. All the rules are in synchub/library/offload.py."""
from flask import Response, jsonify, render_template, request

from synchub import db, settings
from synchub.library import offload, scan
from settings_validation import validate_setting

SETTING_KEYS = ("offload_window_on", "offload_window_start", "offload_window_end", "offload_concurrency", "offload_gb_per_night", "offload_pause_playing", "offload_reserve_gb", "hold_days_copy")


def _fail(message, status=400):
    return jsonify(ok=False, message=message), status


def register(app):
    @app.route("/library/offload")
    def library_offload_page():
        return render_template("offload.html")

    @app.route("/api/library/offload")
    def api_library_offload():
        with db.connection() as conn:
            return jsonify(ok=True, **offload.overview(conn))

    @app.route("/api/library/offload/inventory")
    def api_library_offload_inventory():
        with db.connection() as conn:
            return jsonify(ok=True, rows=offload.inventory(conn))

    @app.route("/api/library/offload/preview", methods=["POST"])
    def api_library_offload_preview():
        data = request.get_json(silent=True) or {}
        with db.connection() as conn:
            return jsonify(ok=True, **offload.preview(conn, str(data.get("source") or ""), str(data.get("folder") or ""), bool(data.get("pilot", True)), int(data.get("count") or offload.PILOT_DEFAULT)))

    @app.route("/api/library/offload/create", methods=["POST"])
    def api_library_offload_create():
        from synchub.web.library import _who
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                made = offload.create_batch(conn, data.get("name"), str(data.get("source") or ""), str(data.get("folder") or ""), str(data.get("dest") or ""), _who(conn),
                                            pilot=bool(data.get("pilot", True)), count=int(data.get("count") or offload.PILOT_DEFAULT))
        except (offload.OffloadError, ValueError) as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message=f"Batch made with {made['files']} file{'' if made['files'] == 1 else 's'}. They start inside the night window.", **made)

    @app.route("/api/library/offload/<int:batch_id>/<action>", methods=["POST"])
    def api_library_offload_action(batch_id, action):
        from synchub.web.library import _who
        try:
            with db.connection() as conn:
                by = _who(conn)
                if action in ("pause", "resume", "stop"):
                    offload.set_status(conn, batch_id, {"pause": "paused", "resume": "running", "stop": "stopped"}[action])
                    message = {"pause": "Paused.", "resume": "Running again.", "stop": "Stopped. Files that had not started are undecided again."}[action]
                elif action == "release":
                    message = f"Added {offload.release_rest(conn, batch_id, by)} more files. They start inside the night window."
                elif action == "snapshot":
                    offload.confirm_snapshot(conn, batch_id, by)
                    message = "Thanks. Deletion checks can pass now; each original still needs your approval."
                elif action == "retry":
                    message = f"Queued {offload.retry_failed(conn, batch_id, scan.config(conn))} failed file(s) again."
                else:
                    return _fail("Unknown action.", 404)
        except offload.OffloadError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message=message)

    @app.route("/library/offload/<int:batch_id>/report.csv")
    def library_offload_report(batch_id):
        try:
            with db.connection() as conn:
                text = offload.report_csv(conn, batch_id)
        except offload.OffloadError as exc:
            return Response(str(exc), status=404)
        return Response(text, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=offload-batch-{batch_id}.csv"})

    @app.route("/api/library/offload/settings", methods=["POST"])
    def api_library_offload_settings():
        data = request.get_json(silent=True) or {}
        clean = {}
        for key in SETTING_KEYS + ("offload_paused",):
            if key in data:
                ok, value = validate_setting(key, str(data[key]))
                if not ok:
                    return _fail(value)
                clean[key] = value
        with db.connection() as conn:
            for key, value in clean.items():
                settings.set_value(key, value, conn=conn)
        return jsonify(ok=True, message="Saved.")
