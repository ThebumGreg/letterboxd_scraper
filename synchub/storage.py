"""Storage roots: the shares the workers read from and write to, named once so every job and every worker agrees.

A job never carries a machine's path. It says "media: Movies/X.mkv" and each worker mounts the root `media` at the same mount point.
SyncHub cannot mount anything on a worker PC, but it holds the definitions and writes the files that make the mount happen
(a Docker compose file, or `/etc/fstab` lines; `agent/setup-worker.sh` fetches them from the worker API and applies them). A user name and password
for a share never enter SyncHub: they stay on the worker PC (its `.env`, or the private credentials file the setup script writes).
"""
import hashlib
import ipaddress
import json
import re

MARKER = ".synchub-root"          # a file in the top folder of each root holding the root's name: proof that the right share is mounted
PROTOCOLS = {"smb": "SMB (Windows file sharing)", "nfs": "NFS", "local": "Already mounted on the worker PC"}
DEFAULT_OPTIONS = {"smb": "vers=3.0", "nfs": "nfsvers=4,hard", "local": ""}
WORK_MOUNT = "/work"              # inside the worker's container
REPO_URL = "https://github.com/ThebumGreg/letterboxd_scraper.git"
SETUP_ORDER = (".env", "docker-compose.yml", "synchub-agent.ini", "fstab")      # the order the page shows the files in (JSON objects have none)
QUICK_SETUP = "setup-worker.sh"   # not a file SyncHub makes: the page's first tab, holding the one command that does everything the files below do

_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
_SMB_SHARE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,79}$")
_PATH = re.compile(r"^/[A-Za-z0-9 ._/-]*$")
_MOUNT = re.compile(r"^/[A-Za-z0-9._/-]+$")
_OPTIONS = re.compile(r"^[A-Za-z0-9=,._:-]*$")
_SECRET_OPTION = re.compile(r"(^|,)\s*(user|username|password|pass|passwd|credentials|cred)\s*=", re.I)
_APP_PATH = re.compile(r"^/[^\x00-\x1f\\]*$")


class StorageError(Exception):
    """A storage setting that cannot be used; the message is meant for the user."""


def clean_rel(rel):
    """A path inside a root: relative, forward slashes, no '..'. Raises StorageError."""
    rel = str(rel or "").replace("\\", "/").strip().strip("/")
    parts = rel.split("/")
    if not rel or any(p in ("", ".", "..") for p in parts) or any(ord(c) < 32 for c in rel):
        raise StorageError("Give a path inside the share, such as Movies/Heat (1995)/Heat (1995).mkv. It cannot contain '..' or empty parts.")
    if len(rel) > 1000:
        raise StorageError("That path is too long.")
    return "/".join(parts)


def _path(value, label, pattern, absolute_hint):
    value = str(value or "").strip()
    if not pattern.match(value) or any(p == ".." for p in value.split("/")):
        raise StorageError(f"{label} must be {absolute_hint}.")
    return value.rstrip("/") or "/"


