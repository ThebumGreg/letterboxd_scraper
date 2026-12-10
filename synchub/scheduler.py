"""Background jobs, scheduled from the interval settings (0 hours switches a job off)."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from synchub import ddns, settings, tasks
from synchub.notifications import dispatch, watch

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler()


def interval_hours(key, default):
    """A missing, non-numeric or negative stored value falls back to the default instead of breaking startup."""
    try:
        hours = int(float(settings.get(key, str(default))))
    except (TypeError, ValueError):
        logger.warning(f"Invalid value for {key}; using {default}.")
        return default
    return hours if hours >= 0 else default


def queue_poll_seconds():
    """How often download progress is checked (0 = never). Anything between 1 and 9 is raised to 10 so a typo cannot hammer the services."""
    seconds = interval_hours("queue_poll_seconds", 30)
    return 0 if seconds == 0 else max(10, seconds)


REAPER_SECONDS = 30
NOTIFY_SECONDS = 30       # how often the outbox is looked at (it sends nothing while the administrator's switch is off)


def dvr_poll_seconds():
    """How often Jellyfin's recording schedule is read (0 = never; 1 to 59 is raised to 60)."""
    seconds = interval_hours("dvr_poll_seconds", 300)
    return 0 if seconds == 0 else max(60, seconds)


def _reap_jobs():
    """Takes back jobs whose worker has gone silent."""
    from synchub import db, jobs
    with db.connection() as conn:
        jobs.reap(conn)


def _purge_previews():
    from synchub import previews
    previews.purge()


def _record_storage():
    from synchub import data_usage
    data_usage.record_today()


def _follow_better_copies():
    from synchub import better_copy
    better_copy.refresh_tracking()


def _quality_pass():
    from synchub import db, quality
    with db.connection() as conn:
        quality.rescore_stale(conn)
    queued = quality.library_step()
    if queued:
        logger.info(f"[quality] the Library pass queued {queued} check(s).")


def _announce_aired():
    from synchub import db
    from synchub.notifications import arrivals
    with db.connection() as conn:
        arrivals.announce_aired(conn)


def _prune_jellyfin_events():
    from synchub import jellyfin_events
    removed = jellyfin_events.prune()
    if removed:
        logger.info(f"Removed {removed} Jellyfin event(s) older than the retention setting.")


def _purge_logs():
    from synchub import log_purge
    log_purge.purge_and_report()


def _daily_picks():
    from synchub import discover
    sent = discover.send_daily_picks()
    if sent:
        logger.info(f"Queued {sent} daily picks notification(s).")


def _dashboard_tick():
    from synchub.dashboard import show
    show.tick()


def _elf_tick():
    from synchub.dashboard import elf
    elf.tick()


def _dashboard_presence():
    from synchub.dashboard import home
    home.poll()


def _dashboard_welcome_close():
    from synchub.dashboard import welcome
    welcome.tick()


def _scrape_job():
    for step in (tasks.scrape_letterboxd, tasks.scrape_serializd, tasks.resolve_letterboxd_ids, tasks.reconcile):
        step()


JOBS = (
    ("job_scrape", "scraper_interval_hours", 24, _scrape_job),
    ("job_jellyfin", "jellyfin_interval_hours", 6, tasks.with_reconcile(tasks.sync_jellyfin_movies, tasks.sync_jellyfin_tv, tasks.sync_watch_state)),
    ("job_radarr", "radarr_interval_hours", 6, tasks.with_reconcile(tasks.sync_radarr)),
    ("job_sonarr", "sonarr_interval_hours", 6, tasks.with_reconcile(tasks.sync_sonarr)),
)


def automation_gap_minutes():
    """How often missing titles are requested: the gap between requests, at least a minute."""
    try:
        return max(1, int(settings.get("request_gap_minutes")))
    except (TypeError, ValueError):
        return 10


def configure():
    scheduler.remove_all_jobs()
    scheduler.add_job(ddns.run_update, "interval", minutes=ddns.interval_minutes(), id="job_ddns", max_instances=1, coalesce=True)
    for job_id, key, default, fn in JOBS:
        hours = interval_hours(key, default)
        if hours > 0:
            scheduler.add_job(fn, "interval", hours=hours, id=job_id, max_instances=1, coalesce=True)
    scheduler.add_job(_dashboard_tick, "interval", seconds=60, id="job_dashboard", max_instances=1, coalesce=True)
    scheduler.add_job(_elf_tick, "interval", seconds=60, id="job_elf", max_instances=1, coalesce=True)
    scheduler.add_job(_dashboard_presence, "interval", seconds=60, id="job_dashboard_presence", max_instances=1, coalesce=True)
    scheduler.add_job(_dashboard_welcome_close, "interval", seconds=15, id="job_dashboard_welcome_close", max_instances=1, coalesce=True)
    scheduler.add_job(_reap_jobs, "interval", seconds=REAPER_SECONDS, id="job_reaper", max_instances=1, coalesce=True)
    scheduler.add_job(_prune_jellyfin_events, "interval", hours=24, id="job_prune_jellyfin_events", max_instances=1, coalesce=True)
    scheduler.add_job(_purge_logs, "interval", hours=24, id="job_purge_logs", max_instances=1, coalesce=True)
    scheduler.add_job(_follow_better_copies, "interval", minutes=1, id="job_better_copy_tracking", max_instances=1, coalesce=True)
    scheduler.add_job(_quality_pass, "interval", minutes=5, id="job_quality_pass", max_instances=1, coalesce=True)
    scheduler.add_job(_purge_previews, "interval", hours=6, id="job_purge_previews", max_instances=1, coalesce=True)
    scheduler.add_job(_record_storage, "cron", hour=4, minute=15, id="job_storage_history", max_instances=1, coalesce=True, misfire_grace_time=3600)
    scheduler.add_job(dispatch.run_due, "interval", seconds=NOTIFY_SECONDS, id="job_notify", max_instances=1, coalesce=True)
    scheduler.add_job(watch.check, "interval", seconds=NOTIFY_SECONDS, id="job_notify_watch", max_instances=1, coalesce=True)
    scheduler.add_job(_announce_aired, "interval", hours=1, id="job_notify_aired", max_instances=1, coalesce=True)
    scheduler.add_job(_daily_picks, "cron", hour=8, minute=0, id="job_daily_picks", max_instances=1, coalesce=True, misfire_grace_time=3600)
    scheduler.add_job(dispatch.prune_history, "interval", hours=24, id="job_notify_prune", max_instances=1, coalesce=True)
    from synchub import backup
    if backup.keep_count():
        scheduler.add_job(tasks.backup_database, "cron", hour=3, minute=30, id="job_backup", max_instances=1, coalesce=True, misfire_grace_time=3600)
    gap = automation_gap_minutes()
    scheduler.add_job(tasks.request_missing, "interval", minutes=gap, id="job_requests", max_instances=1, coalesce=True)
    dvr_seconds = dvr_poll_seconds()
    if dvr_seconds > 0 and settings.get("dvr_enabled") == "1":
        scheduler.add_job(tasks.sync_dvr, "interval", seconds=dvr_seconds, id="job_dvr", max_instances=1, coalesce=True)
    seconds = queue_poll_seconds()
    if seconds > 0:
        scheduler.add_job(tasks.poll_queues, "interval", seconds=seconds, id="job_queue_poll", max_instances=1, coalesce=True)


def start():
    configure()
    if not scheduler.running:
        scheduler.start()
