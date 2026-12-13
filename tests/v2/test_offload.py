"""Offload batches: the night window, Move only approvals, the pilot, what the nightly release may and may not do, and the gate's snapshot check."""
from datetime import datetime

import pytest

from synchub import settings, storage
from synchub.library import cleanup, gate, migrate, offload, store
from synchub.library import vocab as v

from .library_helpers import CFG, add
from .test_conversion_module import jobs_done, rec_of
from .test_nas_root import NAS

NIGHT = datetime(2026, 12, 14, 23, 0)          # inside 22:00 to 01:30
DAY = datetime(2026, 12, 14, 12, 0)


@pytest.fixture
def rig(conn):
    storage.create(conn, {"name": "tfiles", "protocol": "smb", "host": "192.168.128.245", "share": "TFiles", "mount_point": "/mnt/tower/TFiles"})
    storage.create(conn, NAS)
    settings.set_value("offload_pause_playing", "0", conn=conn)
    conn.commit()
    return conn


def films(conn, n, size=1000, folder="Movies"):
    return [add(conn, root="tfiles", rel=f"{folder}/Film{i}.mkv", name=f"Film {i} ({2000 + i}).mkv", size=size * (i + 1)) for i in range(n)]


def batch(conn, pilot=False, count=5, folder="Movies"):
    made = offload.create_batch(conn, "Test", "tfiles", folder, "nasmedia", "Greg", pilot=pilot, count=count)
    conn.commit()
    return made["id"]


# ---------------------------------------------------------------- the window
def test_the_window_runs_past_midnight_and_names_the_night_by_its_start(rig):
    late, early, day = (offload.window_state(rig, t) for t in (datetime(2026, 12, 14, 23, 0), datetime(2026, 12, 15, 1, 0), DAY))
    assert late["open"] and early["open"] and not day["open"]
    assert late["night"] == early["night"] == "2026-12-14"
    settings.set_value("offload_window_on", "0", conn=rig)
    assert offload.window_state(rig, DAY)["open"]


# ---------------------------------------------------------------- making a batch
def test_a_batch_approves_files_with_move_only_and_leaves_out_duplicates_and_decided_files(rig):
    ids = films(rig, 5)
    rig.execute("UPDATE library_file SET duplicate_status = ? WHERE id = ?", (v.DUP_OTHER, ids[0]))
    store.set_approval(rig, ids[1], v.APPROVAL_REJECTED, "Greg")
    rig.commit()
    preview = offload.preview(rig, "tfiles", "Movies", pilot=False)
    assert preview["eligible"] == 3 and "has an exact duplicate (resolve duplicates first)" in preview["skipped"] and "already decided on the Library page" in preview["skipped"]
    bid = batch(rig)
    rows = [rec_of(rig, i) for i in ids]
    assert [r["offload_batch_id"] for r in rows] == [None, None, bid, bid, bid]
    assert all(r["approval_status"] == "approved" and r["approved_profile_id"] == offload.move_only_id(rig) for r in rows[2:])
    with pytest.raises(offload.OffloadError, match="nothing to move"):
        offload.create_batch(rig, "Again", "tfiles", "Movies", "nasmedia", "Greg", pilot=False)
    with pytest.raises(offload.OffloadError, match="same share"):
        offload.create_batch(rig, "Same", "tfiles", "", "tfiles", "Greg")


def test_a_pilot_takes_a_spread_of_sizes_and_stops_for_review(rig):
    ids = films(rig, 9)
    bid = batch(rig, pilot=True, count=3)
    chosen = [i for i in ids if rec_of(rig, i)["offload_batch_id"] == bid]
    assert chosen == [ids[0], ids[4], ids[8]]                                  # smallest, middle, largest
    assert offload.get(rig, bid)["pilot_limit"] == 3


# ---------------------------------------------------------------- the release
def test_approved_offload_files_are_not_queued_by_the_ordinary_paths(rig):
    films(rig, 2)
    batch(rig)
    assert migrate.queue_approved(rig, CFG) == (0, [])
    settings.set_value("max_queued_conversions", "5", conn=rig)
    assert migrate.release_throttled(rig, CFG) == 0
    assert migrate.queue_summary(rig)["unqueued"] == 0


def test_nothing_is_released_outside_the_window_or_while_paused_or_while_watching(rig):
    films(rig, 2)
    batch(rig)
    assert offload.tick(rig, CFG, DAY) == 0
    settings.set_value("offload_paused", "1", conn=rig)
    assert offload.tick(rig, CFG, NIGHT) == 0
    settings.set_value("offload_paused", "0", conn=rig)
    settings.set_value("offload_pause_playing", "1", conn=rig)
    offload._playing_cache.update(at=10 ** 12, value=True)
    try:
        assert offload.tick(rig, CFG, NIGHT) == 0 and "watching" in offload.why_not_now(rig, NIGHT)[0]
    finally:
        offload._playing_cache.update(at=0.0, value=False)
    assert rig.execute("SELECT COUNT(*) FROM job").fetchone()[0] == 0


def test_inside_the_window_one_copy_job_goes_to_the_destination_share_at_a_time(rig):
    ids = films(rig, 3)
    batch(rig)
    assert offload.tick(rig, CFG, NIGHT) == 1
    job = rig.execute("SELECT * FROM job WHERE ref_type = 'library_file'").fetchone()
    assert job["dest_root"] == "nasmedia" and job["source_root"] == "tfiles" and '"copy"' in job["plan"].replace(" ", "")
    assert offload.tick(rig, CFG, NIGHT) == 0                                  # one at a time (Files at once = 1)
    settings.set_value("offload_concurrency", "2", conn=rig)
    assert offload.tick(rig, CFG, NIGHT) == 1
    first = rec_of(rig, ids[0])
    assert first["offload_night"] == "2026-12-14" and first["offload_queued_at"]