def validate(data):
    """Checks one root's settings and returns them cleaned. Raises StorageError."""
    data = data if isinstance(data, dict) else {}
    name = str(data.get("name") or "").strip().lower()
    if not _NAME.match(name):
        raise StorageError("The name is what jobs call this share: lowercase letters, numbers, - and _ (for example media or tfiles).")
    protocol = str(data.get("protocol") or "").strip().lower()
    if protocol not in PROTOCOLS:
        raise StorageError("Choose SMB, NFS or already mounted.")
    label = " ".join(str(data.get("label") or "").split())[:80] or None
    host = str(data.get("host") or "").strip()
    if protocol in ("smb", "nfs"):
        if not _HOST.match(host):
            raise StorageError("Enter the Unraid server's address, such as 192.168.1.10 or tower.")
    else:
        host = ""
    if protocol == "smb":
        share = str(data.get("share") or "").strip().strip("/")
        if not _SMB_SHARE.match(share):
            raise StorageError("The share name is the name shown under Shares in Unraid, such as Media (no slashes).")
    elif protocol == "nfs":
        share = _path(data.get("share"), "The export path", _PATH, "the path Unraid exports, such as /mnt/user/Media")
    else:
        share = _path(data.get("share"), "The folder", _PATH, "the folder already mounted on the worker PC, such as /mnt/tower/Media")
    mount_point = _path(data.get("mount_point"), "The mount point", _MOUNT, "where workers see it, such as /mnt/tower/Media (letters, numbers, . _ - and /)")
    if mount_point == "/":
        raise StorageError("The mount point cannot be the top folder.")
    options = str(data.get("options") if data.get("options") is not None else "").strip().strip(",")
    if not options:
        options = DEFAULT_OPTIONS[protocol]
    if protocol == "local":
        options = ""
    if _SECRET_OPTION.search(options):
        raise StorageError("Do not put a user name or password in the options. Use the share login box on this page (it is stored encrypted and sent only to your workers).")
    if not _OPTIONS.match(options):
        raise StorageError("Mount options are letters, numbers and = , . _ : - only.")
    paths = {}
    for key, label_text in (("jellyfin_path", "Jellyfin"), ("radarr_path", "Radarr"), ("sonarr_path", "Sonarr")):
        value = str(data.get(key) or "").strip()
        if value and not _APP_PATH.match(value):
            raise StorageError(f"The path {label_text} sees must start with / (for example /data/media).")
        paths[key] = value.rstrip("/") or None if value else None
    paths["jellyfin_extra_paths"] = normalize_mappings(data.get("jellyfin_extra_paths"))
    own_login = 1 if protocol == "smb" and str(data.get("own_login") or "0").lower() in ("1", "true", "yes", "on") else 0
    if own_login and name == "smb":
        raise StorageError("A share with its own login cannot be called 'smb' (that name is the shared login's file). Choose another name.")
    alerts = {}
    for key, label_text, high in (("alert_free_gb", "The free space limit in GB", 1_000_000), ("alert_free_percent", "The free space limit in percent", 90)):
        raw = data.get(key)
        if raw in (None, "", 0, "0"):
            alerts[key] = None
            continue
        try:
            number = int(raw)
        except (TypeError, ValueError):
            raise StorageError(f"{label_text} must be a whole number (leave it empty for no warning).")
        if not 1 <= number <= high:
            raise StorageError(f"{label_text} must be between 1 and {high:,}.")
        alerts[key] = number
    return {"name": name, "label": label, "protocol": protocol, "host": host or None, "share": share, "options": options, "mount_point": mount_point, "own_login": own_login, **alerts, **paths}


DEFAULT_CRED_FILE = "/etc/synchub-smb.cred"


def cred_path(root):
    """The credentials file the workers' fstab line names for an SMB share: the shared login's file, or a file of its own for a share with its own login."""
    return f"/etc/synchub-{root['name']}.cred" if root.get("own_login") else DEFAULT_CRED_FILE


