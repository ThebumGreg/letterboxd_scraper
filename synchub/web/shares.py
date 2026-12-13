"""The Storage page: the shares workers mount, defined once, with how each worker sees them."""
from flask import jsonify, request

from synchub import db, storage, workers
from synchub.web import fleet


def _fail(message, status=400):
    return jsonify(ok=False, message=message), status


def describe(conn):
    names = [r["name"] for r in storage.list_all(conn)]
    described = [fleet.describe_worker(w, names) for w in workers.list_all(conn) if w["enabled"] and not w["revoked"]]
    out = []
    for root in storage.list_all(conn):
        root["protocol_label"] = storage.PROTOCOLS[root["protocol"]]
        root["address"] = f"{root['host']}:{root['share']}" if root["protocol"] == "nfs" else (f"//{root['host']}/{root['share']}" if root["protocol"] == "smb" else root["share"])
        root["login"] = storage.smb_login_status(conn, root["name"]) if root.get("own_login") else None
        root["speedtest"] = storage.speedtest_summary(conn, root["id"])
        root["cred_file"] = storage.cred_path(root) if root["protocol"] == "smb" else None
        root["seen_by"] = [{"worker": w["name"], "online": w["online"], **next(r for r in w["roots"] if r["name"] == root["name"])} for w in described]
        out.append(root)
    return out


def register(app):
    @app.route("/storage")
    def storage_page():
        from synchub.web import media
        return media.render_media("storage")

    @app.route("/api/storage", methods=["POST"])
    def api_storage_create():
        try:
            with db.connection() as conn:
                storage.create(conn, request.get_json(silent=True) or {})
                warning = storage.mapping_warning(conn)
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message=("Share added. " + warning).strip())

    @app.route("/api/storage/smb_login", methods=["POST"])
    def api_storage_smb_login():
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                storage.set_smb_login(conn, data.get("user"), data.get("password"))
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message="Share login saved.")

    @app.route("/api/storage/smb_login/clear", methods=["POST"])
    def api_storage_smb_login_clear():
        with db.connection() as conn:
            storage.clear_smb_login(conn)
        return jsonify(ok=True, message="Share login removed.")

    @app.route("/api/storage/<int:root_id>/login", methods=["POST"])
    def api_storage_root_login(root_id):
        """The login of one share that has its own (a NAS is not the Unraid server). The password is stored encrypted and never shown again."""
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                root = storage.get(conn, root_id)
                if root is None:
                    raise storage.StorageError("That share no longer exists.")
                if not root["own_login"]:
                    raise storage.StorageError("Tick 'This share has its own login' and save the share first.")
                storage.set_smb_login(conn, data.get("user"), data.get("password"), root["name"])
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message=f"Login for {root['name']} saved. Run the setup script on each worker again so it writes {storage.cred_path(root)}.")

    @app.route("/api/storage/<int:root_id>/login/clear", methods=["POST"])
    def api_storage_root_login_clear(root_id):
        with db.connection() as conn:
            root = storage.get(conn, root_id)
            if root is None:
                return _fail("That share no longer exists.", 404)
            storage.clear_smb_login(conn, root["name"])
        return jsonify(ok=True, message="Login removed.")

    @app.route("/api/storage/<int:root_id>/speedtest", methods=["POST"])
    def api_storage_speedtest(root_id):
        data = request.get_json(silent=True) or {}
        try:
            with db.connection() as conn:
                job_id = storage.queue_speedtest(conn, root_id, data.get("size_mb") or 1024, int(data["worker_id"]) if str(data.get("worker_id") or "").isdigit() else None)
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, job=job_id, message="Queued. A worker writes a test file to the share, reads it back and removes it; the numbers appear here in a minute or two.")

    @app.route("/api/storage/<int:root_id>/update", methods=["POST"])
    def api_storage_update(root_id):
        try:
            with db.connection() as conn:
                storage.update(conn, root_id, request.get_json(silent=True) or {})
                warning = storage.mapping_warning(conn)
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message="Saved. Generate the worker's setup files again if the address or mount point changed. " + warning, warning=warning)

    @app.route("/api/storage/<int:root_id>/delete", methods=["POST"])
    def api_storage_delete(root_id):
        try:
            with db.connection() as conn:
                storage.delete(conn, root_id)
        except storage.StorageError as exc:
            return _fail(str(exc))
        return jsonify(ok=True, message="Share removed.")
