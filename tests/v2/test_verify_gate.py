"""The verify gate: what must be true before an original is deleted, the record it leaves, the hold for conversions and the approval a person gives."""
import json

import pytest

from synchub import settings, storage
from synchub.library import cleanup, gate
from tests.v2.media_helpers import all_tabs

from .test_conversion_module import CFG, approved_record, finished_copy, jobs_done, rec_of      # noqa: F401
from .test_conversion_module import migrate

FULL = "Full Decode Passed"


def overdue(conn, record_id):
    conn.execute("UPDATE library_file SET source_delete_due_at = datetime('now', '-1 minute') WHERE id = ?", (record_id,))


def armed_copy(conn, **kw):
    record_id, job_id = finished_copy(conn, "7", **kw)
    settings.set_value("delete_needs_approval", "1", conn=conn)
    overdue(conn, record_id)
    return record_id, job_id


def finished_convert(conn, result=None, duration=100.0, rel="Downloads/Old.avi", name="Old (1999).mkv"):
    """A conversion a worker finished (done by hand) with the result a worker leaves, for the gate to judge."""
    settings.set_value("source_delete_after_days", "7", conn=conn)
    record_id = approved_record(conn, root="tfiles", rel=rel, name=name, action="remux_copy", size=1000)
    conn.execute("UPDATE library_file SET duration_seconds = ? WHERE id = ?", (duration, record_id))
    job_id = migrate.queue(conn, record_id, CFG)
    conn.execute("UPDATE job SET status = 'running', worker_id = NULL, plan = json_set(plan, '$.op', 'convert') WHERE id = ?", (job_id,))
    result = result if result is not None else {"op": "convert", "bytes": 600, "source_bytes": 1000, "sha256": "cd" * 32, "verified": "sha256",
                                               "output": {"duration": duration, "video": 1, "audio": 1, "subtitle": 0, "integrity": FULL},
                                               "vmaf": {"mean": 96.0, "min": 93.0, "floor": 93.0}}
    jobs_done(conn, job_id, result)
    overdue(conn, record_id)
    return record_id, job_id


def statuses(outcome):
    return {c["name"]: c["status"] for c in outcome["checks"]}


# ---------------------------------------------------------------- a plain copy
def test_a_hash_verified_copy_passes_and_leaves_a_record(conn):
    record_id, _ = armed_copy(conn)
    outcome = gate.record(conn, rec_of(conn, record_id), gate.evaluate(conn, rec_of(conn, record_id)))
    assert outcome["result"] == "passed" and statuses(outcome)["hash"] == "ok" and statuses(outcome)["copied"] == "ok"
    rec = rec_of(conn, record_id)
    assert rec["gate_status"] == "passed" and rec["gate_checked_at"]
    history = gate.history(conn, record_id)
    assert len(history) == 1 and history[0]["result"] == "passed" and history[0]["dest_sha256"] == "ab" * 32 and history[0]["dest_bytes"] == 1000
    gate.record(conn, rec_of(conn, record_id), gate.evaluate(conn, rec_of(conn, record_id)))
    assert len(gate.history(conn, record_id)) == 1                        # the same answer is not written twice


def test_a_copy_checked_by_size_only_does_not_count(conn):
    record_id, _ = finished_copy(conn, "7", rel="Downloads/Size.mkv", name="Size (2000).mkv")
    job = conn.execute("SELECT id FROM job WHERE ref_id = ? AND status = 'done'", (record_id,)).fetchone()[0]
    conn.execute("UPDATE job SET result = ? WHERE id = ?", (json.dumps({"op": "copy", "bytes": 1000, "sha256": "ab" * 32, "verified": "size"}), job))
    outcome = gate.evaluate(conn, rec_of(conn, record_id))
    assert outcome["result"] == "failed" and statuses(outcome)["hash"] == "fail" and "size only" in outcome["message"]


def test_a_source_that_changed_after_the_copy_fails(conn):
    record_id, _ = armed_copy(conn)
    conn.execute("UPDATE library_file SET source_revision = source_revision + 1 WHERE id = ?", (record_id,))
    outcome = gate.evaluate(conn, rec_of(conn, record_id))
    assert outcome["result"] == "failed" and statuses(outcome)["source_unchanged"] == "fail"


def test_a_file_with_no_finished_copy_fails(conn):
    record_id = approved_record(conn, root="tfiles", rel="Downloads/None.mkv", name="None (2001).mkv", action="copy_rename", size=1000)
    assert gate.evaluate(conn, rec_of(conn, record_id))["result"] == "failed"


# ---------------------------------------------------------------- a conversion
def test_a_fully_decoded_well_scored_conversion_passes(conn):
    record_id, _ = finished_convert(conn)
    outcome = gate.evaluate(conn, rec_of(conn, record_id))
    assert outcome["result"] == "passed", outcome["message"]
    assert {k: v for k, v in statuses(outcome).items() if k in ("size", "duration", "streams", "decode", "quality", "hash")} == dict.fromkeys(("size", "duration", "streams", "decode", "quality", "hash"), "ok")


