# settings_validation.py
from urllib.parse import urlparse

_SWITCH_KEYS = {
    "disable_jellyfin_connection", "radarr_enable_library_sync", "radarr_enable_queue_addition", "radarr_dry_run",
    "sonarr_enable_library_sync", "sonarr_enable_queue_addition", "sonarr_dry_run", "enable_notifications",
    "payload_logging_enabled", "backup_slim", "dvr_enabled", "dvr_counts_as_library", "versions_on", "hide_source", "delete_needs_approval", "offload_paused", "offload_window_on", "offload_pause_playing", "gate_full_decode", "gate_require_jellyfin", "gate_require_vmaf", "variant_stereo", "clean_names", "naming_tmdb_ids", "size_policy", "tv_size_policy", "gpu_encoding", "preview_auto", "quality_scan_library", "quality_paused", "ctest_before_convert", "quality_damage_pass", "quality_check_first", "quality_after_convert", "log_service_jellyfin", "log_service_radarr", "log_service_sonarr",
    "log_service_tmdb", "log_service_dynu", "protect_enabled", "protect_verify_tls",
    "dash_enabled", "dash_close_when_left", "dash_skip_busy", "dash_sleep_after", "dash_quote_on", "unifi_net_verify_tls",
    "dash_welcome_on", "dash_welcome_quiet_on", "dash_welcome_wake", "dash_welcome_details", "dash_eve_on", "dash_new_on", "dash_screensaver_off", "ctest_keep_clips", "dash_elf_on", "dash_elf_calm",
}
_INT_RANGES = {
    "scraper_interval_hours": (0, 8760), "letterboxd_interval_hours": (0, 8760), "serializd_interval_hours": (0, 8760),
    "radarr_interval_hours": (0, 8760), "sonarr_interval_hours": (0, 8760), "jellyfin_interval_hours": (0, 8760),
    "radarr_min_user_count": (1, 1000), "sonarr_min_user_count": (1, 1000),
    "radarr_quality_profile_id": (1, 1_000_000), "sonarr_quality_profile_id": (1, 1_000_000),
    "payload_retention_limit": (1, 100_000), "metadata_refresh_hours": (1, 8760), "queue_poll_seconds": (0, 3600), "dvr_poll_seconds": (0, 86400),
    "library_tail_seconds": (5, 600), "jellyfin_events_keep_days": (0, 36500), "notify_history_keep_days": (0, 36500), "ddns_interval_minutes": (1, 60), "access_session_days": (1, 365), "backup_keep": (0, 365), "premigrate_keep": (1, 50), "radarr_max_in_progress": (1, 500), "sonarr_max_in_progress": (1, 500), "request_gap_minutes": (1, 1440), "request_daily_max": (0, 1000), "logs_keep_days": (0, 36500), "job_logs_keep_days": (0, 36500), "size_crf": (14, 35), "trust_after": (1, 50), "preview_seconds": (30, 60), "preview_keep_days": (1, 365), "originals_retention_days": (0, 3650), "variant_height": (240, 2160), "variant_crf": (14, 35), "variant_maxrate_kbps": (500, 100000), "variant_audio_kbps": (64, 640),
    "library_default_profile": (1, 1_000_000), "hold_days_convert": (0, 365), "hold_days_copy": (0, 365), "offload_concurrency": (1, 2), "offload_gb_per_night": (0, 100000), "offload_reserve_gb": (0, 100000), "quality_samples": (1, 24), "ctest_clips": (2, 8), "ctest_seconds": (10, 30), "ctest_margin": (0, 30), "max_queued_conversions": (0, 500), "quality_slice_seconds": (10, 120), "quality_flag_below": (1, 100), "quality_min_height": (0, 4320), "dash_presence_grace": (1, 30), "dash_welcome_seconds": (20, 900), "dash_welcome_away": (1, 240), "dash_welcome_gap": (0, 720), "dash_elf_dash_seconds": (0, 3600), "dash_elf_seconds": (20, 3600),
}
_FLOAT_KEYS = {"cap_mbps_2160", "cap_mbps_1080", "cap_mbps_720", "cap_mbps_sd", "tv_cap_share", "size_trigger_factor", "trigger_mbps_2160", "trigger_mbps_1080", "trigger_mbps_720", "trigger_mbps_sd", "safety_gb_2160", "safety_gb_1080", "variant_min_gb", "request_delay_min", "request_delay_max", "user_delay_min", "user_delay_max", "movie_max_gb", "movie_target_gb", "tv_max_gb_per_hour", "tv_target_gb_per_hour"}
_URL_KEYS = {"jellyfin_url", "radarr_url", "sonarr_url", "synchub_url", "public_url"}
_PATH_KEYS = {"radarr_root_folder", "sonarr_root_folder"}
_CHOICES = {"rate_mode": {"target", "quality"}, "audio_mode": {"keep", "add_compatible", "compatible_only"}, "naming_style": {"jellyfin", "current"}, "tv_metadata_provider": {"tmdb", "sonarr"}, "library_integrity_mode": {"metadata", "tail", "full"}, "download_pipeline": {"off", "review", "auto"}, "originals_where": {"share", "worker"}, "vmaf_mode": {"off", "warn", "hold"}, "quality_on_download": {"off", "flag"}, "quality_scan_order": {"newest", "oldest"}, "protect_quality": {"high", "medium", "low"}, "protect_stream_type": {"mp4", "rtsp", "hls"}, "dash_units": {"us", "metric"}, "dash_quote_source": {"quote", "joke", "fact", "history", "rotate"}, "size_preset": {"fast", "medium", "slow", "slower"}, "review_first": {"always", "until_trusted", "low_confidence_only", "never"}, "dolby_vision_profile_5": {"review", "hdr10"}, "dolby_vision_profile_7_8": {"review", "hdr10", "remux", "leave"},
            "source_delete_after_days": {"0", "7", "14", "30"}, "hidden_delete_after_days": {"0", "7", "14", "30", "60", "90"}, "arr_after_migration": {"none", "update_location", "unmonitor", "remove"}, "arr_apply_when": {"after_copy", "with_source_delete"}}