# ---------------------------------------------------------------- how another program sees a share
def parse_mappings(text):
    """[(path the program sees, folder inside the share)] from lines like `/OldMovie = Old Movies`. Raises StorageError for a line that is not one."""
    out = []
    for number, line in enumerate(str(text or "").replace("\r", "").split("\n"), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        prefix, sep, folder = (part.strip() for part in line.partition("="))
        folder = folder.replace("\\", "/").strip("/")
        if not sep or not _APP_PATH.match(prefix) or prefix.rstrip("/") == "" or ".." in folder.split("/") or "\x00" in folder:
            raise StorageError(f"Line {number} should look like /OldMovie = Old Movies: the path Jellyfin sees, an equals sign, then the folder inside the share (leave it empty for the whole share).")
        out.append((prefix.rstrip("/"), folder))
    return out


def normalize_mappings(text):
    """The mappings as stored (one clean `path = folder` per line), or None when there are none."""
    lines = [f"{prefix} = {folder}" for prefix, folder in parse_mappings(text)]
    return "\n".join(lines) or None


def app_mappings(root, service="jellyfin"):
    """Every (path the program sees, folder inside the share) for one share: the plain path stands for the whole share, the extra lines for parts of it."""
    out = []
    base = (root.get(f"{service}_path") or "").rstrip("/")
    if base:
        out.append((base, ""))
    if service == "jellyfin":
        try:
            out.extend(parse_mappings(root.get("jellyfin_extra_paths")))
        except StorageError:
            pass
    return out


def to_app_path(root, rel, service="jellyfin"):
    """The path a program sees for a file in the share, using the mapping with the longest folder that holds it. None when no mapping covers the file."""
    rel = str(rel or "").strip("/")
    best = None
    for prefix, folder in app_mappings(root, service):
        if not folder or rel.casefold() == folder.casefold() or rel.casefold().startswith(folder.casefold() + "/"):
            if best is None or len(folder) > len(best[1]):
                best = (prefix, folder)
    if best is None:
        return None
    rest = rel[len(best[1]):].strip("/")
    return f"{best[0]}/{rest}" if rest else best[0]


def from_app_path(roots, path, service="jellyfin"):
    """(share name, path inside the share) for a path as a program sees it, using the longest matching prefix over every share (two equal prefixes: the one that names a folder wins). None when nothing matches."""
    path = str(path or "").replace("\\", "/")
    best = None
    for root in roots:
        for prefix, folder in app_mappings(root, service):
            if path.casefold().startswith(prefix.casefold() + "/") and (best is None or (len(prefix), bool(folder)) > (len(best[0]), bool(best[2]))):      # on a tie the mapping with a folder is the more specific one
                best = (prefix, root["name"], folder)
    if best is None:
        return None
    rest = path[len(best[0]) + 1:].strip("/")
    return best[1], "/".join(p for p in (best[2], rest) if p)


# ---------------------------------------------------------------- managing roots
def get(conn, root_id):
    r = conn.execute("SELECT * FROM storage_root WHERE id = ?", (root_id,)).fetchone()
    return dict(r) if r else None


def by_name(conn, name):
    r = conn.execute("SELECT * FROM storage_root WHERE name = ?", (name,)).fetchone()
    return dict(r) if r else None


def list_all(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM storage_root ORDER BY name")]


def _check_unique(conn, cleaned, root_id=None):
    for other in list_all(conn):
        if other["id"] == root_id:
            continue
        if other["name"] == cleaned["name"]:
            raise StorageError(f"There is already a share called '{cleaned['name']}'.")
        a, b = cleaned["mount_point"], other["mount_point"]
        if a == b or a.startswith(b + "/") or b.startswith(a + "/"):
            raise StorageError(f"The mount point {a} overlaps {other['name']}'s ({b}). Every share needs its own folder, not one inside another.")


def mapping_warning(conn):
    """A sentence when two Jellyfin mappings use the same path (on one share or two): the one that names a folder wins, which is rarely what was meant when a share's main
    path is also in its 'other mounts' lines. '' when every path is used once."""
    seen, notes = {}, []
    for root in list_all(conn):
        for prefix, folder in app_mappings(root, "jellyfin"):
            if prefix in seen:
                notes.append(f"{prefix} is used twice (by {seen[prefix]} and {root['name']}{' / ' + folder if folder else ''})")
            else:
                seen[prefix] = f"{root['name']}{' / ' + folder if folder else ''}"
    return ("Warning: " + "; ".join(notes) + ". Files are matched to the mapping that names a folder; clear the share's main Jellyfin path if Jellyfin mounts only pieces of it.") if notes else ""


def create(conn, data):
    cleaned = validate(data)
    _check_unique(conn, cleaned)
    columns = list(cleaned)
    return conn.execute(f"INSERT INTO storage_root ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})", [cleaned[c] for c in columns]).lastrowid


def _in_use(conn, name):
    return conn.execute("SELECT COUNT(*) FROM job WHERE status IN ('queued', 'running', 'needs_review') AND (source_root = ? OR dest_root = ?)", (name, name)).fetchone()[0]


def update(conn, root_id, data):
    current = get(conn, root_id)
    if current is None:
        raise StorageError("That share no longer exists.")
    cleaned = validate({**current, **(data if isinstance(data, dict) else {})})
    _check_unique(conn, cleaned, root_id)
    if cleaned["name"] != current["name"] and _in_use(conn, current["name"]):
        raise StorageError(f"Jobs are waiting or running on '{current['name']}'. Rename it when they have finished.")
    conn.execute(f"UPDATE storage_root SET {', '.join(f'{c} = ?' for c in cleaned)} WHERE id = ?", [*cleaned.values(), root_id])
    if cleaned["name"] != current["name"]:                      # the share's own login is kept under its name
        from synchub import settings
        token = settings.get(_login_key(current["name"]), "", conn=conn)
        if token:
            settings.set_value(_login_key(cleaned["name"]), token, conn=conn)
            clear_smb_login(conn, current["name"])
    if not cleaned["own_login"] and current.get("own_login"):
        clear_smb_login(conn, cleaned["name"])                   # back to the shared login: the stored one is not kept around


def delete(conn, root_id):
    current = get(conn, root_id)
    if current is None:
        raise StorageError("That share no longer exists.")
    waiting = _in_use(conn, current["name"])
    if waiting:
        raise StorageError(f"{waiting} job(s) are waiting or running on '{current['name']}'. Cancel them first.")
    conn.execute("DELETE FROM storage_root WHERE id = ?", (root_id,))
    clear_smb_login(conn, current["name"])


def for_agent(conn):
    """What a worker is told at registration: each root, where to find it, and the marker file that proves it is the right share."""
    return [{"name": r["name"], "mount_point": r["mount_point"], "marker": MARKER, "marker_text": r["name"]} for r in list_all(conn)]


def display_path(root, rel=""):
    """A path as people know it: //server/share/folder for SMB, server:/export/folder for NFS, the folder itself for one already mounted."""
    rel = str(rel or "").strip("/")
    if root["protocol"] == "smb":
        base = f"//{root['host']}/{root['share']}"
    elif root["protocol"] == "nfs":
        base = f"{root['host']}:{root['share']}"
    else:
        base = root["share"]
    return f"{base}/{rel}" if rel else base


def roots_hash(conn):
    """A short fingerprint of what for_agent returns, so an agent can tell when the list of shares changed."""
    return hashlib.sha1(json.dumps(for_agent(conn), sort_keys=True).encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- jobs on roots
def queue_test_copy(conn, source_root, source_rel, dest_root, dest_rel, worker_id=None):
    """A plain verified copy between two roots: the quickest way to prove a worker's mounts, permissions and speed. Returns the job id."""
    from synchub import jobs
    roots = {r["name"] for r in list_all(conn)}
    for name in (source_root, dest_root):
        if name not in roots:
            raise StorageError(f"There is no share called '{name}'. Add it on the Storage page first.")
    source_rel, dest_rel = clean_rel(source_rel), clean_rel(dest_rel)
    if (source_root, source_rel) == (dest_root, dest_rel):
        raise StorageError("The copy would overwrite its own source. Choose a different destination.")
    if worker_id is not None and not conn.execute("SELECT 1 FROM worker WHERE id = ? AND revoked_at IS NULL", (worker_id,)).fetchone():
        raise StorageError("That worker no longer exists.")
    return jobs.create(conn, "library", title=f"Test copy: {source_rel.rsplit('/', 1)[-1]}", ref=("test", None), source=(source_root, source_rel),
                       dest=(dest_root, dest_rel), plan={"op": "copy"}, pinned_worker_id=worker_id)


SPEEDTEST_SIZES = (256, 1024, 4096, 10240)           # MB a speed test may write


def queue_speedtest(conn, root_id, size_mb=1024, worker_id=None):
    """Asks a worker to write a test file to a share, read it back (cache dropped) and write and read at the same time. Returns the job id."""
    from synchub import jobs
    root = get(conn, root_id)
    if root is None:
        raise StorageError("That share no longer exists.")
    try:
        size_mb = int(size_mb)
    except (TypeError, ValueError):
        raise StorageError("Choose a test size.")
    if size_mb not in SPEEDTEST_SIZES:
        raise StorageError("Choose one of the listed test sizes.")
    if worker_id is not None and not conn.execute("SELECT 1 FROM worker WHERE id = ? AND revoked_at IS NULL", (worker_id,)).fetchone():
        raise StorageError("That worker no longer exists.")
    busy = conn.execute("SELECT 1 FROM job WHERE ref_type = 'speedtest' AND ref_id = ? AND status IN ('queued', 'running')", (root_id,)).fetchone()
    if busy:
        raise StorageError(f"A speed test of {root['name']} is already waiting or running.")
    return jobs.create(conn, "library", title=f"Speed test: {root['name']} ({size_mb} MB)", ref=("speedtest", root_id), dest=(root["name"], ".synchub-speedtest/test"),
                       plan={"op": "speedtest", "size_mb": size_mb, "mixed": True}, pinned_worker_id=worker_id, max_attempts=1)


def speedtest_summary(conn, root_id):
    """The newest speed test of a share, as the Storage page shows it, with what the numbers mean for the biggest file in the Library. None when none was run."""
    row = conn.execute("SELECT j.id, j.status, j.result, j.error, j.finished_at, j.created_at, w.name AS worker FROM job j LEFT JOIN worker w ON w.id = j.worker_id "
                       "WHERE j.ref_type = 'speedtest' AND j.ref_id = ? ORDER BY j.id DESC LIMIT 1", (root_id,)).fetchone()
    if row is None:
        return None
    out = {"job": row["id"], "status": row["status"], "worker": row["worker"], "when": (row["finished_at"] or row["created_at"] or "")[:16], "error": row["error"]}
    try:
        result = json.loads(row["result"]) if row["result"] else None
    except ValueError:
        result = None
    if row["status"] == "done" and isinstance(result, dict):
        out.update({k: result.get(k) for k in ("write_mb_s", "read_mb_s", "mixed_write_mb_s", "mixed_read_mb_s", "bytes")})
        top = conn.execute("SELECT MAX(bitrate_kbps) FROM library_file WHERE bitrate_kbps IS NOT NULL AND missing_since IS NULL").fetchone()[0]
        out["verdict"] = _speed_verdict(result, top)
    return out


def _speed_verdict(result, top_kbps):
    """What the numbers mean: the pass marks are 100 MB/s each way on its own and 80 MB/s each way when writing one file while reading another (the pattern of an offload)."""
    read, write = result.get("read_mb_s") or 0, result.get("write_mb_s") or 0
    mixed_read, mixed_write = result.get("mixed_read_mb_s"), result.get("mixed_write_mb_s")
    notes = []
    if read < 100 or write < 100:
        notes.append(f"Slower than expected for a 1 GbE link (aim for 100 MB/s each way; this was {read:g} reading and {write:g} writing). Check the cable, the switch and the mount options.")
    elif mixed_read is not None and (mixed_read < 80 or mixed_write < 80):
        notes.append(f"Fast on its own, but slower than 80 MB/s when reading and writing at once ({mixed_read:g} and {mixed_write:g}). An offload does both; expect it to take longer.")
    else:
        notes.append("Fast enough for an offload.")
    if top_kbps and read:
        notes.append(f"The highest bitrate in your Library is {top_kbps / 1000:.0f} Mbit/s; this share can feed about {int(read * 8 * 1000 // top_kbps)} such stream(s) at once.")
    return " ".join(notes)


# ---------------------------------------------------------------- setup files for a worker
def _q(text):
    """A string for YAML: a JSON string is a valid double-quoted YAML scalar."""
    return json.dumps(str(text))


def _fstab_escape(text):
    return str(text).replace("\\", "\\134").replace(" ", "\\040")


def _is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _login_suffix(root):
    """'' for the shared login, '_NASMEDIA' for a share with its own: the name of the .env variables a Docker-mounted worker reads."""
    return "_" + root["name"].upper().replace("-", "_") if root.get("own_login") else ""


def _volume_name(root):
    return "root_" + root["name"].replace("-", "_")


def compose_file(worker_name, roots, host_mounts=False, relay=False):
    """The worker's docker-compose.yml. Docker mounts each share itself, so if one cannot be mounted the container does not start
    (instead of writing into an empty local folder).

    With host_mounts the PC mounts the shares (the /etc/fstab lines that setup-worker.sh adds) and the container only sees them, with
    `rslave` propagation so a share that is mounted or remounted after the container started (boot order, a network blip) shows up in it."""
    lines = [f"# docker-compose.yml for the SyncHub worker {worker_name!r}. Generated by SyncHub; generate it again after changing a share.",
             "# Put it next to the .env file and the 'agent' folder from the SyncHub repository, then run:  docker compose up -d --build",
             *(["# The PC mounts the shares itself (/etc/fstab, set up by setup-worker.sh); the container sees them where they are mounted."] if host_mounts else []),
             "services:", "  worker:", "    build: ./agent", "    image: synchub-worker", "    container_name: synchub-worker", "    init: true",
             "    restart: unless-stopped", "    stop_grace_period: 90s", "    environment:",
             "      SYNCHUB_URL: ${SYNCHUB_URL:?set SYNCHUB_URL in .env}", "      SYNCHUB_TOKEN: ${SYNCHUB_TOKEN:?set SYNCHUB_TOKEN in .env}",
             "      SYNCHUB_NAME: ${SYNCHUB_NAME:-}", f"      SYNCHUB_WORK: {WORK_MOUNT}      # the share login in .env is used by Docker to mount the shares and is not passed into the container",
             *(["      GO2RTC_URL: http://go2rtc:1984      # the camera relay below: the worker gives it the cameras SyncHub learns from UniFi Protect"] if relay else []),
             "    volumes:",
             f"      - {_q('${WORK_DIR:-./work}:' + WORK_MOUNT)}      # job folders, kept originals and logs: use a big local disk"]
    declared = []
    for root in roots:
        if root["protocol"] == "local":
            lines.append(f"      - {_q(root['share'] + ':' + root['mount_point'])}      # {root['name']}: already mounted on this PC")
        elif host_mounts:
            lines += [f"      - type: bind      # {root['name']}", f"        source: {_q(root['mount_point'])}", f"        target: {_q(root['mount_point'])}",
                      "        bind:", "          propagation: rslave"]
        else:
            lines.append(f"      - {_q(_volume_name(root) + ':' + root['mount_point'])}      # {root['name']}")
            declared.append(root)
    if relay:
        lines += ["", "  # The camera relay chosen in SyncHub's Protect settings. It starts with no cameras; the worker adds them (nothing to configure here).",
                  "  go2rtc:", "    image: alexxit/go2rtc", "    container_name: synchub-go2rtc", "    restart: unless-stopped",
                  "    ports:", '      - "1984:1984"      # web page and HLS', '      - "8554:8554"      # RTSP, which the TV opens']
    if declared:
        lines += ["", "volumes:"]
    for root in declared:
        if root["protocol"] == "smb" and not _is_ip(root["host"]):
            lines.append(f"  # {root['name']}: Docker hands this address to the kernel as written and only looks up names for NFS. If this mount fails, use the server's IP address.")
        options = [f"addr={root['host']}"]
        if root["protocol"] == "smb":
            suffix = _login_suffix(root)
            options += [f"username=${{SMB_USER{suffix}}}", f"password=${{SMB_PASSWORD{suffix}}}"]
        if root["options"]:
            options.append(root["options"])
        device = f"//{root['host']}/{root['share']}" if root["protocol"] == "smb" else f":{root['share']}"
        lines += [f"  {_volume_name(root)}:", "    driver: local", "    driver_opts:", f"      type: {'cifs' if root['protocol'] == 'smb' else 'nfs'}",
                  f"      o: {_q(','.join(options))}", f"      device: {_q(device)}"]
    return "\n".join(lines) + "\n"


def env_file(worker_name, url, token, roots, host_mounts=False):
    lines = ["# .env for the SyncHub worker: the address, the token" + ("." if host_mounts else " and (for SMB) the login for the Unraid shares."),
             f"SYNCHUB_URL={url}", f"SYNCHUB_TOKEN={token}", f"SYNCHUB_NAME={worker_name}", f"SYNCHUB_WORK={WORK_MOUNT}",
             "# A big local disk for job folders and the original files kept for the retention period:", "WORK_DIR=./work"]
    if not host_mounts and any(r["protocol"] == "smb" for r in roots):
        lines += ["", "# The Unraid user that may read and write the shares (only for this Docker-mounted setup; setup-worker.sh gets the login stored on SyncHub's Storage page instead).",
                  "# In the password write $ as $$ and a comma as two commas. Keep this file private:  chmod 600 .env", "SMB_USER=", "SMB_PASSWORD="]
        for root in roots:
            if root["protocol"] == "smb" and root.get("own_login"):
                lines += [f"# {root['name']} has a login of its own:", f"SMB_USER{_login_suffix(root)}=", f"SMB_PASSWORD{_login_suffix(root)}="]
    return "\n".join(lines) + "\n"


def agent_ini(worker_name, url, token):
    return "\n".join(["# synchub-agent.ini: for a worker that runs without Docker (python3 synchub_agent.py --config synchub-agent.ini)",
                      "[synchub]", f"url = {url}", f"token = {token}", f"name = {worker_name}", "",
                      "[worker]", "work_dir = /var/lib/synchub-agent", "",
                      "# Only needed when a share is mounted somewhere other than the Storage page says:", "# [roots]", "# media = /mnt/other/Media", ""])


def fstab_lines(roots):
    """For a worker without Docker: the /etc/fstab lines that mount the shares. 'nofail' lets the PC boot without the server; the agent
    refuses to use a root that lacks its marker file, so an unmounted folder is never written to."""
    out = ["# Add to /etc/fstab, then:  sudo mkdir -p <each mount point>  &&  sudo mount -a",
           "# SMB needs a credentials file (sudo nano /etc/synchub-smb.cred; sudo chmod 600 /etc/synchub-smb.cred) containing two lines:  username=...  and  password=...",
           *[f"# {r['name']} has its own login: the same two lines go in {cred_path(r)} (mode 600)." for r in roots if r["protocol"] == "smb" and r.get("own_login")]]
    for root in roots:
        opts = [o for o in root["options"].split(",") if o]
        if root["protocol"] == "smb":
            if not any(o in ("serverino", "noserverino") for o in opts):
                opts.append("noserverino")    # Unraid user shares hand out file ids that change; with serverino the folder then fails with "Stale file handle"
            out.append(f"//{root['host']}/{_fstab_escape(root['share'])}  {root['mount_point']}  cifs  {','.join([f'credentials={cred_path(root)}', *opts, '_netdev', 'nofail'])}  0  0")
        elif root["protocol"] == "nfs":
            out.append(f"{root['host']}:{_fstab_escape(root['share'])}  {root['mount_point']}  nfs  {','.join([*opts, '_netdev', 'nofail'])}  0  0")
        else:
            out.append(f"# {root['name']}: {root['mount_point']} is already mounted on the PC, nothing to add")
    return "\n".join(out) + "\n"


def quick_setup(url, token):
    """The command that does everything else on this page, for a fresh Ubuntu or Debian PC."""
    return "\n".join(["# On the worker PC (Ubuntu or Debian). This one script installs Docker and the mount tools, pulls the latest SyncHub code from GitHub,",
                      "# adds the shares to /etc/fstab (with a backup), writes the .env file, starts the worker and checks it. Run it again later to update.",
                      "# Keep this folder: the worker is built from it and its updates are pulled into it. ~/letterboxd_scraper is a good place.",
                      f"git clone {REPO_URL} ~/letterboxd_scraper",
                      "cd ~/letterboxd_scraper",
                      f"sudo ./agent/setup-worker.sh --url {url} --token {token}",
                      "",
                      "# If the repository is private, use a GitHub token with read access to Contents:  export GITHUB_TOKEN=...  then  sudo -E ./agent/setup-worker.sh ...",
                      "# --help lists the options (install folder, work folder, branch, running without Docker, --dry-run to see what it would do)."]) + "\n"


def setup_files(worker_name, url, token, roots, host_mounts=False, relay=False):
    """Everything to set up one worker, as {file name: text}. `token` is the real token only right after it was made."""
    return {".env": env_file(worker_name, url, token, roots, host_mounts), "docker-compose.yml": compose_file(worker_name, roots, host_mounts, relay),
            "synchub-agent.ini": agent_ini(worker_name, url, token), "fstab": fstab_lines(roots)}


# ---------------------------------------------------------------- the file-server login (SMB), kept encrypted so a new worker needs no typing
LOGIN_KEY = "storage_smb_login"


def _login_key(root=None):
    """The setting that holds a login: the shared one, or the one of a share that has its own."""
    return f"{LOGIN_KEY}:{root}" if root else LOGIN_KEY


def set_smb_login(conn, user, password, root=None):
    """Stores the user and password the workers mount SMB shares with (the shared login, or `root`'s own). Encrypted; the password is never shown again."""
    from synchub import secrets_store, settings
    user, password = str(user or "").strip(), str(password or "")
    if not user or not password:
        raise StorageError("Enter both the user name and the password.")
    if "\n" in user + password or "\r" in user + password or len(user) > 100 or len(password) > 200:
        raise StorageError("The user name and password cannot contain a line break or be that long.")
    if root and by_name(conn, root) is None:
        raise StorageError("That share no longer exists.")
    settings.set_value(_login_key(root), secrets_store.encrypt(json.dumps({"user": user, "password": password})), conn=conn)


def clear_smb_login(conn, root=None):
    conn.execute("DELETE FROM app_setting WHERE key = ?", (_login_key(root),))


def smb_login(conn, root=None):
    """(user, password) or None when none is stored, or the key that encrypted it is gone."""
    from synchub import secrets_store, settings
    token = settings.get(_login_key(root), "", conn=conn)
    plain = secrets_store.decrypt(token) if token else None
    try:
        data = json.loads(plain) if plain else None
    except ValueError:
        data = None
    return (data["user"], data["password"]) if isinstance(data, dict) and data.get("user") and data.get("password") else None


def smb_login_status(conn, root=None):
    """What the Storage page may show: whether a login is stored and for which user. Never the password."""
    from synchub import settings
    login = smb_login(conn, root)
    return {"set": bool(login), "user": login[0] if login else None, "lost": bool(settings.get(_login_key(root), "", conn=conn)) and not login}


def smb_cred_file(conn, root=None):
    """The credentials file text for /etc/synchub-smb.cred (or /etc/synchub-<root>.cred), or None."""
    login = smb_login(conn, root)
    return f"username={login[0]}\npassword={login[1]}\n" if login else None