@pytest.mark.parametrize("change,check", [
    ({"output": {"duration": 100.0, "video": 1, "audio": 1, "subtitle": 0, "integrity": "Tail Sample Passed (Partial)"}}, "decode"),
    ({"output": {"duration": 90.0, "video": 1, "audio": 1, "subtitle": 0, "integrity": FULL}}, "duration"),
    ({"output": {"duration": 100.0, "video": 1, "audio": 0, "subtitle": 0, "integrity": FULL}}, "streams"),
    ({"bytes": 1200}, "size"),
    ({"bytes": 5}, "size"),
    ({"vmaf": {"mean": 90.0, "min": 88.0, "floor": 93.0}}, "quality"),
    ({"vmaf": {"mean": 96.0, "min": 70.0, "floor": 93.0}}, "quality"),            # the average is fine but one part is far under: Borderline
])
def test_a_conversion_that_fails_any_check_is_kept(conn, change, check):
    base = {"op": "convert", "bytes": 600, "source_bytes": 1000, "sha256": "cd" * 32, "verified": "sha256",
            "output": {"duration": 100.0, "video": 1, "audio": 1, "subtitle": 0, "integrity": FULL}, "vmaf": {"mean": 96.0, "min": 93.0, "floor": 93.0}}
    record_id, _ = finished_convert(conn, result={**base, **change})
    outcome = gate.evaluate(conn, rec_of(conn, record_id))
    assert outcome["result"] == "failed" and statuses(outcome)[check] == "fail"


def test_an_unmeasured_score_blocks_only_when_the_setting_says_so(conn):
    result = {"op": "convert", "bytes": 600, "source_bytes": 1000, "sha256": "cd" * 32, "verified": "sha256",
              "output": {"duration": 100.0, "video": 1, "audio": 1, "subtitle": 0, "integrity": FULL}, "vmaf": {"skipped": "VMAF is not meaningful for HDR pictures"}}
    record_id, _ = finished_convert(conn, result=result)
    outcome = gate.evaluate(conn, rec_of(conn, record_id))
    assert outcome["result"] == "passed" and statuses(outcome)["quality"] == "skipped"
    settings.set_value("gate_require_vmaf", "1", conn=conn)
    assert gate.evaluate(conn, rec_of(conn, record_id))["result"] == "failed"


def test_a_full_decode_can_be_switched_off(conn):
    result = {"op": "convert", "bytes": 600, "source_bytes": 1000, "sha256": "cd" * 32, "verified": "sha256",
              "output": {"duration": 100.0, "video": 1, "audio": 1, "subtitle": 0, "integrity": "Tail Sample Passed (Partial)"}, "vmaf": {"mean": 96.0, "min": 93.0, "floor": 93.0}}
    record_id, _ = finished_convert(conn, result=result)
    assert gate.evaluate(conn, rec_of(conn, record_id))["result"] == "failed"
    settings.set_value("gate_full_decode", "0", conn=conn)
    assert gate.evaluate(conn, rec_of(conn, record_id))["result"] == "passed"


def test_a_conversion_waits_at_least_the_conversion_hold(conn):
    settings.set_value("source_delete_after_days", "7", conn=conn)
    record_id, _ = finished_convert(conn)
    rec = rec_of(conn, record_id)
    assert "14 days" in rec["source_delete_message"]                              # 7 chosen, conversions wait at least 14
    settings.set_value("hold_days_convert", "3", conn=conn)
    assert cleanup.hold_days(conn, "convert") == 7 and cleanup.hold_days(conn, "copy") == 7
    settings.set_value("source_delete_after_days", "0", conn=conn)
    assert cleanup.hold_days(conn, "convert") == 0                                # Off stays Off


# ---------------------------------------------------------------- Jellyfin must list the new file
def jellyfin_share(conn):
    storage.create(conn, {"name": "media", "protocol": "smb", "host": "tower", "share": "Media", "mount_point": "/mnt/tower/Media", "jellyfin_path": "/media"}) if storage.by_name(conn, "media") is None else None
    conn.execute("UPDATE storage_root SET jellyfin_path = '/media' WHERE name = 'media'")


def test_jellyfin_must_list_the_new_file_before_it_can_be_deleted(conn):
    record_id, _ = armed_copy(conn)
    jellyfin_share(conn)
    conn.execute("INSERT INTO src_jellyfin_item (item_id, type, name, first_seen, last_seen, path) VALUES ('x', 'movie', 'Other', datetime('now'), datetime('now'), '/media/Movies/Other/Other.mkv')")
    assert cleanup.sweep(conn) == 0
    rec = rec_of(conn, record_id)
    assert rec["gate_status"] == "blocked" and rec["source_delete_status"] == "waiting" and "Jellyfin does not list" in rec["source_delete_message"]
    conn.execute("INSERT INTO src_jellyfin_item (item_id, type, name, first_seen, last_seen, path) VALUES ('y', 'movie', 'Heat', datetime('now'), datetime('now'), '/media/Movies/Heat (1995)/Heat (1995).mkv')")
    settings.set_value("delete_needs_approval", "0", conn=conn)
    conn.execute("UPDATE library_file SET gate_checked_at = NULL WHERE id = ?", (record_id,))
    assert cleanup.sweep(conn) == 1