_FOLDER_NAME_KEYS = {"library_tv_folder", "library_movie_folder"}

# The Servarr dropdowns submit this text if loading their options never finished.
_PLACEHOLDER = "Loading..."


def validate_setting(key, value):
    """Returns (ok, cleaned_value_or_error_message) for a submitted setting."""
    value = (value or "").strip()

    if key == "notify_admin_profiles":
        parts = [p.strip() for p in value.split(",") if p.strip()]
        return (True, ",".join(parts)) if all(p.isdigit() for p in parts) else (False, "Choose administrators from the list.")

    if key == "ctest_floor":                         # the VMAF score a film must reach in a compression test; blank = the worker's own floor by resolution
        if not value:
            return True, ""
        try:
            number = float(value)
        except ValueError:
            return False, "The VMAF to keep must be a number."
        return (True, f"{number:g}") if 50 <= number <= 100 else (False, "The VMAF to keep must be between 50 and 100.")

    if key in ("offload_window_start", "offload_window_end"):
        parts = value.split(":")
        if len(parts) == 2 and all(p.isdigit() for p in parts) and 0 <= int(parts[0]) <= 23 and 0 <= int(parts[1]) <= 59:
            return True, f"{int(parts[0]):02d}:{int(parts[1]):02d}"
        return False, "Give the time as HH:MM, for example 22:00."

    if key in _SWITCH_KEYS:
        return (True, value) if value in ("0", "1") else (False, f"{key} must be 0 or 1.")

    if key in _INT_RANGES:
        low, high = _INT_RANGES[key]
        try:
            number = int(value)
        except ValueError:
            return False, f"{key} must be a whole number."
        if not low <= number <= high:
            return False, f"{key} must be between {low} and {high}."
        return True, str(number)

    if key in _FLOAT_KEYS:
        try:
            number = float(value)
        except ValueError:
            return False, f"{key} must be a number."
        if number < 0:
            return False, f"{key} cannot be negative."
        return True, value

    if key in _URL_KEYS:
        if not value:
            return True, ""
        parsed = urlparse(value)
        if key == "public_url" and parsed.scheme == "https" and parsed.netloc and not parsed.path.strip("/"):
            return True, value.rstrip("/")
        if key == "public_url":
            return False, "The public HTTPS address must look like https://synchub.example.com (https, no path)."
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return True, value
        return False, f"{key} must be a valid http(s) URL."

    if key in _PATH_KEYS:
        if not value or value == _PLACEHOLDER:
            return False, f"{key} must be a folder path."
        return True, value

    if key in _FOLDER_NAME_KEYS:
        bad = set('<>:"/\\|?*') & set(value)
        if not value or bad or value != value.strip() or value.endswith(".") or any(ord(c) < 32 for c in value) or len(value) > 80:
            return False, f"{key} must be a folder name without / \\ : * ? \" < > | and not ending in a dot."
        return True, value

    if key == "library_destination_root":
        import re
        value = value.lower()
        return (True, value) if re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", value) else (False, "The destination share is one of the names on the Storage page (lowercase letters, numbers, - and _).")

    if key == "variant_label":
        import re
        return (True, value) if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._+-]{0,19}", value) else (False, "The version's name is up to 20 letters, numbers, spaces, dots, dashes or underscores (for example 1080p).")

    if key == "library_exclude_folders":
        lines = [line.strip() for line in value.replace("\r", "").split("\n") if line.strip()]
        if any(len(line) > 200 or "\x00" in line for line in lines):
            return False, "Each excluded folder must be a name, a wildcard or share:folder, at most 200 characters."
        return True, "\n".join(lines)

    if key == "dvr_path_prefixes":
        parts = [p.strip().rstrip("/\\") for p in value.replace("\r", "").replace("\n", ",").split(",") if p.strip()]
        if any(not p.startswith("/") or "\x00" in p or len(p) > 200 for p in parts):
            return False, "dvr_path_prefixes must be folder paths as Jellyfin sees them, starting with /, separated by commas."
        return True, ",".join(parts)

    if key == "dash_people":
        from synchub.dashboard import config
        return config.clean_people(value)

    if key == "dash_no_school":
        from synchub.dashboard import config
        return config.clean_no_school(value)

    if key == "dash_countdowns":
        from synchub.dashboard import config
        return config.clean_countdowns(value)

    if key in ("dash_start", "dash_end", "dash_presence_from", "dash_eve_start", "dash_eve_end", "dash_welcome_quiet_from", "dash_welcome_quiet_to", "dash_elf_wk_start", "dash_elf_wk_end", "dash_elf_idea_time", "dash_elf_rescue_time"):
        import re
        return (True, value) if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value) else (False, f"{key} is a time like 06:30.")

    if key in ("dash_days", "dash_eve_days"):
        days = [d for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun") if d in value.split(",")]
        return True, ",".join(days)

    if key in ("dash_elf_name", "dash_elf_msg", "dash_elf_clue"):          # short free text for the TV; no markup, one line
        text = " ".join(value.split())
        limit = 40 if key == "dash_elf_name" else 200
        return (True, text) if len(text) <= limit and "<" not in text and ">" not in text else (False, f"{key} is plain text up to {limit} characters.")

    if key in ("dash_elf_start", "dash_elf_end"):
        from datetime import date
        try:
            date.fromisoformat(value)
        except ValueError:
            return False, f"{key} is a date like 2026-12-03."
        return True, value

    if key == "dash_zip":
        import re
        return (True, value) if not value or re.fullmatch(r"\d{5}|-?\d{1,2}(\.\d+)?\s*,\s*-?\d{1,3}(\.\d+)?", value) else (False, "Enter a 5 digit US ZIP code, or latitude and longitude like 40.71, -74.00.")

    if key == "dash_tv":
        import re
        return (True, value) if re.fullmatch(r"[A-Za-z0-9_.-]{0,60}", value) else (False, "Choose a TV from the list.")

    if key == "dash_app":
        import re
        return (True, value) if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+", value) else (False, "The browser app is an Android package name such as com.phlox.tvwebbrowser.")

    if key in ("protect_host", "protect_relay_host", "unifi_net_host"):
        import re
        host = re.sub(r"^[a-z]+://", "", value, flags=re.I).split("/")[0].strip()
        return (True, host) if re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?(:\d{1,5})?", host) or not host else (False, f"{key} is an address such as 192.168.1.1, without http:// or a path.")

    if key == "protect_relay_worker":
        return (True, value) if value == "" or value.isdigit() else (False, "Choose a worker from the list.")

    if key == "protect_viewer_app":
        import re
        return (True, value) if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+", value) else (False, "The viewer app is an Android package name such as org.videolan.vlc.")

    if key in _CHOICES:
        return (True, value) if value in _CHOICES[key] else (False, f"{key} must be one of {sorted(_CHOICES[key])}.")

    return True, value
