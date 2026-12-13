"""A NAS share: its own login, the free space warning, the speed test, and the Storage page that offers them."""
import json

import pytest

from synchub import jobs, storage, workers
from synchub.notifications import watch

from .test_notification_rules import admin, make_worker, notes
from .test_worker_health import GB, T0, minutes

NAS = {"name": "nasmedia", "protocol": "smb", "host": "192.168.128.246", "share": "NASMedia", "mount_point": "/mnt/tower/NASMedia", "own_login": "1", "jellyfin_path": "/nas"}


# ---------------------------------------------------------------- the share and its own login
def test_a_share_can_have_its_own_login_and_only_smb_can(conn):
    root_id = storage.create(conn, NAS)
    assert storage.get(conn, root_id)["own_login"] == 1 and storage.cred_path(storage.get(conn, root_id)) == "/etc/synchub-nasmedia.cred"
    nfs = storage.validate({**NAS, "name": "n2", "protocol": "nfs", "share": "/export", "mount_point": "/mnt/n2"})
    assert nfs["own_login"] == 0
    with pytest.raises(storage.StorageError, match="smb"):
        storage.validate({**NAS, "name": "smb"})
    plain = storage.validate({**NAS, "own_login": "0"})
    assert plain["own_login"] == 0 and storage.cred_path(plain) == "/etc/synchub-smb.cred"


def test_the_fstab_line_names_the_shares_own_credentials_file(conn):
    storage.create(conn, {**NAS, "name": "media", "share": "Media", "mount_point": "/mnt/tower/Media", "own_login": "0", "host": "192.168.128.245"})
    storage.create(conn, NAS)
    text = storage.fstab_lines(storage.list_all(conn))
    assert "//192.168.128.245/Media  /mnt/tower/Media  cifs  credentials=/etc/synchub-smb.cred," in text
    assert "//192.168.128.246/NASMedia  /mnt/tower/NASMedia  cifs  credentials=/etc/synchub-nasmedia.cred,vers=3.0,noserverino,_netdev,nofail" in text
    assert "nasmedia has its own login: the same two lines go in /etc/synchub-nasmedia.cred" in text


def test_each_login_is_kept_apart_and_never_shown(conn):
    storage.create(conn, NAS)
    storage.set_smb_login(conn, "unraid", "one")
    storage.set_smb_login(conn, "synchub", "two", "nasmedia")
    assert storage.smb_login(conn) == ("unraid", "one") and storage.smb_login(conn, "nasmedia") == ("synchub", "two")
    assert storage.smb_login_status(conn, "nasmedia") == {"set": True, "user": "synchub", "lost": False}
    assert storage.smb_cred_file(conn, "nasmedia") == "username=synchub\npassword=two\n"
    with pytest.raises(storage.StorageError, match="no longer exists"):
        storage.set_smb_login(conn, "x", "y", "nothing")
    root = storage.by_name(conn, "nasmedia")
    storage.update(conn, root["id"], {"name": "nas2", "mount_point": "/mnt/tower/NAS2"})                 # the login follows a renamed share
    assert storage.smb_login(conn, "nas2") == ("synchub", "two") and storage.smb_login(conn, "nasmedia") is None
    storage.update(conn, root["id"], {"own_login": "0"})                                                 # back to the shared login: the stored one is dropped
    assert storage.smb_login(conn, "nas2") is None and storage.smb_login(conn) == ("unraid", "one")
    storage.update(conn, root["id"], {"own_login": "1"})
    storage.set_smb_login(conn, "a", "b", "nas2")
    storage.delete(conn, root["id"])
    assert storage.smb_login(conn, "nas2") is None


def test_a_docker_mounted_worker_reads_the_shares_login_from_its_own_variables(conn):
    storage.create(conn, NAS)
    roots = storage.list_all(conn)
    compose = storage.compose_file("w", roots)
    assert "username=${SMB_USER_NASMEDIA}" in compose and "password=${SMB_PASSWORD_NASMEDIA}" in compose
    env = storage.env_file("w", "http://x", "t", roots)
    assert "SMB_USER_NASMEDIA=" in env and "SMB_PASSWORD_NASMEDIA=" in env


