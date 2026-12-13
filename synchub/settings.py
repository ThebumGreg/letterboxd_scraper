"""Key/value settings stored in app_setting, with validation shared with the UI."""
from config import DEFAULT_REQUEST_DELAY_RANGE, DEFAULT_USER_DELAY_RANGE
from settings_validation import validate_setting
from synchub import db

SECRET_FIELDS = ("tmdb_api_key", "jellyfin_api_key", "radarr_api_key", "sonarr_api_key", "apprise_urls", "dynu_api_key", "pushover_app_token", "webpush_vapid_private", "protect_api_key", "unifi_net_api_key")

DEFAULTS = {
    "scraper_interval_hours": "24", "radarr_interval_hours": "6", "sonarr_interval_hours": "6", "jellyfin_interval_hours": "6",
    "metadata_refresh_hours": "24", "queue_poll_seconds": "30", "synchub_url": "", "public_url": "", "webpush_vapid_private": "", "webpush_vapid_public": "", "jellyfin_events_keep_days": "7", "ddns_interval_minutes": "1", "access_guest_permissions": "dashboard,tv", "guest_max_rating": "1", "access_session_days": "30", "backup_keep": "7", "premigrate_keep": "3",
    "request_delay_min": str(DEFAULT_REQUEST_DELAY_RANGE[0]), "request_delay_max": str(DEFAULT_REQUEST_DELAY_RANGE[1]),
    "user_delay_min": str(DEFAULT_USER_DELAY_RANGE[0]), "user_delay_max": str(DEFAULT_USER_DELAY_RANGE[1]),
    "disable_jellyfin_connection": "0", "jellyfin_url": "", "jellyfin_server_id": "", "radarr_url": "", "sonarr_url": "",
    "radarr_enable_queue_addition": "0", "radarr_dry_run": "1", "radarr_max_in_progress": "5",
    "radarr_min_user_count": "1", "radarr_quality_profile_id": "1", "radarr_root_folder": "/movies",
    "sonarr_enable_queue_addition": "0", "sonarr_dry_run": "1", "sonarr_max_in_progress": "10",
    # missing titles are requested one at a time, this many minutes apart (and no more than a daily ceiling, 0 = none); a log purge keeps these many days of the API payload log
    "request_gap_minutes": "10", "request_daily_max": "0", "backup_slim": "1", "logs_keep_days": "30", "job_logs_keep_days": "30",
    "sonarr_min_user_count": "1", "sonarr_quality_profile_id": "1", "sonarr_root_folder": "/tv",
    "dvr_enabled": "0", "dvr_poll_seconds": "300", "dvr_path_prefixes": "/DVR", "dvr_counts_as_library": "1",
    "enable_notifications": "0", "notify_admin_profiles": "", "notify_history_keep_days": "90", "payload_logging_enabled": "0", "payload_retention_limit": "500",
    "log_service_jellyfin": "0", "log_service_radarr": "0", "log_service_sonarr": "0", "log_service_tmdb": "0", "log_service_dynu": "0",
    # the Library: the one share everything is brought into, how it is laid out, and how scans look at files
    "library_destination_root": "media", "library_tv_folder": "TV Shows", "library_movie_folder": "Movies",
    "library_integrity_mode": "metadata", "library_tail_seconds": "30",
    # downloads Radarr/Sonarr import: off, review (a person approves each one), auto (high-confidence plans run on their own); the original is kept on the worker this long
    "size_policy": "0", "tv_size_policy": "0", "gpu_encoding": "0", "vmaf_mode": "warn", "size_crf": "22", "size_preset": "medium",
    "dolby_vision_profile_5": "review", "dolby_vision_profile_7_8": "remux",
    # extra versions of a film (a smaller copy beside the original, shown by Jellyfin as another version) and Dolby Vision profile 7 to 8.1 (docs/DESIGN_ENCODING.md 13)
    "versions_on": "1", "variant_min_gb": "0", "variant_height": "1080", "variant_label": "1080p", "variant_crf": "23", "variant_maxrate_kbps": "8000", "variant_audio_kbps": "192",
    "variant_stereo": "1",
    # compression by video bitrate (Mbps) per picture height, how far over the ceiling a file must be before it is touched, a size that is compressed whatever the bitrate,
    # whether names are cleaned while files are brought in, and what happens to audio (keep, add_compatible, compatible_only); a conversion profile can override all of them
    "cap_mbps_2160": "35", "cap_mbps_1080": "12", "cap_mbps_720": "4", "cap_mbps_sd": "2", "tv_cap_share": "0.5", "size_trigger_factor": "1.5", "safety_gb_2160": "0", "safety_gb_1080": "0",
    "trigger_mbps_2160": "50", "trigger_mbps_1080": "25", "trigger_mbps_720": "0", "trigger_mbps_sd": "0", "rate_mode": "target",
    "clean_names": "1", "audio_mode": "add_compatible", "naming_style": "jellyfin", "naming_tmdb_ids": "0",
    "review_first": "always", "trust_after": "3", "preview_seconds": "45", "preview_keep_days": "7", "preview_auto": "1",
    "download_pipeline": "off", "originals_retention_days": "30", "originals_where": "share",
    # conversion profile used when none is chosen for a file; the source file is deleted this many days after a verified migration (0 = never);
    # what Radarr/Sonarr are told about the move (none, update_location, unmonitor, remove) and when (right after the copy, or only when the source is deleted)
    "library_default_profile": "1", "source_delete_after_days": "0", "hidden_delete_after_days": "0", "hide_source": "1", "arr_after_migration": "none", "arr_apply_when": "after_copy",
    # the verify gate (synchub/library/gate.py): a person approves every deletion; a converted file's original waits at least this many days; a conversion must have been fully decoded; Jellyfin must list the new file
    "delete_needs_approval": "1", "hold_days_convert": "14", "gate_full_decode": "1", "gate_require_jellyfin": "1", "gate_require_vmaf": "0", "hold_days_copy": "0",
    "offload_paused": "0", "offload_window_on": "1", "offload_window_start": "22:00", "offload_window_end": "01:30", "offload_concurrency": "1", "offload_gb_per_night": "0", "offload_pause_playing": "1", "offload_reserve_gb": "200",
    # UniFi Protect cameras on the TV remote: the console, the worker that runs the go2rtc relay and the app that shows a camera full screen (docs/CAMERAS.md)
    "protect_enabled": "0", "protect_host": "", "protect_verify_tls": "0", "protect_quality": "medium", "protect_relay_worker": "", "protect_relay_host": "", "protect_relay_addr": "", "protect_viewer_app": "org.videolan.vlc", "protect_cameras": "", "protect_stream_type": "mp4",
    # the morning TV dashboard (docs/TV_DASHBOARD.md) and the UniFi Network connection it uses to see a phone leave the Wi-Fi
    "dash_enabled": "0", "dash_tv": "", "dash_app": "com.phlox.tvwebbrowser", "dash_start": "06:30", "dash_end": "08:30", "dash_days": "mon,tue,wed,thu,fri", "dash_skip_busy": "1", "dash_sleep_after": "1",
    "dash_zip": "", "dash_units": "us", "dash_quote_on": "1", "dash_people": "[]", "dash_no_school": "", "dash_presence_from": "06:30", "dash_presence_grace": "3",
    "dash_countdowns": "", "dash_close_when_left": "0",
    # Welcome home page, the evening (tomorrow) screen and the quote source
    "dash_welcome_on": "0", "dash_welcome_seconds": "120", "dash_welcome_away": "15", "dash_welcome_gap": "60", "dash_welcome_quiet_on": "1", "dash_welcome_quiet_from": "22:00", "dash_welcome_quiet_to": "06:00",
    "dash_welcome_wake": "1", "dash_welcome_details": "1",
    # the Elf on the Shelf morning screen (plans/elf-morning-welcome-plan.md)
    "dash_elf_on": "0", "dash_elf_name": "Billy Bob", "dash_elf_start": "2026-12-03", "dash_elf_end": "2026-12-24", "dash_elf_dash_seconds": "180", "dash_elf_seconds": "120", "dash_elf_msg": "", "dash_elf_clue": "", "dash_elf_calm": "0", "dash_elf_wk_start": "07:30", "dash_elf_wk_end": "09:30", "dash_elf_idea_time": "21:00", "dash_elf_rescue_time": "06:00",
    "dash_new_on": "1", "dash_screensaver_off": "1", "dash_eve_on": "0", "dash_eve_start": "20:00", "dash_eve_end": "22:00", "dash_eve_days": "sun,mon,tue,wed,thu", "dash_quote_source": "quote",
    "unifi_net_host": "", "unifi_net_verify_tls": "0",
    # quality checks (docs/QUALITY.md): how many slices of a film a worker samples, how long each is, the score under which a film is flagged, whether new downloads are
    # checked (off or flag) and whether the Library clean-up checks the films it has not looked at yet, newest or oldest first
    "quality_samples": "10", "quality_slice_seconds": "30", "quality_flag_below": "60", "quality_on_download": "flag", "quality_after_convert": "1", "quality_scan_library": "0", "quality_scan_order": "newest", "quality_min_height": "1080", "quality_paused": "0", "quality_damage_pass": "0", "quality_check_first": "1",
    # compression test (docs/QUALITY.md): clips encoded and scored before a conversion, seconds in each, and how far under the VMAF floor the worst clip may be and still pass
    "ctest_clips": "4", "ctest_seconds": "15", "ctest_margin": "8", "ctest_before_convert": "1", "ctest_floor": "", "ctest_keep_clips": "0", "max_queued_conversions": "0",
    "library_exclude_folders": "@eaDir\n#recycle\n.Recycle.Bin\n$RECYCLE.BIN\nSystem Volume Information\nlost+found\n.Trash-*",
}


def get(key, default=None, conn=None):
    """Returns the stored value, else the supplied default, else the built-in default, else ''."""
    fallback = default if default is not None else DEFAULTS.get(key, "")

    def _read(c):
        row = c.execute("SELECT value FROM app_setting WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else fallback

    if conn is not None:
        return _read(conn)
    with db.connection() as c:
        return _read(c)


def set_value(key, value, conn=None):
    sql = "INSERT INTO app_setting (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value"
    if conn is not None:
        conn.execute(sql, (key, str(value)))
        return
    with db.connection() as c:
        c.execute(sql, (key, str(value)))


def get_all():
    with db.connection() as c:
        return {r["key"]: r["value"] for r in c.execute("SELECT key, value FROM app_setting")}


def save_form(form):
    """Validates and stores submitted settings. Blank secrets keep the stored value. Returns a list of error messages."""
    errors = []
    for key in DEFAULTS:
        raw = form.get(key)
        if raw is None:
            continue
        ok, result = validate_setting(key, raw)
        if ok:
            set_value(key, result)
        else:
            errors.append(result)
    for key in SECRET_FIELDS:
        value = (form.get(key) or "").strip()
        if value:
            set_value(key, value)
    return errors