# ---------------------------------------------------------------- nothing is deleted without a yes
def test_a_file_that_passed_waits_for_approval_and_is_listed_in_the_report(conn):
    record_id, _ = armed_copy(conn)
    assert cleanup.sweep(conn) == 0
    rec = rec_of(conn, record_id)
    assert rec["source_delete_status"] == "waiting" and rec["gate_status"] == "passed" and "approval" in rec["source_delete_message"]
    assert conn.execute("SELECT COUNT(*) FROM job WHERE ref_type = 'library_source'").fetchone()[0] == 0
    report = cleanup.ready(conn)
    assert [i["id"] for i in report] == [record_id] and report[0]["gate_status"] == "passed" and not report[0]["approved"]
    assert cleanup.summary(conn)["ready"] == 1
    assert cleanup.approve_ready(conn, "Greg") == 1
    assert cleanup.sweep(conn) == 1
    job = conn.execute("SELECT plan FROM job WHERE ref_type = 'library_source'").fetchone()
    assert json.loads(job["plan"])["op"] == "delete_source" and rec_of(conn, record_id)["delete_approved_by"] == "Greg"


def test_approving_some_files_leaves_the_others_alone(conn):
    first, _ = armed_copy(conn, rel="Downloads/One.mkv", name="One (2001).mkv")
    second, _ = armed_copy(conn, rel="Downloads/Two.mkv", name="Two (2002).mkv")
    cleanup.sweep(conn)
    assert cleanup.approve_ready(conn, "Greg", ids={first}) == 1
    assert cleanup.sweep(conn) == 1 and rec_of(conn, first)["source_delete_status"] == "queued" and rec_of(conn, second)["source_delete_status"] == "waiting"


def test_a_failed_check_keeps_the_original_and_says_why(conn):
    record_id, _ = armed_copy(conn)
    conn.execute("UPDATE library_file SET migrated_dest_sha256 = 'ff' WHERE id = ?", (record_id,))
    assert cleanup.sweep(conn) == 0
    rec = rec_of(conn, record_id)
    assert rec["source_delete_status"] == "failed" and rec["gate_status"] == "failed" and rec["source_delete_message"].startswith("Kept:")
    with pytest.raises(ValueError, match="checks failed"):
        cleanup.approve(conn, record_id, "Greg")


def test_asking_to_delete_one_file_now_is_the_approval_but_not_a_way_around_the_checks(conn):
    record_id, _ = finished_copy(conn, "0", rel="Downloads/Now.mkv", name="Now (2003).mkv")
    conn.execute("UPDATE library_file SET migrated_dest_sha256 = 'ff' WHERE id = ?", (record_id,))
    with pytest.raises(ValueError, match="check did not pass"):
        cleanup.delete_now(conn, record_id, "Greg")
    conn.execute("UPDATE library_file SET migrated_dest_sha256 = ? WHERE id = ?", ("ab" * 32, record_id))
    job_id = cleanup.delete_now(conn, record_id, "Greg")
    assert job_id and rec_of(conn, record_id)["delete_approved_by"] == "Greg"


def test_releasing_a_kept_source_asks_for_a_new_approval(conn):
    record_id, _ = armed_copy(conn)
    cleanup.sweep(conn)
    cleanup.approve(conn, record_id, "Greg")
    cleanup.hold(conn, record_id, "Greg")
    cleanup.release(conn, record_id, "Greg")
    rec = rec_of(conn, record_id)
    assert rec["delete_approved_at"] is None and rec["gate_status"] is None and rec["source_delete_status"] == "waiting"


def test_approval_can_be_switched_off(conn):
    record_id, _ = armed_copy(conn)
    settings.set_value("delete_needs_approval", "0", conn=conn)
    assert cleanup.sweep(conn) == 1


# ---------------------------------------------------------------- the pages
def test_the_report_and_the_approve_button_work_over_http(client, conn):
    record_id, _ = armed_copy(conn)
    conn.commit()
    data = client.get("/api/library/delete-report").get_json()
    assert data["ok"] and [i["id"] for i in data["items"]] == [record_id] and data["items"][0]["gate_status"] == "passed" and data["total_bytes"] == 1000
    assert client.post("/api/library/delete-approve", json={"ids": []}).status_code == 400
    answer = client.post("/api/library/delete-approve", json={"all": True}).get_json()
    assert answer["ok"] and answer["approved"] == 1
    assert rec_of(conn, record_id)["delete_approved_at"]
    page = all_tabs(client, "/library")
    assert 'id="setNeedsApproval" checked' in page and 'id="deleteReportBtn"' in page and 'id="setHoldConvert" value="14"' in page