def test_the_login_pages_work_and_a_worker_without_a_token_cannot_fetch_it(client, conn):
    root_id = storage.create(conn, {**NAS, "own_login": "0"})
    conn.commit()
    assert client.post(f"/api/storage/{root_id}/login", json={"user": "u", "password": "p"}).get_json()["ok"] is False          # the share does not have its own login yet
    client.post(f"/api/storage/{root_id}/update", json={"own_login": "1"})
    assert client.post(f"/api/storage/{root_id}/login", json={"user": "u", "password": ""}).get_json()["ok"] is False
    answer = client.post(f"/api/storage/{root_id}/login", json={"user": "synchub", "password": "secret"}).get_json()
    assert answer["ok"] and "/etc/synchub-nasmedia.cred" in answer["message"]
    page = client.get("/storage").get_data(as_text=True)
    assert "synchub" in page and "secret" not in page and "stored" in page and 'id="addNasBtn"' in page and 'id="rootLoginForm"' in page
    assert client.post(f"/api/storage/{root_id}/login/clear", json={}).get_json()["ok"]
    with __import__("synchub.db", fromlist=["x"]).connection() as c2:
        assert storage.smb_login(c2, "nasmedia") is None


def test_a_share_has_free_space_limits_that_are_checked(conn):
    ok = storage.validate({**NAS, "alert_free_gb": "500", "alert_free_percent": "10"})
    assert (ok["alert_free_gb"], ok["alert_free_percent"]) == (500, 10)
    assert storage.validate({**NAS, "alert_free_gb": "", "alert_free_percent": "0"})["alert_free_gb"] is None
    for bad in ({"alert_free_gb": "lots"}, {"alert_free_percent": "95"}, {"alert_free_gb": "-4"}):
        with pytest.raises(storage.StorageError):
            storage.validate({**NAS, **bad})


# ---------------------------------------------------------------- the free space warning
def report_roots(conn, w, at, free, total=10_000 * GB, ok=True):
    info = {"ok": ok, "state": "ok" if ok else "not_mounted", "free_bytes": free, "total_bytes": total}
    conn.execute("UPDATE worker SET last_seen = ?, status = ? WHERE id = ?", (at, json.dumps({"roots": {"nasmedia": info}}), w["id"]))
    conn.commit()


def test_low_space_on_a_share_is_told_once_and_again_only_after_it_recovered(conn):
    admin(conn)
    w = make_worker(conn)
    storage.create(conn, {**NAS, "alert_free_gb": "500", "alert_free_percent": "10"})
    conn.commit()
    report_roots(conn, w, T0, 5_000 * GB)
    watch.check(now=T0)
    report_roots(conn, w, minutes(1), 400 * GB)                                    # under 500 GB (and under 10% of 10 TB is 1 TB: both limits say low)
    assert watch.check(now=minutes(1)) == 1
    body = notes(conn, "share_low_space")[0]["body"]
    assert "'nasmedia'" in body and "400 GB" in body and "under 500 GB" in body
    report_roots(conn, w, minutes(2), 520 * GB)                                    # near the line, but inside the 10% slack and still under the 10% share
    assert watch.check(now=minutes(2)) == 0
    report_roots(conn, w, minutes(3), 5_000 * GB)
    assert watch.check(now=minutes(3)) == 0
    report_roots(conn, w, minutes(4), 300 * GB)
    assert watch.check(now=minutes(4)) == 1


def test_a_share_without_limits_never_warns(conn):
    admin(conn)
    w = make_worker(conn)
    storage.create(conn, NAS)
    conn.commit()
    report_roots(conn, w, T0, 1 * GB)
    watch.check(now=T0)
    report_roots(conn, w, minutes(1), 1 * GB)
    assert watch.check(now=minutes(1)) == 0


def test_the_percent_limit_needs_the_size_a_worker_reports(conn):
    admin(conn)
    w = make_worker(conn)
    storage.create(conn, {**NAS, "alert_free_percent": "10"})
    conn.commit()
    report_roots(conn, w, T0, 2_000 * GB)
    watch.check(now=T0)
    report_roots(conn, w, minutes(1), 900 * GB)                                    # 9% of 10 TB
    assert watch.check(now=minutes(1)) == 1