def test_the_gb_per_night_cap_stops_the_release_but_the_first_file_always_goes(rig):
    films(rig, 3, size=1_000_000_000)                                           # 1, 2 and 3 GB
    batch(rig)
    settings.set_value("offload_concurrency", "2", conn=rig)
    settings.set_value("offload_gb_per_night", "2", conn=rig)
    assert offload.tick(rig, CFG, NIGHT) == 1                                  # 1 GB released, the 2 GB one would pass the cap
    assert offload.overview(rig, NIGHT)["night_gb"] == 1.0


def test_a_pilot_finishes_into_review_and_the_rest_is_released_by_a_person(rig):
    ids = films(rig, 6)
    bid = batch(rig, pilot=True, count=2)
    while offload.tick(rig, CFG, NIGHT):
        for job in rig.execute("SELECT id FROM job WHERE status = 'queued'").fetchall():
            rig.execute("UPDATE job SET status = 'running' WHERE id = ?", (job["id"],))
            jobs_done(rig, job["id"])
    offload.tick(rig, CFG, NIGHT)
    assert offload.get(rig, bid)["status"] == "review"
    assert offload.release_rest(rig, bid, "Greg") == 4
    assert offload.get(rig, bid)["status"] == "running" and offload.get(rig, bid)["pilot_limit"] is None
    assert sum(1 for i in ids if rec_of(rig, i)["offload_batch_id"] == bid) == 6


def test_stopping_gives_unstarted_files_back_and_keeps_finished_copies(rig):
    ids = films(rig, 3)
    bid = batch(rig)
    offload.tick(rig, CFG, NIGHT)
    job = rig.execute("SELECT id FROM job").fetchone()[0]
    rig.execute("UPDATE job SET status = 'running' WHERE id = ?", (job,))
    jobs_done(rig, job)
    offload.set_status(rig, bid, "stopped")
    assert rec_of(rig, ids[0])["migration_status"] == "completed" and rec_of(rig, ids[0])["offload_batch_id"] == bid
    assert rec_of(rig, ids[1])["offload_batch_id"] is None and rec_of(rig, ids[1])["approval_status"] == "pending"


def test_a_destination_with_too_little_room_waits(rig, monkeypatch):
    films(rig, 2, size=1_000_000_000)
    batch(rig)
    monkeypatch.setattr(offload, "root_free_bytes", lambda conn, root: 100 * 10 ** 9)          # 100 GB free, 200 GB wanted free
    assert offload.tick(rig, CFG, NIGHT) == 0
    monkeypatch.setattr(offload, "root_free_bytes", lambda conn, root: 5000 * 10 ** 9)
    assert offload.tick(rig, CFG, NIGHT) == 1


# ---------------------------------------------------------------- the gate and the wait
def copied(rig, bid):
    offload.tick(rig, CFG, NIGHT)
    job = rig.execute("SELECT id FROM job").fetchone()[0]
    rig.execute("UPDATE job SET status = 'running' WHERE id = ?", (job,))
    jobs_done(rig, job, {"op": "copy", "bytes": 1000, "sha256": "ab" * 32, "verified": "sha256", "source_links": 2})
    return job


def test_the_gate_waits_for_the_snapshot_and_reports_extra_links(rig):
    (record_id,) = films(rig, 1, size=1)
    rig.execute("UPDATE library_file SET size_bytes = 1000 WHERE id = ?", (record_id,))
    bid = batch(rig)
    copied(rig, bid)
    statuses = lambda: {c["name"]: c["status"] for c in gate.evaluate(rig, rec_of(rig, record_id))["checks"]}       # noqa: E731
    assert statuses()["snapshot"] == "pending" and statuses()["links"] == "skipped"
    with pytest.raises(offload.OffloadError):
        offload.confirm_snapshot(rig, 999, "Greg")
    offload.confirm_snapshot(rig, bid, "Greg")
    assert statuses()["snapshot"] == "ok"


def test_a_copy_can_wait_longer_than_other_jobs(rig):
    settings.set_value("source_delete_after_days", "7", conn=rig)
    assert cleanup.hold_days(rig, "copy") == 7
    settings.set_value("hold_days_copy", "21", conn=rig)
    assert cleanup.hold_days(rig, "copy") == 21 and cleanup.hold_days(rig, "rename") == 7
    settings.set_value("source_delete_after_days", "0", conn=rig)
    assert cleanup.hold_days(rig, "copy") == 0                                   # Off stays Off


# ---------------------------------------------------------------- the page
def test_the_page_the_log_and_the_settings_work(client, rig):
    films(rig, 2)
    rig.commit()
    assert client.get("/library/offload").status_code == 200
    made = client.post("/api/library/offload/create", json={"source": "tfiles", "folder": "Movies", "dest": "nasmedia", "name": "Pilot", "pilot": True, "count": 1}).get_json()
    assert made["ok"] and made["files"] == 1
    overview = client.get("/api/library/offload").get_json()
    assert overview["batches"][0]["counts"]["files"] == 1 and overview["batches"][0]["status"] == "running"
    assert client.get(f"/library/offload/{made['id']}/report.csv").data.startswith(b"file,source,size_gb")
    assert client.post("/api/library/offload/settings", json={"offload_window_start": "25:00"}).get_json()["ok"] is False
    assert client.post("/api/library/offload/settings", json={"offload_window_start": "21:30", "offload_concurrency": "2"}).get_json()["ok"] is True
    assert client.get("/api/library/offload/inventory").get_json()["rows"][0]["root"] == "tfiles"
    assert client.post(f"/api/library/offload/{made['id']}/bogus", json={}).status_code == 404