# ---------------------------------------------------------------- the speed test
def test_a_speed_test_is_queued_for_one_share_at_a_time_with_a_listed_size(conn):
    root_id = storage.create(conn, NAS)
    with pytest.raises(storage.StorageError, match="listed"):
        storage.queue_speedtest(conn, root_id, 7)
    job_id = storage.queue_speedtest(conn, root_id, 1024)
    job = jobs.get(conn, job_id)
    assert job["plan"] == {"op": "speedtest", "size_mb": 1024, "mixed": True} and job["dest_root"] == "nasmedia" and job["ref_type"] == "speedtest"
    with pytest.raises(storage.StorageError, match="already"):
        storage.queue_speedtest(conn, root_id, 256)


def test_the_speed_test_result_says_what_it_means_for_the_biggest_file(conn):
    root_id = storage.create(conn, NAS)
    job_id = storage.queue_speedtest(conn, root_id, 256)
    conn.execute("UPDATE job SET status = 'done', result = ?, finished_at = datetime('now') WHERE id = ?",
                 (json.dumps({"op": "speedtest", "bytes": 1, "write_mb_s": 105.0, "read_mb_s": 112.0, "mixed_write_mb_s": 88.0, "mixed_read_mb_s": 95.0, "verified": True}), job_id))
    from .library_helpers import add
    record = add(conn)
    conn.execute("UPDATE library_file SET bitrate_kbps = 90000 WHERE id = ?", (record,))
    summary = storage.speedtest_summary(conn, root_id)
    assert summary["status"] == "done" and summary["read_mb_s"] == 112.0 and "Fast enough" in summary["verdict"] and "90 Mbit/s" in summary["verdict"] and "about 9 such stream" in summary["verdict"]
    conn.execute("UPDATE job SET result = ? WHERE id = ?", (json.dumps({"op": "speedtest", "write_mb_s": 40.0, "read_mb_s": 50.0}), job_id))
    assert "Slower than expected" in storage.speedtest_summary(conn, root_id)["verdict"]


def test_the_speed_test_button_is_on_the_page_and_refuses_a_bad_size(client, conn):
    root_id = storage.create(conn, NAS)
    conn.commit()
    assert "data-speedtest-share" in client.get("/storage").get_data(as_text=True)
    assert client.post(f"/api/storage/{root_id}/speedtest", json={"size_mb": 5}).get_json()["ok"] is False
    assert client.post(f"/api/storage/{root_id}/speedtest", json={"size_mb": 256}).get_json()["ok"] is True


# ---------------------------------------------------------------- on a real worker
from .test_agent_live import rig, wait          # noqa: E402,F401  (rig is a fixture)


def test_a_worker_runs_the_speed_test_and_leaves_nothing_behind(rig, v2):          # noqa: F811
    with v2.connection() as conn:
        root_id = storage.by_name(conn, "media")["id"]
        job_id = jobs.create(conn, "library", title="Speed test", ref=("speedtest", root_id), dest=("media", ".synchub-speedtest/test"),
                             plan={"op": "speedtest", "size_mb": 16, "mixed": True}, pinned_worker_id=rig.worker_id, max_attempts=1)
    rig.start()
    job = wait(lambda: (j := rig.job(job_id))["status"] in ("done", "failed") and j, timeout=60, what="the speed test")
    assert job["status"] == "done", job["error"]
    result = job["result"]
    assert result["op"] == "speedtest" and result["verified"] is True and result["bytes"] == 16 * 1048576
    assert result["write_mb_s"] > 0 and result["read_mb_s"] > 0 and result["mixed_write_mb_s"] > 0 and result["mixed_read_mb_s"] > 0
    assert not (rig.roots["media"] / ".synchub-speedtest").exists() and not list(rig.roots["media"].rglob("*.bin"))
    with v2.connection() as conn:
        summary = storage.speedtest_summary(conn, root_id)
    assert summary["status"] == "done" and summary["write_mb_s"] == result["write_mb_s"]
