# Changelog

## 1.9.19

Update SyncHub first, then the workers (the copy result gained a field). Migration 060. Nothing moves until you make a batch.

- **Offload page (Media > Offload).** Moves a folder of one share to another (the NAS) *exactly as the files are*: the built-in Move only profile, so no compression, no Dolby Vision change, no audio change and no extra versions. A batch can start as a **pilot** (5 to 10 titles spread over the sizes), stops for your review, and the rest of the folder is released with one button.
- **Night rules.** Files are released only inside a window (default 22:00 to 01:30), one or two at a time, within an optional GB per night, only while the destination keeps a reserve free, never while Jellyfin is playing, and never while the pause switch is on. Files with an exact duplicate, needing a manual review or already decided on the Library page are left out and counted.
- **Per batch:** progress, pause, resume, stop (unstarted files go back to undecided), retry failed, a per-title CSV log, and the TFiles inventory (files, size, duplicates and more by top folder).
- **Snapshot tick box.** The verify gate holds an offloaded original until you confirm a snapshot of the NAS taken after the copies were verified. The gate also reports an original that has other hard links.
- **Wait after a copy** (`hold_days_copy`): a plain copy's original can wait longer than the "delete originals after" days. Deleting is still Off until you choose days, and each original still needs your approval.
- Not included: new downloads are still replaced in place by the download pipeline; sending them to the NAS needs its own change.

## 1.9.18

Update SyncHub first, then the workers (the setup script and the agent changed). Migration 059. Nothing changes for the shares you have.

- **A share can have its own login.** For a NAS that is not the Unraid server: tick "This share has its own login" (or use **Add NAS share**), then enter the user and password with the **Login** button. Workers get a separate credentials file, `/etc/synchub-<name>.cred`; `setup-worker.sh` fetches it from SyncHub and writes it root-only. The Unraid login is never used for that share, and when every SMB share has its own login the script no longer asks for the Unraid user.
- **Speed test.** A share's row has a Speed test button (256 MB to 10 GB). A worker writes a test file, reads it back with its cache dropped and then writes one file while reading the other; the result shows MB/s, pass marks (100 MB/s each way, 80 MB/s together) and how many streams of your highest-bitrate file the share can feed.
- **Free space warning per share.** "Less than N GB" and/or "less than N percent" (Edit share). Workers now report each share's size as well as its free space.
- **Add NAS share** fills in the form for a Synology share (name, SMB, mount point, Jellyfin path `/nas`, own login, space warnings). Docs: WORKERS.md section 3a.
- Share problems (not mounted, no marker, read-only) were already reported to the administrators for every share; that covers the NAS too.

## 1.9.17

Update SyncHub first, then the workers (the worker now decodes a converted file all the way through). Migration 058. Nothing is deleted any sooner than before: deleting originals is still Off until you choose 7, 14 or 30 days in Library > Options.

- **The verify gate.** Before an original is deleted, every check is run again and written down (`library_verification`, one line each time the answer changes): the copy was read back and its sha256 matches (a copy checked by size only does not count), the original is still the file that was copied, and for a conversion the new file is the right length, has its video and audio, is not tiny or bigger than the original, scored at or above the quality floor with no "Borderline" part, was decoded **all the way through** without an error, and Jellyfin lists it. A file that fails is kept and shows the reasons. A file only waiting for Jellyfin to list it keeps waiting.
- **Nothing is deleted without your yes.** New option "Ask me before any original is deleted" (on). When the waiting time is over, originals that passed are listed under Library > Options > "Ready to delete" with the size and every check, and one button approves them together. A worker still checks the size and hash of the new copy and that the original is unchanged just before it deletes. "Delete now" on one file counts as the approval, and still refuses a file that fails a check.
- **Longer wait after a conversion.** An original of a converted file waits at least 14 days (option "Wait after a conversion"); copies keep the number of days you chose. Off stays Off.
- **Full decode of converted files.** The worker decodes the whole new file (not only its end) before the conversion counts, and keeps the answer in the job result. It takes extra time on a long 4K film; the option "Decode the whole converted file" switches it off (then the gate refuses to delete that original).
- Options: "Jellyfin must list the new file first" (on) and "A conversion must have a quality score" (off; scores cannot be measured for HDR pictures or on a worker without VMAF, so by default that check is shown as not measured and does not block).

## 1.9.16

Update SyncHub only (the workers are unchanged). No migration. Nothing changes unless the elf is switched on (Settings > TV dashboard > Elf on the Shelf).

- **Parents' page for the elf.** A private page made for a phone (`/dash/elf/<secret>`, linked from the Elf section; no login, its own secret, not the TV page's). It has: tonight's hiding idea (about 30 built in, with how much effort each is, and an "Another idea" button), the scene for the next morning (hiding, the reindeer were here, Santa is coming with the days to go, at the North Pole, or resting today for the morning you forgot to move him), a clue and an extra line for the kids, a "has moved" button, the weekend hours and a preview link. What you set is for one morning only: one made before noon is for that day, one made later for the next, and the day after the screen goes back to the normal elf.
- **A sleepy elf and scene titles on the TV.** Each scene has its own title and note (and a line for the big kids); "resting" shows a sleeping elf with floating Zs.
- **Weekend hours.** In the season Saturday and Sunday use their own hours (default 7:30 to 9:30), set on the parents' page or in Settings.
- **Two notices, only for people who switch them on** (their own Notifications page, "Elf on the Shelf", off until chosen): the evening hiding idea (9 pm by default, with a link to the parents' page when a public or SyncHub address is set) and a 6 am nudge when he has not been moved or given a clue for today. Both go out once a day, only inside the season.
- The two old clue and extra-line boxes in Settings are gone; the parents' page sets them.

## 1.9.15

Update SyncHub; the workers only need it if you want them to show the same number. No migration.

- **Tests run in parallel.** The full suite (about 2,500 tests) now runs on all of the CI machine's cores (`pytest-xdist`, one test file stays together on one worker), about 4 minutes instead of 12. Same tests, same checks. Locally `python -m pytest -n auto --dist loadfile` does the same; plain `python -m pytest` still works.
- **Worker share message.** When a share has no marker file the worker now says what to do first ("Mount the share, then run --init-roots...") and the path after it. The report keeps 200 characters, so a very long path used to cut the advice off; parallel test runs have longer temporary paths and showed it.

## 1.9.14

Update SyncHub only (the workers are unchanged). No migration. Nothing changes until you switch the elf on in Settings > TV dashboard > Elf on the Shelf.

- **Elf on the Shelf morning screen.** During the season (first morning to Christmas Eve, then one Christmas morning message) the TV page can show a full-screen elf scene: the elf's name (Billy Bob by default), "N sleeps until Christmas", a note for the little ones with a second line for the big kids, an optional clue ("where is the elf?") and an extra line, with snow, twinkling lights and a waving elf. Weekdays alternate the dashboard (180 s) and the elf (120 s); weekends keep the elf up. In the season the morning screen opens every day, weekends too. Calm mode turns the animation off. Drawn by SyncHub, nothing loaded from the internet. `?elf=1` on the TV page previews it any day.

## 1.9.13

Tidy-up only: nothing you can see or use changes. Update SyncHub; the workers only need it if you want them to show the same number. No migration.

- **Docs.** The README no longer carries an old version number (the version is at the bottom of every page) and its "Where to look" table now lists the HTTPS and phone push steps, the status report for Homepage and Uptime Kuma, and the quality checks. FEATURES.md describes phone and browser push. QUALITY.md had the share-path paragraphs above its own title; they are now a section of the page.
- **Two flaky tests fixed at the cause.** The Library cache tests no longer depend on a 0.2 second sleep and a 0.3 second stopwatch: they count the waiting requests at the lock itself and hold the slow compute open with an event, so a busy machine cannot fail them.
- **Dead code removed.** Four functions nothing called (`ratings.limit_for`, `runs.has_several`, `size_policy._float`, the Library page's `queue_rows`), `recommend.next_record_id` with its one test, an unused variable in the job claim code and six unused imports.

## 1.9.12

Update SyncHub only (the workers are unchanged). No migration. Nothing changes unless you set `STATUS_TOKEN`.

- **Status report for dashboards and uptime monitors.** `GET /api/status` (off until `STATUS_TOKEN` is set, then `Authorization: Bearer <token>`) gives the version, uptime, database, workers and Jellyfin checks, and six counts: queued and running jobs, jobs failed in 24 hours, workers online and total, and when a job last finished. Read-only, kept for 15 seconds, no names, titles or paths. docs/STATUS.md has the Homepage block and the Uptime Kuma monitors.
- `/healthz` now answers exactly `{"status":"ok"}` (or 503 `{"status":"down"}`); it used to say `{"ok":true,"schema":N}`. The Docker health check only reads the status code, so nothing else changes.

## 1.9.11

Update SyncHub only (the workers are unchanged). No migration. Nothing changes unless you set the new options below. New requirement: `pywebpush` (in the image).

- **HTTPS behind a reverse proxy.** New `SYNCHUB_TRUST_PROXY` (an address or network, such as Nginx Proxy Manager's): SyncHub believes `X-Forwarded-Proto/Host/For` only from those addresses. The profile, PIN and token cookies get the `Secure` flag when the page came over https. New Settings > Automation > "Public HTTPS address". DEPLOY.md has the Nginx Proxy Manager, DNS and firewall steps.
- **Push notifications to a phone or browser** (the Home Screen app on an iPhone with iOS 16.4 or newer, Android, desktop). A new delivery method beside Pushover, using the same events, rules, quiet hours, grouping and history. On a person's own page, "This phone or browser" turns it on for the device in hand; it needs the Public HTTPS address and a page opened over https. SyncHub makes its own signing key the first time (the private half is a secret, kept with the backups). Only Apple, Google, Mozilla and Microsoft push addresses are accepted. A device that was removed is switched off after three refusals.
- **Home Screen app files.** Real dark icons (192, 512, maskable, a 180 Apple touch icon, a badge), the iPhone Home Screen tags, and a service worker at `/sw.js` that only shows notifications and caches nothing, so it cannot serve stale pages.

## 1.9.10

Update SyncHub only (the workers are unchanged). No migration, no settings change. The System menu goes from 19 entries to 8; nothing was removed from the pages, they moved.

- **Status** (System > Monitor) is System status and Library status in one page: the health list, then the library counts, how Jellyfin's films add up and the multi-file breakdown. Its second tab is **Requested titles**.
- **Logs** is one entry with four tabs: Log, Diagnostics (was What it's doing now), API traffic (was Payloads) and Jellyfin webhooks (was Jellyfin events). A person only sees the tabs they may open.
- **SyncHub data** (was SyncHub storage) has two tabs, Data folder and Preview clips. The duplicate Database size panel is gone from Tools & Operations (Data folder has the sizes and Compact), and Live TV session details moved to the Sessions page.
- **Remote setup** is one entry with the tabs Apps, TVs, Players and Tools (was Remote Apps, TVs, Remote Tools, and Players under Admin). The pages keep their addresses.
- Admin now holds People and Dynamic DNS. The old Library status page (`/system/library`) is gone; `/system/status` has it.

## 1.9.9

Update SyncHub first, then the workers (the alignment check runs on the worker). No migration.

**Compression test: alignment check.** When a clip scores under the floor, the worker now re-scores a short stretch of it five more ways (as is, on a constant frame rate, and the encoded clip shifted by one or two frames either way). If one of those scores at least 4 points higher, the clip is marked "misaligned" on the Record page with the better score: the low number came from the two pictures being paired wrongly, not from the encode. New setting Settings > Quality > "Keep the test clips" (off by default) leaves the clips and their work folder on the worker so they can be looked at.

**Lists.** System > Requested titles shows every title SyncHub asked Radarr or Sonarr for by itself, when, and whether it is in Jellyfin yet (dry runs are not stored, so they do not show). System > Preview clips lists every preview with its film, date, status, decision and size on disk, with a link to open it.

**Small.** The Record page says "HDR is always encoded on the CPU" next to the CPU choice for HDR tests, so the "CPU (HDR)" label no longer looks like a bug.

## 1.9.8

Update SyncHub first. One small migration (057). Nothing changes on screen yet.

**Library check, step 1: Radarr and Sonarr paths are saved.** Each Radarr and Sonarr sync now also keeps the movie folder, the movie file path and size, the series folder and the episode file paths and sizes, exactly as the service reports them. The Library check page that compares them with Jellyfin and the files on disk comes next. After updating, run a Radarr/Sonarr sync to fill them.

## 1.9.7

Update SyncHub first, then the workers. One small migration (056). The workers' GPU chart, the "waits for SyncHub" rule and the capabilities list need the worker update.

**TV dashboard.**
- **The screensaver no longer interrupts the dashboard.** While the dashboard is on the TV, SyncHub turns the TV's screensaver off over ADB (`screensaver_enabled`, `screensaver_activate_on_sleep`, `screensaver_activate_on_dock` in the secure settings), remembers the old values and puts them back when the dashboard closes (or at the next minute if nothing is on screen, so it is never left off). Switch: Settings > TV dashboard. The failing `-t video/*` first try is skipped for the dashboard and the welcome page.
- **Layout:** calendar events show the time on its own line and the title wraps (nothing is cut off); the Weather card is smaller; the people cards get the room (six fit at 4K); **What's new** is now one or two posters between the Time and the Weather instead of a strip.

**Workers.**
- A **GPU in use** chart on the Stats page (when the worker reports GPU load; Intel iGPUs do through their sleep counter).
- The Workers page now lists what a worker can do (**Features**) and shows **VMAF for HDR**.
- **A worker only updates to a version SyncHub already runs.** The PC's updater is told SyncHub's version; new code that is a newer version than SyncHub waits ("New code 1.9.8 is waiting: SyncHub runs 1.9.7. Update SyncHub first") and the Workers page says so. The same version with a newer commit is fine. If SyncHub does not answer, the updater waits. Edit worker has "Update even before SyncHub is updated"; `--now` on the PC also skips the wait.

**Library.**
- **A compression test whose encode comes out as big as, or bigger than, the original is a Fail ("No saving")**, whatever it scores: the file is already small.
- **File names in another alphabet** (such as `500 дней лета.2009.WEB-DL.2160p.mkv`) get the English title and year of the film they are linked to as their recommended name (`(500) Days of Summer (2009).mkv`), after every scan. A name a person approved is never changed. The record's History says what changed.
- **Resolution center:** "This is a TV show" on an unmatched film looks it up among TMDB's TV series and adds suggestions to approve; a new **In Jellyfin, not linked** list shows the movies behind "N not matched yet" on Library status (with why) and links each by TMDB ID. The Library status number now links there.

**Backups.** Copies made before an upgrade are now pruned: **Copies to keep from before upgrades** (Settings > Database backups, default 3, pruned at every start and after each nightly copy), the folder total ("7 nightly, 3 before upgrades, 4.2 GB in all") and a **Delete old pre-upgrade copies** button.

## 1.9.6

Update SyncHub. No migration, no worker change.

**Lighter checks on GitHub.** A new push to a pull request cancels the run still going for it. A draft pull request gets only a quick check (syntax and the release tests); the full suite and the image build run when the pull request is marked ready. A pull request no longer runs twice (once for the branch, once for the pull request). Parallel pull requests in a batch no longer bump the version: only the last one to merge bumps it, once (docs/RELEASING.md).

## 1.9.5

One small migration (055). No worker change. Update SyncHub.

**Dashboard and System.**
- **Library status** (System > Library status): the health line, the Jellyfin counts ("Jellyfin movies: 12 items = 12 titles here"), the file breakdown (labels, different shares, unlinked files, space saved) and the counts moved here from the top of the dashboard. The dashboard keeps only the counts (In Library, In Progress, Queued, Missing, Partial). The health dot now sits in the top bar of every page.
- **My watchlist on the dashboard**, as a row like Continue Watching: "Now in the library" (with Watch now) and "Still missing". It shows only for a signed-in person with something on their watchlist. It never requests anything.
- **Sort** on the title list: Most wanted, Title, Year, Status, Recently added, Recently watched (yours when you are signed in, everyone's otherwise). It is remembered in the browser.

**SyncHub storage** (System > SyncHub storage): the data folder as a whole and what takes the room: database (file, journal, empty space and the biggest tables, with the Compact button), preview clips (with Delete old), backups, logs, posters, TV settings, and each worker's work folder as it reports it. One reading a day is kept for 90 days and drawn as small charts, so growth shows. The free space on the drive is shown with a bar. Image and container sizes appear when the Docker socket is mounted read-only: the Unraid template has an optional, empty "Docker socket" path (set it to `/var/run/docker.sock`); SyncHub only reads sizes.

**TV morning screen: What's new.** A strip of up to six posters of what was added to Jellyfin in the last 30 days, above the quote, on the morning and evening screens. Settings > TV dashboard has a switch (on by default); nothing shows when nothing is new.
## 1.9.4

Update SyncHub. One small migration (no worker change). **Requests start in dry run** after this update: the migration switches both "Dry run" boxes on, so nothing is asked of Radarr or Sonarr until you switch them off.

**Requesting missing titles, with limits** (Settings > Automation). Automatic adding no longer asks for every wanted title at the Radarr/Sonarr sync. A new job, every few minutes, asks for wanted titles a few at a time:
- **At most 5 movies and 10 shows downloading at once** (both can be changed). It counts only titles SyncHub itself asked for that are still downloading or waiting in Radarr/Sonarr; a new request goes out only when the count is under the limit.
- **One request every 10 minutes** (setting), and an optional **daily ceiling** (off by default).
- Most wanted first, then oldest. A title is asked for once, so one you remove from Radarr or Sonarr on purpose is not asked for again. A title the service cannot find is left alone for a day so it does not hold up the rest.
- **Dry run first:** the task "Requesting missing titles" (Tools) lists what it would request. The settings page shows "Requested: 2 of 5 movies, 0 of 10 shows downloading".

**Smaller backups and log purge.**
- The nightly copy now leaves out logs and history that SyncHub fills in again by itself (API payload log, Jellyfin events, worker charts, job logs, sent notifications). Everything else is kept and a restore works the same. Switch off **Smaller copies** (Settings > Automation) for complete copies. Copies made by hand and the copy before an upgrade stay complete. The settings page shows the newest copy's size.
- A daily purge removes API payloads and finished job logs older than **30 days** (Settings > Logging, 0 keeps everything).

## 1.9.3

No migration. Update SyncHub, then update the workers (the version must match).

**Worker roles.** Each worker now has a role, set on **Workers > More > Edit** under "What this worker takes": **Automatic** (encodes when a GPU or iGPU encoder works, otherwise checks only), **Encodes allowed**, or **Checks and light jobs only**. A checks-only worker never takes a video encode, a compression test or a preview; those wait for a worker that is allowed to encode, however long that takes, and a third PC with a graphics card simply joins that pool. Quality and damage checks, scans, hashes, remuxes (such as Dolby Vision 7 to 8.1), renames, copies, hides and deletes can run on any worker, but while a checks-only worker is online with a free slot, encoding workers leave those to it for the first minute, so the GPU stays free for encodes (after a minute they take them, so nothing sticks). A waiting encode shows "waiting for a worker that takes encodes" on Jobs, and counts as stuck after an hour. The Workers page shows each role as a badge, how many jobs of each kind run now, and a warning when encodes are waiting and no encoding worker is online. Set WOne to **Checks and light jobs only** when it comes back.

## 1.9.2

No migration, no worker change. Update SyncHub.

**Sort the Files page.** A new Sort box beside the filters: Name, Size (largest or smallest first), Resolution, Newest file, Confidence (lowest first, to find the ones needing care), Quality score (worst first) and Estimated saving (largest first). It sorts the whole filtered list before paging, and the choice stays in the address, so paging, **Open**, Previous and Next keep it. On Below minimum quality the list stays worst first until you choose a sort.

**Review one by one follows the list.** It used to look only at the search, share and confidence filters. It now walks the same list you are looking at: every filter (type, folder, quality check, kind of file, size, resolution) and the sort. Skip keeps them too.

**Old addresses removed** (no bookmarks): `/library/queue/<status>`, `/library/quality`, `/access` and `/diagnostics`. Use Files, People and What it's doing now.

## 1.9.1

No migration, no worker change. Update SyncHub.

**Compare runs.** Every picture quality check, damage check and compression test was always saved, but the Record page showed only the newest. **Why and history > Past runs** now lists all of them (date, result, encoder and profile for tests, a badge when the file or settings changed since). Tick two of the same kind and press **Compare the two ticked** to see them side by side: the score, verdict, VMAF, estimated size, time taken and each clip, so CPU against GPU, or one profile against another. History lines for a test now carry the profile and the estimated size. Clip times differ between tests, so compare the averages first.

**Conversions at once** (Options > Quality, 0 = no limit, the default). A bulk approval used to make every job at once. With a limit of, say, 6, only that many conversions are queued, waiting for their checks or running; the other files stay approved ("Approved, waiting for a free place" on the record and in History) and are queued oldest first as places free up. Renames and plain copies are not counted, and **Queue again** ignores the limit.

## 1.9.0

No migration. Update SyncHub first, then the workers: tone-mapped HDR scoring and the credits fix are in the worker.

**Compression test.**
- **Clips stay out of the end credits.** The size estimate of a film had a clip from its credits (0.4 Mbps encoded) that pulled it down by about a quarter. The worker now leaves the last 8 minutes of a long film out, and SyncHub leaves any clip that is much quieter than the others out of the estimate (shown as *not counted* in Each clip). The 1.8.1 frame check stays; it was not the cause.
- **4K and HDR films are scored.** Both sides are tone-mapped to SDR, then compared with VMAF. The result says it is a rough guide (it shows compression damage, not HDR colour or highlights), and an HDR film is still never held by it. Needs a worker whose ffmpeg has `zscale` and `tonemap` (Workers shows the `vmaf_hdr` capability).
- **Keep films above this VMAF** (Options > Quality). A number from 50 to 100 replaces the automatic floor (93, 95 for 4K); blank keeps it automatic. Finished tests are judged again when it changes.
- The test says which profile it used.

**Library.**
- **Size and Resolution filters** on the Files list, and the resolution under each size.
- **Queues make sense again.** Since the profile rules arrived almost every file sat in Format conversion. Now a file whose only extra is a compatible audio track waits in Suggested changes, and a compression the rules could not decide alone waits in Worth a look. Format conversion keeps the files that need video work.
- **History** on the Record page lists compression tests and quality checks, and **Why** says what it is.
- New **docs/LIBRARY_FLOW.md**: the whole flow from scan to finished file, and where each Record page field comes from.

## 1.8.1

No migration. Update SyncHub first, then the workers: the fix is in the worker.

**Compression test: a GPU clip that stops early.**
- A GPU test once showed a clip at 0.4 Mbps with a VMAF of 97 beside clips at 11.6 Mbps. An encode that stops early exits cleanly, so nothing noticed: VMAF scored only the few frames that existed and the tiny size pulled the size estimate down. The worker now counts the frames of every clip against the film's same window. A clip with fewer than 90 % of them is encoded again on the CPU, and the test says so ("only N of M frames came out").

## 1.8.0

Migrations 052 and 053 are new. Update SyncHub first, then the workers: the CPU/GPU choice needs the new worker.

**Compression test, phase 2.**
- **Test before converting.** A conversion that would compress waits for a compression test. Pass goes ahead, Borderline asks you, Fail holds the film; **Convert anyway** overrides it for the current profile. Switch it off with Options > Quality > Test before converting. HDR is not gated.
- **CPU or GPU.** Choose the encoder for a test, and **Convert this film on the CPU** per film. A GPU Fail hints that a CPU test may do better.
- **Test anyway** for files the size rules leave alone.
- **Downloads.** *Replace it* is now *Approve*; imports that needed nothing get an *Approve (tidy)* button that renames and moves them.
- **Mobile copy label** by hand (film Details and Sort out unexplained files); nothing is renamed on the share.

## 1.7.0

Migration 051 is new. Update SyncHub first, then the workers: **Test compression** needs the new worker (it reports the `compress_test` feature). Until a worker is updated the test waits.

**Test compression before you convert.**
- **A new button, Test compression,** next to *Check again* and *Damage check* (Library record page, and each file's Details on the movie page). A worker encodes **4 clips of 15 seconds**, spread over the film, with exactly the profile the real conversion would use (the GPU when the plan allows it and one is free, otherwise the CPU), scores each against the same window of the film with **VMAF** (CPU), and keeps only the numbers. Nothing is uploaded or left on the worker.
- **What it says.** VMAF on average, the worst clip and where it is, the floor (93, or 95 for 4K), a verdict, and an estimated size ("about 13 GB from 30 GB, give or take 15 %"). **Pass**: the average meets the floor and no clip is more than 8 under it. **Borderline**: the average passes but one clip is further under. **Fail**: the average is under the floor. One easy scene can no longer hide a bad one. A fold lists every clip.
- **HDR and Dolby Vision are not scored** (VMAF is not meaningful on them as they are). The clips are still encoded, so the size estimate is real. Tone-mapped scoring is a later step.
- **Settings** under Options > Quality: clips (2 to 8, default 4), seconds in each (10 to 30, default 15) and how far under the floor the worst clip may be (default 8).
- **A result belongs to the file and the profile it was tested with.** If either changes it says "test again".
- **The Picture quality card says why there is no VMAF.** The old row is now "After conversion (VMAF of the finished file)", so it can no longer be mistaken for the test. A file that was never converted says so, and a conversion that was not scored says it was not (VMAF off in the profile, no re-encode, or HDR).
- Not in this version: testing automatically before a conversion, retrying at a better setting, and watching the worst clip. See `plans/compression-test-plan.md` in the project files.

## 1.6.3

Migration 050 is new. Update SyncHub first, then the workers (no new worker feature). After updating, press **Library, Refresh links** once: it now links episode files too. A show's episode list must exist (show page, **Refresh details**) for its files to be linked.

**TV shows get the same Files idea as films.**
- **Episode files are linked to their episode** (Jellyfin's episode path first, then the season and episode numbers in the file name, such as `S01E02`; a name with two episodes links to the first). A scan, Match & update and Refresh links keep the links; **Not this episode** is never overwritten.
- **Labels per episode.** Two files of the same episode are labelled like a film's files (converted copy and original, duplicate, different edition, old version, unexplained); an episode with one file has no label. Home says "N films and M episodes with more than one file", and the Files tab, its pills and filters count episodes too. "Not linked to a film" is now "Not linked to a film or episode".
- **Show page: a Files section** lists only the episodes that have more than one file, with the same choices as a film: Set as main file, New main hide the old one, This is an old version, Hide it, Keep both, A different edition, Not this episode. Hidden episode files wait on the Cleanup page like film files.
- **The main file is never "unexplained".** For a film or an episode the main file (the one you chose, else the sharpest picture) now has no label; only the files next to it need an answer. Sort out unexplained films therefore asks about the right file, and the unexplained count is smaller.

## 1.6.2

Migration 049 is new. Update SyncHub first, then the workers: **Delete now** and automatic deletion of hidden files need the new worker (it can do `delete_hidden`); hiding and putting back work with the 1.6.1 worker.

**Explain a second file, hide it, and clean up later.**
- **Old version.** A new label for a file the main file replaced. On each file's *Details*: **This is an old version (hide it)**, **Hide it** (any other reason) and, on a file that is not the main one, **New main, hide the old one**. Any file except the main file and the last visible file of a film can be hidden; it is renamed on the share (`.synchub-old`, `.synchub-hidden`, or `.synchub-duplicate` for an exact duplicate), so Jellyfin, Radarr and Sonarr ignore it. Nothing is deleted. The film page lists the hidden files with the reason.
- **Hidden files on the Cleanup page.** What was hidden, why, where, how big and when. **Put it back**, **Delete now** (a worker first checks the film's other file is still there at the size SyncHub knew), tick several for **Put back selected** / **Delete selected** with the GB total, and the total that could be freed. Every delete asks first.
- **Delete hidden files after N days** (Never by default; 7, 14, 30, 60 or 90). A notification goes out the day before ("Hidden files will be deleted tomorrow"), and files are deleted only after that notice. A new notification type, *Hidden files will be deleted tomorrow*, is on by default for administrators.

**A Files tab (no migration).** The Library's list page is now the **Files** tab, right after Library. Open list buttons, Home's breakdown, and the show page's Open records all land on it with the filters set (the old `/library/queue` addresses still work). Label pills with counts across the top, a **By film / By file** switch, and **Sort out unexplained files**, a walkthrough that shows one unexplained file next to the film's other files and asks: an old version, a different edition, not this film, hide it, or skip.

## 1.6.1

Migrations 046, 047 and 048 are new. Update SyncHub first, then the workers: the power buttons, the GPU numbers and "Set this duplicate aside" below need the new worker code. After updating, open **Library, Refresh links** once (or run Match & update) so every film's files are linked and labelled.

**One clear answer to "why does this film have two files?" (migration 048).**
- **Five labels, one definition.** Every file of a film with more than one file is now a *Mobile copy* (the 1080p extra copy), a *Converted copy*, an *Original* (what a conversion came from), a *Duplicate file* (same content as another; the one to keep says *keep this one*), a *Different edition* (you mark it) or *Unexplained*. Home, the Library, the film page and the record page use the same words and the same numbers.
- **Home** shows "N films with more than one file: ..." with each number linking to the Library list for that label, plus films on different shares, movie files not linked to a film, and the space conversions saved. The Home status filter has one entry per label; the old "Has extra versions" is now "More than one version in Jellyfin" (Jellyfin's own count).
- **Library** lists have a new filter, *Any kind of file* (the five labels, films with more than one file, not linked to a film, 4K with no mobile copy, copies on different shares, duplicates to review later) and a badge on each row.
- **The film-to-file link is saved.** SyncHub still finds a film's files by the Jellyfin path, the folder and the name, but now remembers the result, so the counts no longer guess. It is refreshed by Match & update, by every Library scan and by *Refresh links*. A file you mark **Not this film** stays out of it.
- **Film page: one Files section** instead of a badge row plus a long card. One row per file: label, MAIN badge, a one-line summary (picture, codec, size, share, space saved) and the buttons; the facts, quality check and edition tools sit under *Details*, which stays open or closed as you left it. It starts with *Why more than one file?* and warns when the files are on different shares. The film's top block now has a Back that returns to where you came from, the files count, one line for Wanted by and Watched by, and a link on the IMDb id. Open record moved to each file's row.
- **Play this version** on each row opens the film in Jellyfin and names the version to choose in its Version menu. SyncHub cannot make a phone or TV choose a version.
- **Set as main file, Edition name, Not this film, Keep both, Review later** on the file rows. The main file only changes SyncHub's own screens (quality check, better copy); nothing changes in Jellyfin or Radarr.
- **Set this duplicate aside / Put it back.** For an exact duplicate that is not the copy to keep, a worker renames the file to `name.synchub-duplicate` (Jellyfin, Radarr and Sonarr ignore it). Nothing is deleted; the last copy of a film is never touched. Needs the new worker (it lists the feature "aside").
- **Record page:** the label badge and a line with the film and its other files.

**Record, Workers and Library follow-ups.**
- **Converted files are checked.** After a conversion has replaced a file (or written a new one), the quality check runs on the result (Options, Quality tools: *After converting*, on by default; it waits while someone is watching). The Record page shows *Before and after the conversion* (size and score) and *Related files* (original, converted copy, extra versions).
- **Workers page:** the More menu opens on top of everything, Registered workers and Machines fold away (remembered in the browser), and each machine card folds. **Shut down PC (when idle)**, **Restart PC (when idle)** and **Force shutdown now** are in the More menu; they go through the PC's update helper (workers must be updated). The graphics card shows busy share, and for NVIDIA and AMD also encoder, memory, power and temperature.
- **Library:** Below minimum quality uses the same table as the other lists (Quality opens the check, Accept and better-copy buttons). The Loose films card counts films below the minimum quality and has one Open list button (All files, Loose in a shared folder). Library status on the Dashboard has *Has extra versions*, with a badge on those titles.

**A cleaner record page (no migration).** Everything it showed is still there; the order is new.
- **The decision is at the top.** Approve, Reject and Skip (or Undo, or *I tested it*) sit right under the name, with **Make a preview** beside them. On a phone the bar stays on screen while you scroll.
- **Header.** The name once, then small labels for the list the file is in, the confidence, Held, the type, the picture size and the file size. One path line; the network path opens on a tap.
- **Previous and Next** (keys `p` and `n`) walk the list the record was opened from, with its filters. Past the last file they return to the list.
- **Two columns:** *What SyncHub suggests* (the plan, how to handle it, the file name, redo) and *About this file* (playback, picture quality with the bitrate and score in the same card, the file's facts).
- **Tabs below:** **Tracks** (now listed for every file, not only when a removal is suggested), **Why and history** (reasons, jobs for this file, history) and **Copies and preview**.
- Fixed: the conversion profile picker ran off the side of its card on a phone.

**One Library list page with a Status filter (no migration).**
- **`/library/queue` is one page for every list.** The row of queue buttons (Ready to approve, Suggested changes, ... Rejected) is replaced by a **Status** filter beside Share, Confidence, Type, Folder and Quality check. Choosing a status opens that list at once and shows how many files each holds. **All files** is new: everything the Library knows, with a Status column.
- **Below minimum quality is one of the statuses** (`?status=below_minimum`) instead of its own page. Its rows keep Accept as is, Request better copy, Show releases and Rename and move only. The settings, Stop all checks, Clear quality results and the AI test sit in a closed **Quality tools** panel on that status (they also stay on Options).
- **The Library cards are unchanged**; **Open list** opens the page with that status chosen, and the loose-file buttons add the folder filter.
- **Old addresses keep working:** `/library/queue/<name>` and `/library/quality` show the same page with that status.
- **A record's back link returns to the list it was opened from** with every filter kept (before, only the search, share and confidence came along).
- **Show page: Open records** lists the show's files (All files, searched by the show's name, TV only).

**Getting from one page to the file's record, and Poor quality on the movie and show pages (migration 046).**
- **Jobs open the file's record.** A job's details have an **Open record** button, and each row of the Jobs list has a small **Record** link. It works for conversions, hiding or deleting an original, quality and damage checks, previews, Radarr/Sonarr replacements and extra copies. A scan, a test copy and a worker's own work have no single file, so no button.
- **A record lists its jobs** ("Jobs for this file"), and each one opens that job on the Jobs page (`/jobs?job=12`).
- **New downloads:** the file name opens its record, or the film's or show's page while the file has no record yet.
- **Movie page:** **Open record** (the main file; every file under Your copies has its own), **Poor quality** and **Show releases**.
- **Show page:** **Poor quality** and **Show releases** for a season (a season pack), and the same two buttons on each episode (click the episode). This is new: until now a better copy could only be asked for a film.
- **Poor quality** asks what is wrong (optional), puts the release that was grabbed on the blocklist and sends the best other release on offer to the download client. If nothing better is on offer nothing is blocked and nothing is grabbed. The old file is kept; Radarr or Sonarr replaces it on import. The page shows who flagged it, when and why. It needs the Library permission.
- **DVR recordings are never included.** A film that is only a recording, and an episode that is only a recording or that Sonarr did not download, has no buttons and is refused by the server; a season request skips them.
- **The Media tabs stay on the queue, record, review and preview pages**, so Jobs, Workers and the rest are one tap away.
- Fixed: on the Jobs tab opened by its own address, a job's details and its Cancel, Retry and Decide buttons did nothing until the Workers tab had been opened.
- Not run against a live Sonarr from here (the calls are Sonarr v3's documented `history/series`, `history/failed/{id}` and `release`); each step says what happened.

**Media share no longer drops overnight (no migration).** Update workers (re-run `setup-worker.sh`, or add the option by hand on a hand-made setup).
- **CIFS shares are mounted with `noserverino`** in the generated /etc/fstab lines and the example. With an Unraid user share the server's file ids change, and the share's top folder then fails with "Stale file handle" while the marker file still reads fine. On a hand-made worker add `,noserverino` to the share's line in /etc/fstab, then `sudo umount -f -l <mount point>; sudo mount <mount point>` and restart the worker container.
- **The mount watchdog** writes the real error ("Stale file handle") to its log, restarts the worker container after any remount (the container's bind mount can keep pointing at the old mount), also checks that the container can list each share, and retries a share every 10 minutes instead of every minute once three remounts in a row did not help.

## 1.6.0

Migrations 044 and 045 are new since 1.5.1. Update SyncHub first, then the workers.

**Polish, part 2: fewer tabs, one size rule, a tidier Options page (no migration).**
- **Versions is now a section of the Library tab** ("Extra copies"); the old `/versions` address opens it. **Originals is now Cleanup.** **Players moved to System, Admin.** The Media tabs are Library, Cleanup, Workers, Jobs, Storage and Options.
- **The old limits in GB are gone.** Compression is judged by video bitrate only (re-encode above, aim for, safety size), which is what had been in use since 1.4. The unused rows `movie_max_gb`, `movie_target_gb`, `tv_max_gb_per_hour`, `tv_target_gb_per_hour` and `size_mode` in the settings table are ignored.
- **Options has one Quality section** with a short note on what each check does; the AI test is folded away.
- Docs refreshed (design notes, features, quality) and a timing-dependent library cache test made deterministic.

**Polish, part 1: Dolby Vision in the conversion, retention choices, clearer names (no migration).** Update SyncHub, then the workers.
- **Dolby Vision 7 to 8.1 is a step of the conversion, not a separate job.** When "Dolby Vision 7 becomes 8.1" is the rule (Options, or a profile's rule), a profile 7 file is remuxed to 8.1 (no re-encode) whenever it goes through a Library conversion or a Radarr/Sonarr replacement. The Versions tab no longer lists Dolby Vision files and the `dv7_remux` setting is gone; there is one setting. A file converted this way keeps every track: track clean-ups and a compatible audio track planned for it are not applied in the same pass, and the file report says so.
- **Originals retention is a choice:** "Delete the replaced original" for Radarr/Sonarr replacements (right away, after 7 days, after 30 days, never) and "Delete the original after a library conversion" (never, 7 or 30 days) are separate settings.
- **After a Radarr/Sonarr replacement finishes, SyncHub scans the folder** so the Library file report shows the new file.
- Option names say what happens: Do nothing / Ask me first / Convert automatically when safe.

**Originals page: file names open the file's report.** Click a name in either list to open that file's report in the Library, where you approved it. No migration.

**Work drive: see what uses a worker's disk, and delete old job files (no migration).** Update SyncHub, then the workers.
- **Workers > Work drive** (button on each worker card) shows a bar of what fills the work folder (job folders, kept originals, logs, other) and the free space, then a table of the 40 biggest job folders with their job title, state (running, finished, failed, cancelled, waiting for you, stopped part-way), size, age and the date they go automatically. The worker measures its folder every five minutes in the background.
- **Delete files** removes one job folder. **Delete all finished** and **Delete failed older than 3 days** show the count and GB first. A failed job that is retried later copies its file to the worker again.
- **Protected:** a running job, a result SyncHub has not received yet, a job waiting for your decision or stopped part-way (never in a bulk delete), and anything in the folder that is not SyncHub's (shown as Other, never touched). The worker checks again on its side. Kept originals stay on the Originals page.
- Not included: deleting automatically when the disk is nearly full.

**Replaced originals now stay on the share, renamed (no migration).** Update SyncHub, then the workers.
- When a Radarr/Sonarr download or a Dolby Vision 7 file is replaced, the original is renamed next to the new file (`Film (2020).mkv.synchub-original`) instead of being copied to the worker. It is one instant rename on the share: nothing is stored on the worker's disk, and Radarr, Sonarr and Jellyfin ignore the unknown extension. Subtitles and `.nfo` files keep matching because the new file has the old name. It uses share space (original plus new file) until the original is deleted.
- Safe order as before: the new file is made, copied and checked first; only then is the original renamed and the new file put in place. If putting it in place fails, the rename is undone. If a job stops in between, the next attempt puts the original back first. The new file is never discarded on a failure.
- **Setting:** Library settings > "Where a replaced original goes": on the share (default) or on the worker PC (the old way). Keep days stay as they were (30 unless you changed them; 0 keeps nothing). If the share will not rename, or the `.synchub-original` name is already taken, that file is kept on the worker instead and the job log says so.
- **Originals page:** shows where each original is kept, with Restore (two renames; the new file is set aside as `.synchub-converted` for 7 days), Keep longer and Delete now. The expiry sweep deletes a renamed original only while the new file is still on the share. A second list shows every Library conversion whose original is still on its source share, with a **Delete original** button (the same checked deletion as the timer). Originals already held on workers stay listed and work as before.
- Needs a real-share check on `wtwo`: replace one small file and look for the `.synchub-original` file beside it.

**Worker health: temperatures, history, alerts, a cool-down guard and drive health (migration 045).** Update SyncHub, then the workers.
- **Temperatures.** The worker reads the PC's sensors (CPU, drives, GPU where exposed) and the integrated GPU's clock; the Workers page shows them, and a "Hot" or "Cooling down" badge when it matters.
- **History.** One point every five minutes for 14 days (CPU, hottest temperature, free work space, jobs running, GPU encodes). **Stats** on each worker draws them as charts for 6 hours up to 14 days.
- **Alerts** (through your notification settings, administrators): the CPU stays at or above 85 °C for 10 minutes ("Worker running hot", and one all-clear when it cools); the work folder has under 30 GB free; a drive fails its health check or is 90% worn out (urgent). Each is told once, not every minute. The numbers are per worker in Edit worker > Settings.
- **Cool-down guard.** At 90 °C for 5 minutes the worker is given no new jobs until it is back under 80 °C. A running job is never stopped. Switch it off per worker in Edit worker.
- **Drive health.** The PC's helper reads SMART and NVMe wear every 6 hours and when you press Scan drives (needs `sudo apt install smartmontools` on the PC; without it the drive list says so). The same report says whether the PC is allowed to suspend, which would drop the shares.
- Not included: estimated finish times for queued work.

**Choose the work drive from SyncHub, and a busy GPU now makes big films wait (no migration).** Update SyncHub, then the workers (the PC's helper updates itself with the worker).
- **Work folder and drives (Edit worker).** "Scan drives" asks the PC's helper to list its drives: name, SSD or HDD, where it is mounted, free and total space, and whether it has room for the biggest queued job. "Use for work files" fills in a folder on that drive; Save applies it. The helper switches only when the worker is idle, only to a folder on a separate mounted drive that is writable (never the system disk by accident), keeps the old `.env`, and puts everything back if the worker does not start. What it did is shown under the field. SyncHub never formats or mounts a drive; an unmounted or blank drive is listed as "needs setting up on the PC". Old job folders are not moved.
- **When the GPU is busy (Edit worker, Settings).** *Smart* (default): a film under 10 GB uses the CPU at once, a bigger one waits for the GPU and is given to the CPU only after 3 hours. *Always wait for the GPU*, or *Use the CPU* (the old behaviour). A waiting film is already copied to the PC, shows as "Waiting for the GPU" on Media > Jobs, and starts the moment the GPU is free while the encode before it copies its result out.
- How many films may be copied ahead is limited by the worker's slots and, from the queue fix above, by free disk space.

**Queued jobs now wait safely and say why (migration 044).** Update SyncHub. Two big convert jobs (about 101 GB and 171 GB of space needed) sat in Queue for hours because the worker's disk had 73 GB free, and nothing said so.
- **Space is reserved across jobs.** A worker is no longer given two jobs that each fit the free space but not together: the space jobs it is already running may still need, and the jobs handed out in the same check, are counted before the next job is given. Counted in full, so a job waits rather than the disk filling.
- **Every waiting job says why.** On Media > Jobs a queued job shows "Waiting: wtwo: needs 101 GB free on the work disk, only 73 GB is available" (or a missing tag, an agent that cannot do the job yet, or a share that is not mounted).
- **Stuck queue alert.** A queued job that has waited over an hour because no worker is online and ready, or the workers cannot take it, shows as "Stuck jobs" in the problems list and sends one notification (new "Jobs are stuck in the queue" event, on for administrators by default). Waiting behind busy slots is not stuck.

## 1.5.1

Migration 043. Update SyncHub first, then the workers.

**The Library page no longer takes minutes to load (migration 043).** Update SyncHub. Greg's watchdog log and a timing run on his server found two causes.
- **A slow database lookup.** The Library's "low quality" list asks, for every file, for its newest finished quality check. On Greg's database SQLite answered that by reading every finished check for every file (36 s for 1,494 files and 1,180 checks, a single lookup 22 ms), and every Library refresh waited for it. Migration 043 adds an index that answers the question without reading the checks, and the list now finds all the newest checks in one pass instead of one lookup per file. The Library's timer also accepts a list a few seconds old instead of waiting for a new calculation (a person pressing a button still sees the current one).
- **The live-update stream held a web thread for ever.** Since 1.5.0 the page-timing code measured every response's length, and for the endless `/api/stream/events` stream that meant reading it to the end: the request never finished, the stream never started, and every open tab (and every reconnect) used up another web thread and kept collecting events in memory. Streaming responses are no longer read to be measured.

**The Library page no longer stalls for minutes while other work is running (no migration).** Update SyncHub. The watchdog entries in Greg's log showed the stuck thread inside the "low quality" list, reading about 13,000 files one row at a time. Each row read gives up the interpreter and then waits for another turn; while any other thread is busy a turn takes about 5 ms, so a plain read of that size took minutes even though the database itself answered in well under a second (the Page timings "in execute" figure does not count row reading, which hid it). The list now comes back as one aggregated value and only the few flagged files are read in full, and the turn length is cut tenfold, which speeds up every other large read too.

**Big calendars no longer freeze the app, and a slow page now says why (no migration).** Update SyncHub. Greg's restart log showed the Library page and its refresh blocked for 107-118 s at once (under a second of that in the database), ending right as the scheduled Dashboard jobs ran. Reading a large Google calendar in Python takes tens of seconds and holds up every other request while it does; the Dashboard jobs and the TV page did it again each time a calendar was downloaded (every 10 minutes) or the app started.
- The calendar text is cut down before it is read: single events that lie wholly outside the days being shown (give or take two days) are left out, so a calendar with years of history is read as if it held a couple of weeks. Repeating events, their exceptions and anything unusual are always kept, and the same events come out (tested against reading the whole calendar).
- When a page has run for over 20 seconds, the log gets one `Slow request watchdog` entry (at most every 2 minutes) listing what every thread is doing at that moment, so the code holding it up is named. `SYNCHUB_WATCHDOG=0` switches it off.

**Library pages no longer pile up behind a slow refresh (no migration).** Update SyncHub. When files, quality results or settings kept changing (a scan running, workers reporting), every request that arrived while the Library's recommendations were being worked out waited, then worked them out again itself, one after another. Greg's log showed `/library` taking 206 s and the refresh 173 s with under a second in the database, and the Library page never loaded. Now a request reuses any result that was worked out entirely after it arrived, so waiting requests share one refresh, and the background refresh (every 4 or 30 seconds) shows the last result instead of queueing behind someone else's work.

## 1.5.0

Migrations 030 to 042. Update SyncHub first, then the workers; each worker shows its version and commit on the Workers page.

**Housekeeping (migration 042, no setting).** The Library and dashboard caches (1.5.0's faster pages) were thrown away constantly: a worker PC checking in every minute and every Jellyfin webhook event wrote a setting, and any settings write counted as a change. Those bookkeeping settings (worker check-in, webhook last-seen, DDNS status, updater logs, Pushover quota, notification pauses) no longer count, so the pages stay fast. The TV dashboard now has one lock per mode instead of one for everything, so one slow calendar or weather fetch no longer holds up the other screens; the calendar reader keeps up to 16 parsed calendars, reads one without holding up the others, and drops the old copy when a calendar is downloaded again. Also: unused imports and five unused functions removed, `tools/db_table_sizes.py` and `tools/export_sanitized_db.py` now ship in the image (`docker exec synchub python /app/tools/export_sanitized_db.py /data/synchub.db /data/sample.db`), and a README link text fixed.

**TV dashboard fix: "Show on the TV now" stays up (no migration).** Update SyncHub only. Pressing Show on the TV now outside the morning or evening window opened the page, and the minute job closed it a minute later because it was outside the window. A screen shown by hand now stays for 30 minutes (and through the end of a window that falls inside that time), then closes. Close on the TV still closes it at once. Welcome home still closes after its own display time (2 minutes by default, Settings, TV dashboard, Welcome home).

**TV dashboard phase 2: its own Settings tab, Welcome home, an evening screen (no migration, no new packages).** Update SyncHub only.
- **Settings, TV dashboard** is a new fourth tab. The dashboard moved out of Connections (UniFi Network stays there, it is an integration). A status bar shows whether it is on the TV, the last problem and whose phone is home, with Show / Show tomorrow / Close buttons. Sections fold open and shut, and each person is a collapsed card with a one-line summary. Saved settings keep their names, so nothing is lost.
- **Welcome home:** when a phone joins the home Wi-Fi after being away 15 minutes or more, the TV shows "Welcome home, Sam!" for 2 minutes (setting), waking the TV from standby (setting) and putting it back to sleep after. Per-person switch and custom line, any person (adults now get a phone field too), quiet hours, a once-an-hour limit, never over a film, camera or another app, one page for two arrivals, "Happy birthday" on a birthday. The Wi-Fi is checked about once a minute all day, one UniFi call shared with the "Left for school" check. The Settings page lists what happened lately.
- **Evening screen** (8 to 10 pm, Sunday to Thursday, off by default): tomorrow's weather and hint, each student's leave-by time or no school, and each calendar person's events.
- **Extras:** sunrise and sunset, moon phase, UV index and air quality, birthday banner, and a choice for the bottom line (quote, dad joke, fun fact, this day in history, or rotate), each with a built-in fallback. New jokes/facts/history sources and the air quality service are untested from here; if one fails the built-in list or nothing is shown.
- The TV page refreshes every 30 seconds now (it was 2 minutes) so a welcome appears promptly.

**Faster Library and Media pages (migration 041).** Update SyncHub; workers are not involved. From Greg's own timings (/library about 8 s and 6,900 queries, the refresh 4 s and 2,800 queries, with only 0.8 s of that in the database), the time went into working out every file's recommendation again and again.
- **Only the open tab is built.** The Media page used to build all eight tabs on every visit, so opening any tab cost as much as all of them. Now the open tab is built with the page and each other tab is fetched the first time you click it (a "Loading..." line for a moment). Tabs, addresses and permissions are unchanged; the new `/media/pane/<tab>` address serves the tab content.
- **Recommendations are kept in memory** until something they depend on changes: a counter (`change_counter`, set by database triggers on files, quality checks and accepts, profiles, settings and shows) goes up on any such change. The Library overview, the queue pages (which worked everything out twice), the Quality page and the Versions list reuse the result. The background refresh may show a result up to 10 seconds old while a scan keeps changing files; a button press and every page visit read it exactly.
- **Each conversion profile is read once** while the recommendations are worked out, not once per file (about 9,000 queries for 2,700 files).
- Measured on a 2,700-file test library: /library 2.2 s and 24,266 queries before; first visit 0.6 s and 159 queries, then 26 ms. The refresh went from about 0.9 s to 20 ms. Greg's real library is slower per file, so compare with Tools > Page timings.

**Loose films box opens the right lists (no migration).** The box used to open only *Suggested*, which was empty when the loose films were in another list. It now shows one button per list that holds loose films, with the count (done and rejected files are not counted).
**Page timing tools (no migration, no setting).** Update SyncHub; workers are not involved. The first step of making slow pages faster: measure them.
- Every page request is timed (not static files, posters, or the workers' and players' own polling). The browser's developer tools show it in the `Server-Timing` header (total, database time, number of queries); a request over one second is written to the log as `Slow page: ...`.
- **Tools & Operations > Page timings** lists, per page, how often it ran, average, 95th percentile and slowest time, queries and size, plus the slowest single requests (last 300, memory only, cleared on restart). Open the slow pages (Library, Dashboard, Jobs, ...) and press *Show timings*.
- `tools/benchmark_pages.py` (in the image as `/app/tools/benchmark_pages.py`) times every page against a *copy* of a database and each heavy step behind the Library page: `docker exec synchub python /app/tools/benchmark_pages.py /data/synchub.db`. Save the output to compare before and after a fix.
**Phone remote: tabs and a keyboard button (no migration).** Update SyncHub only. On a phone the Remote page now keeps Now playing pinned at the top (tap it for the playback controls) and has a bar of four tabs at thumb height: **Remote** (Back, Home, Options, keyboard, arrows, transport, volume), **Apps**, **Watch** (Watch a movie, Cameras) and **More** (Power on, Sleep). The last tab used is remembered on that phone. Tablets and computers still show everything at once in two columns.
- **Keyboard button** (the ⌨ next to Back/Home/Options, on TVs that can take typed text): opens a sheet that types on the TV as you type, only the new letters, with a Backspace for each letter you delete. Buttons: ⌫, Clear and Search ↵ (Enter, or OK where the TV has no Enter). Works on Google TV, Android TV over ADB and Roku (Android TV over ADB only takes letters, numbers, space and . _ @ -; other characters are refused in the box with a note).
- No server change: it uses the existing text and key calls.

**Library lists: loose films, quality check, type, shorter suggestions (no migration).** Update SyncHub, then the workers (only the poster move needs a worker).
- **Loose films.** A film is loose when its folder holds other films, or it sits directly in a library folder (`Old Movies/Alien.mkv`). The Library overview has a **Loose films** box with the count, and every list has a **Where it sits** filter (loose / in its own folder) and a *loose* badge. Approve (one by one, or together: the bulk button follows the filter) puts the film in its own `Title (Year)` folder.
- **Behaviour change:** a film that is already in the library share but in another top-level folder (Old Movies, Kids Movies) is now tidied *inside that folder* (`Old Movies/Alien (1979)/Alien (1979).mkv`) instead of being moved into `Movies/`, so it stays in its own Jellyfin library. Files on other shares are still copied into the movie folder as before.
- **Quality check column and filter** on every list: Queued or checking, Not checked, the result (e.g. Good 82), Low quality, Too small. Movies only.
- **Type badge and filter**: Movie or TV episode, with *Movies only* / *TV shows only*. (The bulk Approve bar is hidden while the Type or Quality filter is on, since bulk approval does not know those filters.)
- **Shorter suggestions**: more than three subtitle tracks to remove show as a count ("Remove 23 subtitles (English x3, French x2, +4 more languages)"); the film's page still lists every track.

**Loose films move with their artwork (no migration).** Update SyncHub, then the workers (the artwork move is in the worker). When a film sits loose in a shared folder (for example `Movies/Heat (1995).mkv` next to other films), the Library page already offers *Rename in place*, which puts it in its own `Movies/Heat (1995)/` folder, tells Jellyfin and, when a path is set, Radarr. That move now also takes the film's poster and artwork with it: `Heat (1995)-poster.jpg`, `-fanart`, `-banner`, `-landscape`, `-thumb`, `-clearlogo`, `-disc` and `Heat (1995).jpg` (renamed to the new name), plus `poster.jpg`, `folder.jpg`, `fanart.jpg` and the like when the film was the only video in its old folder. Subtitle and `.nfo` files already moved. Other films' files are left where they are, and nothing is deleted or overwritten.

**Hide the original from Jellyfin, labelled copies, folder path (migration 040).** Update SyncHub first, then the workers (the new `hide_source` operation needs a new worker; an old worker simply never takes those jobs).
- After a verified copy or conversion of a film into another share, a worker puts an empty `.ignore` file in the original's folder, so Jellyfin lists only the new copy (and the Dashboard stops counting the original as an extra version). Nothing is deleted. It is on by default (Library settings, *Hide the original from Jellyfin*); a folder that holds another video file is never hidden. Deleting the source later removes the `.ignore` file with it.
- **Your copies** now marks each file: Original (hidden or visible in Jellyfin), Converted copy, or 1080p remote copy, puts the converted copy first, and has **Hide from Jellyfin** / **Show in Jellyfin again** and **Copy Windows folder path** (built from the share's SMB address and name, e.g. `\\192.168.128.245\TFiles\Movies\Scream (1996)`) so you can open the folder in Explorer and delete by hand.
- Library settings has **Hide the originals of films already copied** for earlier conversions.
- Radarr, Sonarr and Jellyfin paths on the Storage page now match whatever the upper/lower case, and the "No share has a Radarr/Sonarr path that covers ..." message lists the paths that are set.

**Faster TV dashboard setup.** On each school day of a student there is a **Copy to...** box (all other weekdays, or one day); each person has a **Duplicate** button (a student's copy keeps the school week but not the phone); and a student can **Copy the week from** another student. Everything stays editable afterwards.

**Dashboard extras.** Active US National Weather Service alerts (moderate or worse) show as a banner, with a one-line hint (take an umbrella, take a jacket, snow, hot). New **Countdowns and birthdays** list (a full date counts down once, `MM-DD` repeats yearly) shows the next three within 90 days. When every student with a watched phone has left, the screen says **Everyone has left for school**; the new option *Close the dashboard early once every student with a watched phone has left* then closes it for the morning.

**Per-student school days.** Each student can have their own **No school days** list and an optional **school calendar link**: all-day *No school*, *Holiday* or *Break* events close that student's day, and *Minimum day* or *Early release* events show as a note. The list under the people stays for everyone. The Ponderosa 2026-27 dates are in the project files (`school/ponderosa-no-school-2026-27.txt`).

**Cleaner movie names (no migration).** Update SyncHub, then workers. Movie names drop release debris after the year (REPACK, UHD, DV, MA, 5.1, group) and leading site tags like [DEVIL-TORRENTS.PL]. The analysis version is bumped, so run a scan again: every file, including ones already moved into the destination share, gets a new suggested name, and the Library page offers "Rename in place" (folder and file) for those whose name changed.

**Morning TV dashboard (no migration).** Update SyncHub only (no worker change). New Python packages `icalendar` and `recurring-ical-events` (rebuild the image).
- **A morning screen on a TV.** In a window you choose (default 6:30 to 8:30, weekdays) SyncHub wakes a Google TV / Android TV, opens a full-screen page and closes it at the end: time, current weather and five-day forecast (Open-Meteo, ZIP code, US or metric units), a quote of the day (built-in list when offline), and a column per person.
- **Calendars** for adults through each person's private ICS link (Google, iCloud, Microsoft 365 / Outlook), with repeating events, all-day events and the next day with events when today is over.
- **School weeks for students:** leave-by, start and end times per weekday, a countdown, and typed no-school days (holidays, breaks).
- **"Left for school" from the Wi-Fi.** New **UniFi Network** settings block (its own address and API key, Test connection, phone picker) reads connected devices; a phone must be seen at home, gone for 3 minutes and after 6:30 to count, and stays "left" for the day.
- **Safe on the TV:** left alone if something is playing, a camera is showing or another app is open; Show/Close buttons; asleep TV put back to sleep; the last problem shown on the Settings page. See docs/TV_DASHBOARD.md. Untested on a real TV browser and a real UniFi Network console.

**Simpler conversion and quality settings (migration 039).** Update SyncHub first, then the workers (the bitrate-target encode needs a new worker; an old worker keeps using constant quality).
- **Compression is decided by video bitrate only.** Per picture size there is now a *re-encode above* number and an *aim for* number: 4K 50 then 35 Mbps, 1080p 25 then 12 Mbps. 720p and smaller are left alone (0 = never). Audio is not counted. The "x ceiling" trigger and the GB limits are gone from the main card (the GB limits live under Advanced and are off, 0). Saved settings are moved to the new defaults by the migration; Space saver keeps its own behaviour (21 and 9 Mbps).
- **Bitrate-target encode.** New *Encoding* choice: *Aim for the bitrate* (default; an average-bitrate x265 encode at the aim-for number, so the size is predictable) or *Constant quality, never above the bitrate* (the older CRF encode, often smaller). In target mode the CRF is not used. Single pass.
- **The extra 1080p copy is offered for every 4K film** (the "for films over (GB)" box is 0 by default; a number still limits it). It stays a recommendation you approve.
- **Dolby Vision profile 7 is converted to 8.1 by default** (no re-encode, so the file is not also compressed; profile 8 is still compressed as HDR10 unless you choose Leave it).
- **TV episodes follow the same bitrate rules** (scaled by the episode share) and stay off by default.
- **Clearer Options page.** The compress card is split into *When to compress* and *How to compress* with a one-line "Right now" summary; default profile, delete-source and Radarr/Sonarr come first; the profile list shows each profile's description and badges for what it changes; profile rule boxes show what the Options page says now in grey.
- **Quality checks skip files under the minimum resolution.** New downloads and the Library pass no longer check them; they show **Too small, needs a bigger copy** instead of a score. *Check quality* on a file still runs. The AI test stays an off-by-default experiment (docs say so). The seconds-per-part box says 10 is faster but less accurate.

**Cameras on a Roku.** The remote's Cameras button now works on a Roku: the camera opens full screen in Play on Roku from the relay's HLS stream (a few seconds of delay, no picture-in-picture), and Close goes Home and carries on with the title. See docs/CAMERAS.md.

**Hold low quality files (migration 038).**
- **Held from conversion.** A file below the minimum resolution, scored low or damaged is never converted. It leaves Ready, Suggested, Worth a look, Format conversion and Done and lives on the Below minimum quality page, where **Rename and move only** puts it in the right folder (rename inside its share, or an unchanged copy). **Accept as is** is the only way back to normal conversion. Enforced when approving (single, bulk, review), in the job planner, on the Versions tab and in the download pipeline. A job that already exists keeps running and shows a warning.
- **Check first, then convert.** Approving a conversion queues a quality check (and a damage check when that pass is on) first; a passing file gets its job, a low or damaged one is held. Option **Before converting** on Options > Quality.
- **Below minimum quality is its own page** (`/library/quality`) with search, share filter, paging and Export, like the other Library lists.
- **Fixed: Your copies blank.** The movie page now uses every Jellyfin item linked to the film, also finds files by name (title and year), says which Jellyfin path no share covers, and the mapping that names a folder wins when two use the same Jellyfin path. Storage warns when you save a path used twice.

**Quality cleanup (migrations 036 and 037).** Update SyncHub first, then the workers (the damage check needs a new worker).
- **Fixed: the quality settings boxes were blank.** The Options > Quality boxes read a template value that Jinja resolved to the dictionary's own `values` method, so every box (and the selects) showed blank and Save then complained "must be a whole number". The page now reads the real values; a blank stored value falls back to the recommended one (10 parts, 30 s, flag under 60, minimum 1080), each box shows its recommended value, a blank box saves the recommended value, and there is a **Reset to recommended** button.
- **Below minimum quality is a box** next to Done and Rejected on Media > Library (count, being checked, waiting). **Open list** shows the list.
- **Request better copy grabs the top pick.** It blocks the old release, then grabs the best release that meets the minimum resolution, ignoring Radarr's cutoff. Nothing qualifying: nothing is blocked or grabbed and the page says so. **Show releases** is unchanged.
- **Better-copy requests are followed:** searching, queued, downloading with percent, importing, imported, a problem or nothing found, from Radarr's queue (migration 037).
- **Damage check:** optional whole-file decode-error check (button on a film, optional off-by-default pass, one file at a time). Flags "Damaged: N decode errors" and never hides a scored result.
- **Pause, Stop all checks, Clear quality results** on Options > Quality. Clear results on the scan form cancels waiting checks first.
- **Jobs page order:** running first, then waiting, then finished (newest first), with worker updates and benchmarks mixed in by time instead of stuck at the top.
- **Failed jobs row** opens the Jobs page and has a **Dismiss** button.
- **Dashboard** counts every show in the shows total ("N shows (N complete)"); movies still count what Jellyfin has.
- **Database:** Jellyfin events are kept 7 days (a saved 365 becomes 7; older events go on the next nightly prune). Tools has a **Database size** card with a **Compact database** button (refused while a job runs).
- **Scans look at details only by default.** A file already read more thoroughly (last 30 s) is not looked at again.

**Request better copy for films Radarr does not have.** The button now adds such a film (a loose file in `Old Movies/`, for example) to Radarr and searches, using the TMDB match Jellyfin has for the file. The old file is kept; delete it by hand once the new copy is in Jellyfin.

**AI quality test, worker side (PR 2 of 2).**
- **Worker op `quality_ai`.** Takes 3 frames from each sampled part of a film (HDR tone-mapped to SDR, wide pictures scaled to 1920) and scores them with MUSIQ, TOPIQ and CLIP-IQA from `pyiqa`. A model that cannot load is reported and the others still run. The models see one picture at a time. Not run against real models or films yet (tested with stand-ins).
- **Same worker image, optional layer.** The Dockerfile installs PyTorch (CPU) and fetches the model weights at build time when the build folder's `AI_QUALITY` file says `on`. Off by default; a failed download leaves a normal image.
- **No SSH.** Workers page > Edit worker > **AI quality test** makes the PC's helper rebuild the image when the worker is idle, as a row on Jobs. `setup-worker.sh --ai-quality` does it for a new worker; `update-worker.sh --ai-quality on|off` and `--ai-status` for by hand.
- **Changed from the plan:** the plan named FAST-VQA and DOVER, but `pyiqa` does not include them. Those are separate projects and stay a later option.

**Quality follow-ups: the Library section, settings on Options, AI test card, Resume menu (migrations 034 and 035).**
- **Below minimum quality moved to the Library tab.** The flagged-files list (with Request better copy, Show releases, Accept as is, Check again) is a section of Media > Library. `/library/quality` redirects there. The Dashboard's "files flagged as low quality" line is gone.
- **Quality settings moved to Media > Options.** Minimum resolution (default 1080p), the score limit, parts sampled, new downloads and the Library pass. Same settings, same save call, nothing to migrate. They were always user-set.
- **Quality test card (Options): Standard, AI or Both** on one file, results side by side. The AI half is a `quality_ai` worker job that only a worker with that feature takes, so AI and Both are greyed out until a worker has it (the worker side comes in the next PR). Compare only: it never flags a file or requests a copy.
- **Jobs page covers more worker actions.** *Restart worker* and *Set up camera relay* now show as rows next to updates and benchmarks (migration 035 widens the task kinds).
- **Resume menu no longer hides behind the search bar** on the Dashboard (Continue Watching now stacks above the controls panel).

**Jellyfin mounts of one share, and matching a film to its files (migration 033).**
- **Storage page: "Jellyfin: other mounts of this share".** A share that Jellyfin mounts in pieces (`/media` is `Movies`, `/OldMovie` is `Old Movies`, `/TV2` is `TV Shows`...) is now described one line per mount, `path Jellyfin sees = folder inside the share`. The single Jellyfin path still works for a whole share. The same lines tell Jellyfin where a finished file is.
- **"Your copies" works for loose files.** The movie page matches a film to its Library files by the Jellyfin item's path through those mappings. A loose file in a shared folder (`Old Movies/X.avi`) matches only itself and its `- 1080p` extra, not every film beside it. (The first version matched every file in the folder.)

**Quality checks, part 2: minimum resolution, gentler scores, request a better copy (migration 032).**
- **Minimum resolution (default 1080p).** A file with a smaller picture is flagged Low quality whatever its check says, even if never checked (a 480p file used to score "good"). Width counts as well as height, so widescreen films with black bars pass. Setting *Minimum resolution* on the Low quality page; 0 turns it off.
- **Smoother scoring.** The bitrate, block and blur penalties now grow gradually instead of jumping at a line (0.069 bits per pixel used to cost 10 points, 0.071 nothing). Mild results show as plain information, not warnings, and only a real shortfall says dark scenes will look blocky. Older results are scored again from their stored numbers; no new check is needed.
- **Request a better copy from Radarr (movies).** On a flagged film: *Show releases* (read only: lists the real upgrades from Radarr's indexers), *Get this one* (blocks the release that was grabbed for the file, then sends the chosen release to the download client) and *Request better copy* (blocks it and asks Radarr to search again). Each request is recorded. See [docs/QUALITY.md](docs/QUALITY.md). Not run against a live Radarr yet. TV shows are not included.

**Quality checks (movies, PR 1 of 2; migration 031).** Rate how a file looks without an original to compare with. See [docs/QUALITY.md](docs/QUALITY.md).
- **Worker op `quality`.** A worker samples about 10 short parts of a film (low CPU priority, read from the share, nothing copied) and reports decode errors, blockiness, blur, interlacing and frozen picture. SyncHub scores the numbers, so the rules can change without a new worker. Update workers first: only an agent with the `quality` feature takes these jobs.
- **Where it runs.** A *Check quality* button on the movie page and the Library record page; every new Radarr/Sonarr import (flag only, setting *New downloads*); and an optional Library pass that checks unchecked films a few at a time and never while Jellyfin is playing something (off by default).
- **Low quality flag.** Files scoring under 60 are flagged: a link on the Dashboard and a Low quality page (/library/quality) with the findings, the settings and *Accept as is*.
- **Movie page: Your copies.** Every file of the film with its picture, HDR/Dolby Vision, codec, bitrate, bits per pixel, audio, file check and quality, with badges for the full quality copy and the 1080p remote copy (or a note that none exists).
- Not yet run on a real worker or against real films: the block and blur limits are guesses to tune. Radarr "better copy" requests come in PR 2.


- **You can now tell which code is running.** The version number only changes at a release, so two builds could both say 1.4.0. SyncHub's footer now reads `SyncHub v1.4.0 (061cd30)` (hover for the build time), each worker on the Workers page and each player on the Players page shows its commit under the version, and a worker on the same release but a different commit than SyncHub is marked "not SyncHub's build". The automatic update helper logs both ends of an update (`Updated 1.4.0 (9bd17b8) -> 1.4.0 (061cd30)`) and the Jobs row says the same. The commit comes from the image (`REVISION` and `BUILD_DATE` build arguments, set by the publish workflow) or, on a worker, from a `BUILD_INFO` file that `update-worker.sh` and `setup-worker.sh` write before building. Update SyncHub first, then the workers; a worker that has not been rebuilt yet shows no commit.
- **Preview clips and imported downloads now use the chosen conversion profile's quality and speed.** The preview (and the compression of an imported download) used the Options page's quality (CRF 22) even when the file's profile said otherwise; the profile's quality, speed and 10-bit setting now apply, with the size cap added on top. The preview results page shows which profile was used, says that the bitrate figure is a limit (quality decides how much of it is used), and shows a size target saved on the film, which replaces the profile's ceiling.
- **Worker updates and benchmarks show on the Jobs page (migration 030).** Pressing *Update* or *Run benchmark* on the Workers page now adds a row to Jobs, and an automatic (hourly) update adds one too. A row goes Queued, Running, then Completed or Failed, says in one line what happened (for example "Updated 1.2.0 to 1.3.0", or why an update waits for a running job), and opens to the update helper's log lines or the benchmark's per-encoder results. A request still waiting can be cancelled there. A request nobody answers for 30 minutes (update) or 45 minutes (benchmark) is closed as failed and says what to check. They are kept apart from real jobs (new `worker_task` table), so they never take a worker slot or hold up an update. The PC's update helper now tells SyncHub when an update begins; update SyncHub before the workers.
- **Camera on the TV opens over HTTP by default.** The TV's player (VLC) kept closing straight after opening an RTSP address. The remote now opens go2rtc's HTTP video stream; *Stream the TV opens* in the Protect settings offers HTTP video, HLS or RTSP. After opening, SyncHub checks the player is still in front: if it closed by itself it opens it once more, and if it closes again it carries on with what you were watching and says what to try. A camera is also not reopened within 4 seconds of closing the last one.
- **Record from the remote, and recording alerts (migration 029).** When a TV is playing a live channel, the remote shows *Record this airing* and *Record series* (anyone who can use the remote may; the series button asks first). SyncHub looks up what Jellyfin's guide says is on the channel, asks Jellyfin for its own recording settings, schedules it, and checks it is in the schedule. It never schedules the same program twice, says so when Jellyfin reports a clash, and says how many minutes had already gone when you pressed it (only the rest is recorded). A series rule records new episodes only. The Sessions page now shows what is on air for each live channel being watched and whether it is set to record, and each upcoming recording has a *Cancel* button. A new alert, *A recording went wrong* (admins, on by default), says when a recording clashed or errored, never appeared in Jellyfin, or came out under 90% of its scheduled length; each recording is judged once, after a Jellyfin sync has run since it ended. Not run against a real Jellyfin yet: the series rule is created from Jellyfin's own defaults with *new episodes only* switched on.
- **Tools > Live TV session details.** While a live channel plays in Jellyfin, a button shows what Jellyfin reports for it (the channel, the program on air now, the play state and which fields are filled in), with keys, tokens and addresses left out. It only reads, and it exists so the fields a Record button needs can be checked without calling Jellyfin by hand.

**TV players, step 1: connect and manage them (PR 1 of the TV control plan).** A *player* is a small PC behind a TV. SyncHub is the master and the players are slaves, like workers: they only call out, with a token each. Playing media comes in the next step.
- **Media > Players tab.** Add a player (name and a TV label), see Online/Offline, version, mpv, graphics and the screens plugged in, and press **Ping**, **Update**, **Logs**, **Restart program**, new token or revoke. Commands reach a player within about a second (a held-open request) and are dropped after ten minutes if it is offline.
- **`player/` folder.** `synchub_player.py` (standard library only, same version number as SyncHub), a systemd unit and `setup-player.sh` (one command: installs mpv and the graphics tools, checks the token, creates the `synchubplayer` user, clones the code, writes the config and starts the service). The Update button fast-forwards the checkout from GitHub and restarts the program itself; it never discards local changes.
- **API.** `/api/player/v1/` (`register`, `poll`, `commands/<id>/answer`, `log`) with its own `sp_` tokens; a worker token does not open it. New tables `player`, `player_command`, `player_log` (migration 028).
- Documented in [docs/PLAYERS.md](docs/PLAYERS.md). Not yet run on a real player PC.

**UI review, part 2: Jobs, Workers and Library on a phone and with real data.**
- **Jobs.** A finished job says "Finished" instead of its last progress line ("Analysing 646 of 684" on a Completed scan); the summary counts cancelled jobs too; on a phone each job is a block with its time and worker under the title instead of a table you swipe.
- **Workers.** On a phone each worker is one block (version, free space and last seen under the name, buttons wrapped); on a wide screen the Machine column keeps the host and OS and puts the update status and encoders under *Details*.
- **Library.** The approve buckets come first and the queues below; the stopped-files list shows 3 rows and the scan list 5, with a button for the rest that stays open when the page refreshes itself.
- **Housekeeping.** `text-muted` (deprecated in Bootstrap 5.3) is `text-body-secondary` everywhere.

**UI review, part 1: looks, wording and working with no internet.**
- **Works with no internet.** Bootstrap and its icons are served from `static/vendor/` instead of a CDN, so the whole UI looks right on a LAN with no internet. A test fails if a page loads a script, style or font from another site.
- **Table headers match the dark theme** (they were bright white), and the **Cancelled** badge is visible (it was dark on dark; the admin badge too).
- **Dashboard.** The five stat cards share one row at equal height, "1 thing needs attention" reads correctly, the search hint and Type filter no longer clip, and a new install shows a setup checklist instead of one sentence.
- **Menu.** Media lists all its tabs (Library, Versions, Originals, Workers, Jobs, Storage, Options) plus Resolution Center; the open page is highlighted correctly; the phone shows Remote only in the top bar; the TV group is named Remote.
- **Tabs and pages.** The tab row scrolls sideways on a phone instead of wrapping and reordering; the heading that repeated the tab name is now hidden (screen readers still hear it); one footer row holds the version and the Jellyfin device link; the Settings save bar has a shadow so cards do not look cut off.
- **Wording.** Library says new downloads are set on the Options tab; the Versions text no longer doubles "1080p" and says the Dolby Vision 7 facts once instead of on every row; the Remote tip says how many more tips follow.

- **Worker Logs also show the update helper.** The Logs dialog has an "Update helper on the PC" section: when you open it the helper sends its last journal lines, its checkout and version, and when it last checked for new code. No SSH or `journalctl` needed.
- **Setup steps say where to clone.** The command now clones to `~/letterboxd_scraper` and says to keep the folder; `setup-worker.sh` refuses a checkout in `/tmp` and similar.
- **Clear results of a wrong scan.** *Clear results* next to Start scan takes the undecided and rejected files of the chosen share (and folder) off the list; queued, approved and converted files stay, no file on the share is touched.
- **Camera list on the Protect settings** loads itself and shows the saved choice after a reload.
- **Protect Test connection obeys the certificate switch.** The Test button sent a switch's fixed value ("1") whether it was on or off, so the check was always on and a console's own certificate always failed. It now sends the real state.
- **Choose which cameras are served.** *Cameras to serve* in the Protect settings loads the console's cameras with tick boxes; only the ticked ones go to go2rtc and the TV's pop-up (none ticked: all connected cameras).
- **Integrated graphics shown in a container.** With no `lspci`, the agent reads the vendor and driver of each passed-in render device from `/sys/class/drm`, so the Workers page shows "Intel graphics (renderD128)" instead of "no graphics card".
- **Update helper hardening.** It replaces its own installed copy when the checkout has a newer one; before setting up the camera relay it checks that Compose will actually load the override (not when `COMPOSE_FILE` or `-f` chooses other files) and reports the reason instead of "no such service".
- **Auto-update repairs root-owned git files.** If a past `sudo git` left files in the checkout's `.git` that its owner cannot write, the update timer now hands them back once and retries the fetch instead of failing every minute.
- **Update problems show in SyncHub.** A failed fetch (or a checkout with no upstream) is reported once as an "auto-update problem" with its message and raises the update-failed notice; the worker row has an "Update log" with the last lines of the update log, so `journalctl` is not needed. The next good fetch clears it.

**A new worker needs one command and no typing (still the same PR as the buttons).**
- **Share login stored in SyncHub.** *Storage > Share login (SMB)*: the Unraid user and password are entered once, kept encrypted (key file `synchub.key` in the data folder: keep it with your backups) and given only to a worker that proves its token when it is set up. `setup-worker.sh` uses it and asks nothing. Needs the `cryptography` package (in the image).
- **GPU found, GPU used.** `setup-worker.sh` finds an Intel/AMD GPU (`/dev/dri`) or an NVIDIA GPU (`nvidia-smi`, installing the NVIDIA Container Toolkit) and puts it in the generated `docker-compose.yml`: no second compose file. `--no-gpu` leaves it out. The agent still test-encodes before it offers an encoder.
- **VMAF ffmpeg by default.** The worker image now takes a static ffmpeg with libvmaf (amd64) unless `FFMPEG_URL=none`; if the download fails the image keeps the distribution's ffmpeg.
- **Watchdog and update timer installed by the same command** (`--no-watchdog`, `--no-auto-update` to skip).
- **Docs reorganized.** New `docs/WORKERS.md` is the one place for workers; new `docs/FEATURES.md` holds the feature manual that was in the README (which now has a "Where to look" table). `UPGRADE.md` and `DEPLOY.md` are trimmed, finished plans moved to `docs/archive/`, and a test checks that every relative link in the docs resolves.
- **`--adopt`** takes over a hand-made worker: backs up its `.env`, compose file and fstab, shows what changes, and leaves its fstab lines and mounts alone.

**Worker settings and buttons in SyncHub (migration 027).** Workers page: an **Update** button (updates when the worker is idle, with the usual rollback), **More > Restart worker**, and worker **settings** (encoder, GPU encodes at once, copy speed limit, scan threads, log detail, update window, automatic updates on/off) that reach the worker within a minute instead of living in its `.env`. Needs the new `auto-update.sh` on the PC (`sudo ./agent/auto-update.sh --install` again; its timer now runs every minute and checks for new code hourly). A job over the GPU limit uses the CPU encoder instead of waiting, so integrated graphics are not overloaded.

- **Workers can update themselves.** `sudo ./agent/auto-update.sh --install` on a worker PC adds an hourly timer that pulls new code and rebuilds, but only when the worker is idle or inside a maintenance window you set. A failed update leaves (or puts back) the old version and is not retried until newer code arrives. SyncHub shows the result on the Workers page and sends the new *A worker updated itself* and *A worker's automatic update failed* notifications. `update-worker.sh` now says whether the old worker kept running when a build failed. Needs the SyncHub update first (two new worker API calls); no migration.
- **UniFi Protect cameras on the TV remote (Google TV first).** *Settings, Connections, UniFi Protect cameras* take the console's address and an API key (Test connection lists the cameras). The remote gets a **Cameras** button: it pauses what the TV is playing in Jellyfin, remembers the title and place, and shows the camera full screen in a player app (VLC by default, over ADB). A box on the remote switches camera or closes it, which unpauses the title (or reopens it at the saved place if Jellyfin's app was closed meanwhile). A relay (go2rtc) on a worker chosen in Settings turns Protect's RTSPS streams into RTSP; the worker's setup files include it, the agent gives it the cameras SyncHub learns from Protect, and the relay's address is learned from the worker. Rebuild the worker image for the agent change; an already running worker needs the go2rtc block once (`docs/CAMERAS.md`). Untested on a real console and TV.
  - **The camera relay is set up and watched from SyncHub.** A *Camera relay* card under the Protect settings shows a checklist (worker online, update helper checking in, go2rtc installed, go2rtc answering, cameras served) and has *Install / repair on the worker*, *Send cameras now* and *Test relay*; the Workers page marks the relay worker. SyncHub makes a `docker-compose.override.yml` for the chosen worker (go2rtc plus `GO2RTC_URL`) and its update helper (`agent/auto-update.sh`) applies it when the worker is idle, so a hand-made compose file is no longer edited by hand. Needs the helper installed on that worker once, and a rebuilt worker image.
  - A TLS failure that is not a certificate problem (for example a port that does not speak HTTPS) now says so and shows the real reason, instead of always blaming the certificate check.

- **Fixes and list clean-up.**
  - The job details dialog no longer freezes the page when opened from the Jobs tab (the dialogs now open from any tab).
  - **Taking records off the Library list.** A record whose file is gone has *Take off the list*; *Clear N missing* in Needs you does them all after a count; *Leave this folder out of scans* adds the folder to the scan exclusions and clears its undecided records. No file is ever touched; approved, queued and finished records stay.
- **Follow-up to the phase PR (no new migration).**
  - **Picture quality on the record page.** The video bitrate against the ceiling for its size, what the compression rule would do and the size it would give, and the VMAF score (with its floor) of a finished job.
  - **Approve together** has a profile dropdown (convert all of them with one profile) and a *What will happen* summary: how many files are compressed and about how many GB that saves, Dolby Vision conversions, compatible audio tracks and extra copies.
  - **Rejected files have their own queue,** so *Done* only means finished. A failed job stays under *Needs you*.
  - **Workers page version column,** green when the worker matches this SyncHub and "update available" when it does not.
  - **Show folders for files being brought in** get the year SyncHub knows (`Show (2018)`), and optionally `[tmdbid-N]` (Options, off by default). A folder already in the library is never renamed for this.
  - **Request notices** for the person who asked for a title: a download problem (Radarr/Sonarr *manual interaction required* or a failed download; on by default) and a download started (off by default). SyncHub switches on the *manual interaction required* webhook in Radarr/Sonarr when it creates the webhook and the service supports it.
- **Phase PR: profile rules, bitrate compression, a compatible audio track, Jellyfin naming, two outputs in one job, worker benchmark (migrations 025 and 026).** Rebuild every worker image (`docs/UPGRADE.md`); jobs that need the new agent features (`audio_add`, `two_outputs`, `benchmark`) only go to a worker that has them.
  - **Rules per conversion profile.** A profile can override compression (on/off, a ceiling per picture size, the safety limits), the Dolby Vision action, GPU use, the quality score, clean names, the audio mode and the extra copy. A rule left blank follows the Options page, so changing a default still reaches every profile that did not override it. New built-in profiles: *Direct play*, *Space saver*, *Archive*. *Move only* never inherits compression or naming.
  - **Compression by bitrate, not by GB.** Ceilings in Mbps of video: 4K 18, 1080p 8, 720p 4, smaller 2 (TV episodes half of the film ceiling). A video is only compressed when it is more than 1.5 times its ceiling, so efficient HEVC is left alone. A GB limit (4K 45, 1080p 15) catches a huge file with an ordinary bitrate. The old GB settings are hidden; saving the Options page switches to the new rule. Dolby Vision 7 and 8 can be converted to 8.1 without re-encoding, left as they are, asked about, or compressed as HDR10.
  - **Audio many players cannot decode.** The default is to add an E-AC-3 5.1 track (AAC stereo for a stereo source) made from the main track, placed first and set as the default, and keep the original behind it, because Jellyfin chooses a track by the default flag and language, not by codec. A profile can instead replace the main track or leave the audio alone. The track costs about 0.6 GB for a two hour film.
  - **Jellyfin naming.** TV files are named `Show S01E01` (set *Naming style* to keep the dash), and each profile has a *Clean names* switch. Files already in the library are offered a rename in place. When a job finishes, SyncHub tells Jellyfin about the exact paths (`/Library/Media/Updated`, using each share's Jellyfin path) and falls back to a library scan if Jellyfin does not take it.
  - **Choose the profile when you scan.** The scan form has a profile dropdown, stored on each record and changeable when approving. Changing it needs no new scan. The rules of the profile appear as steps in the Library queue (compress, Dolby Vision, compatible track, extra copy) and put those files in *Format conversion*.
  - **Options.** The Versions settings moved into Options as the defaults for every profile; the Versions tab shows a summary. The profile editor has a *Rules for this profile* section.
  - **One job, two outputs.** Approving a Dolby Vision 7 conversion also makes the smaller copy (when the film's profile wants one and it applies) in the same job: one copy-in, the copy made before the film is swapped in, both verified. The copy is its own row on the Versions tab. If only the copy fails, the converted film is kept and the copy is marked failed with a retry. A checkbox on the row leaves the copy out.
  - **Worker benchmark.** *Run benchmark* on a worker (Workers tab, Machines) times each working encoder on a 30 second clip, scores it with VMAF and shows *Last benchmark* on that worker. It runs when the worker has no job. On the worker: `synchub_agent.py --benchmark` (optionally `--benchmark-file film.mkv`).
  - **Port 80.** `docker compose -f docker-compose.yml -f docker-compose.port80.yml up -d` makes SyncHub answer on 80 as well as 5001 (`SYNCHUB_EXTRA_PORT`). On Unraid, publish it on another host port because 80 is the Unraid page.

- **Tidier Media page, Sessions page, Remote in the menu.** No migration and no worker change.
  - **Options tab.** The library settings (where files go, size policy, previews, default profile, source delete, Radarr/Sonarr handling) and the conversion profiles moved off the Library tab to a new *Options* tab. The Library tab is now the queue and the scan form.
  - **Jobs is its own tab,** next to Workers. The *Worker Status* pill is gone: each worker's hardware and encoders now sit under the workers list in a *Machines* section.
  - **Approved and queued is separate from Done.** *Done* now means finished: migrated, already in place, another version of a film, or rejected. An approved file waiting for or being worked on by a worker is in the new *Approved and queued* queue, and a failed or stopped job moves to *Needs you*.
  - **Remote sits next to Dashboard,** and on a phone the top bar has a *Remote* button.
  - **Sessions page** (System, Monitor): who is watching what, on which device, how far along, whether it is direct play or transcoding and why, plus what the DVR is recording now and will record in the next 24 hours. It refreshes every 10 seconds and still shows the DVR if Jellyfin cannot be reached.
- **Recordings: full or short, and where an episode came from (migration 024).** Click an episode on a show page to open a plain-text line saying where it came from: a DVR recording in Jellyfin, a file Sonarr downloaded, Sonarr downloading or monitoring it, or *In the Jellyfin library (source unknown)*. For a recording it says *full recording*, *short recording, about N% of the scheduled length* (under 90%) or *length unknown*; SyncHub compares the length Jellyfin reports with the length of the matching timer it saw, and says unknown when either is missing or the match is not clear. A new setting under *Jellyfin DVR*, *A recording counts as In Library* (on by default, so nothing changes), when turned off shows recordings as *Recorded (DVR)*, lets a title that only exists as a recording be requested (the episode list shows Request) and lets Radarr/Sonarr auto-add pick it up. The Jellyfin sync now also saves each item's length. Movie pages do not have the source line yet.
Rebuild every worker image (`docs/UPGRADE.md`): it now contains `dovi_tool` and `mkvmerge`. One new migration (023, a table for the actions below).

- **Versions tab (Media page): smaller extra copies and Dolby Vision 7 to 8.1.** A new tab lists what could be done to films that are already in the library, from the Library scan, and nothing happens until you approve it (all recommended, the ticked rows, or one film; "Not this one" hides a film until you bring it back).
  - **Smaller extra copy.** For films over *For films over (GB)* (default 30) and taller than the copy height (default 1080): a second file saved next to the original as `Film (Year) - 1080p.mkv`, which Jellyfin shows as another version of the same film. HEVC 10-bit at up to 8 Mbps, HDR10 kept, English audio as stereo AAC, English text subtitles. The original is never touched. The height can be changed per film; the settings are on the tab. The Library leaves files named like that alone.
  - **Dolby Vision profile 7 to 8.1.** The dual-layer Blu-ray form almost nothing plays directly. The worker converts the Dolby data to profile 8.1 without re-encoding the picture (minutes, not hours), checks the result, replaces the file in place and keeps the original for the usual retention period (Originals tab). Needs the new worker image.
  - Agent: a profile can limit the picture height (`max_height`), a converted audio track can be mixed down, and the worker reports two new features, `scale` and `dovi`. Jobs that need them only go to a worker that has them.
- **Placeholder episodes no longer count as in the library.** The Jellyfin sync now skips items Jellyfin marks as *Virtual*, the placeholders it can create for aired episodes it has no file for. They made missing episodes show as *In Library* and hid the Request button. After updating, the next Jellyfin sync marks them as no longer reported and those episodes show as missing.
- **Jellyfin as the DVR: groundwork (migration 022).** SyncHub now keeps each Jellyfin item's path and marks the ones inside the recording folders (*Settings > Jellyfin DVR*, default `/DVR`, as Jellyfin spells the path) as recordings; nothing changes how they are treated yet, and the flag fills in at the next Jellyfin sync. Switch on *Read the recording schedule from Jellyfin* to have SyncHub read Jellyfin's timers and series rules every few minutes (it only reads; it never schedules or cancels). The System status page then shows a *Jellyfin DVR* line: recording now, scheduled, series rules, failed or in conflict, the next recording, and how many recordings are in the library. *Tools > Jellyfin library folders* lists libraries that share a folder, sit inside another library's folder or differ only in letter case.
- **Open Jellyfin from the remote.** An *Open Jellyfin* button on the TV remote starts the Jellyfin app on a Google TV or Roku (the app name can be changed with the TV's `jellyfin.app` setting).
- **Dashboard counts reconcile with Jellyfin.** The *In Library* card now says how many of its titles are movies and how many are shows, and admins see a line showing Jellyfin's movie items, the titles they make up here (extra versions of one film count once) and how many are not matched yet.

## 1.4.0

One new migration (021, the watchlist table and a per-person setting). Workers need no change apart from the version number.

**A watchlist of your own.** *Discover > My watchlist* (a new *Watchlist* permission under People) is a list for each person that they can change in SyncHub.
- **Seeded from Letterboxd and Serializd.** Each sync (and the reconcile step) adds the titles on a person's Letterboxd or Serializd watchlist to their list. Existing watchlists are copied in by the migration.
- **Add and remove anything.** Films and shows both, from the list page, the *Watchlist* button on Find & request and New & trending results, or the button on a movie or show page. A removed title goes to *Removed* (with *Put back*) and later syncs do not add it back.
- **Take watched titles off (per person, off by default).** A film counts as watched when its Jellyfin user has played it or it is in their Letterboxd *watched* list; a show when every episode that has aired (specials left out) is played in Jellyfin. Titles taken off can be put back.
- **Separate from requests.** The list never requests, downloads or deletes anything. Auto-add to Radarr/Sonarr and the new-episode and arrival notifications still work from the Letterboxd/Serializd lists and requests exactly as before.

## 1.3.0

Update every worker (`docs/UPGRADE.md`) and rebuild its image: the worker image moves to Debian 13 (with the Intel GPU driver when it can be installed). One new migration (020, a column for the originals a worker holds).

**Conversion batch: GPU encoding, resumable encodes, quality scores, an Originals tab and TV size limits.**
- **GPU encoding.** *Library settings > GPU encoding* lets a plan use a worker's `hevc_nvenc`, `hevc_qsv` or `hevc_vaapi` (new agent setting `video_encoder`, default `auto`; add `agent/examples/docker-compose.gpu.yml` for an Intel GPU). It is off by default, never used for HDR, and falls back to the CPU encoder once if the GPU encode fails or is too big. The size policy uses an average-bitrate encode on a GPU.
- **Chunked, resumable encodes.** Videos over twice `chunk_minutes` (default 10) are encoded in pieces and joined without re-encoding, so a reboot loses at most one piece (`chunk_minutes = 0` turns it off).
- **VMAF quality score.** *Library settings > Quality score*: off, record the score, or hold a job whose mean score is under 93 (95 for 2160p) for review before the original is replaced. The distribution's ffmpeg has no libvmaf, so scores are skipped unless the image is built with `FFMPEG_URL` (a static ffmpeg build with libvmaf; `agent/Dockerfile`).
- **Originals tab** on the Media page: every original the workers keep, with Restore (the converted file is set aside for 7 days, not deleted), Keep longer and Delete now, each queued as a job on the worker that holds the file.
- **TV size policy** has its own switch and is per hour of runtime (`tv_max_gb_per_hour` 4, `tv_target_gb_per_hour` 2.5 by default; replaces `tv_episode_max_gb` and `tv_episode_target_gb`, which were never shown anywhere). A *How many files would this compress?* button counts what the current numbers would do without queuing anything.
- Release notes from the mount-watchdog batch below are part of this release too.
- Also in this release: the watching, Discover and menu changes below (PR #15).

**Watching: honest progress, Continue buttons, and a choice for how a Roku resumes.** No database migration.
- **Opening a title is not watching it.** Jellyfin adds to a title's play count every time it is opened, even for a second (a TV's deep link opens at 0:01). SyncHub counted that as *Watched*, which is how Reno 911! episode 1 read as watched. Now only Jellyfin's own played flag counts, and an open under 15 seconds reads as *Not watched*.
- **Started watching.** The movie and episode states are *Not watched*, *Started watching*, *Watching again* and *Watched*. Jellyfin throws away a place before about 5% of the runtime; the Jellyfin events log (the webhook) still has it, so SyncHub reads it back: "Started watching, 2:00 of 1:58:00", with Resume. A last event at 90% or more reads as finished without waiting for Jellyfin.
- **Webhook that only sends progress.** Playback progress events now also refresh a person's watch record (at most every 90 seconds per title). Ticking *Playback Stop* and *User Data Saved* in the Jellyfin webhook plugin is still better.
- **Start over, and Continue.** A title you are part-way through shows **Resume at 12:30** and a **Start over** button. A show's button says **Continue S2E4** (or **Start S1E1**) and plays that exact episode on a TV, from where you stopped.
- **Continue Watching** row on the dashboard: your unfinished movies and shows, newest first, with a progress bar and one button.
- **How a Roku resumes** (Remote Apps, *When a title is resumed*, per TV). The official Jellyfin Roku app reads only an item id and type from a deep link, so it starts from the beginning. The choices: **save the place in Jellyfin, then open the title** (default; the play steps say whether the app picked it up), **stream it from the place** (exact, but Jellyfin records no progress), **open it and say where to skip to**, and **press Right to skip ahead** (experimental, `resume_key_seconds` per TV, default 10).

**Finding things, and what is new.**
- **Dashboard search** has visible labels (*Find in my library*, *Type*, *Requested or watched by*, *Library status*, *My progress*, *Age rating*, *Released from/to*, *Sort by*), searches the title, year, requesters and age rating, and shows the filters in force as removable chips. The top bar's **Search** is now **Find & request** (it searches TMDB to add a title).
- **Discover** (*New & trending*): Trending Today, Popular Movies, Popular TV Shows and Upcoming Releases from TMDB (kept for three hours), Recently Added from Jellyfin, and Coming Up in Your Library from the Radarr and Sonarr calendars. Each TMDB card shows where the title stands and the usual request buttons; each person's age limit applies.
- **Daily picks** notification (off until a person switches it on under their Notifications): each morning at 08:00, the day's trending and upcoming titles.
- **System status** page (System menu) with connections, workers, the queue, jobs waiting for you and disk space. The dashboard keeps one dot ("All systems OK") for people who may read the logs, and its count cards are now In Library, In Progress, Queued and Missing (Partial when there is one).

**A simpler menu.** Dashboard, **Discover**, Remote, Media (Library, Resolution Center; Workers and Storage are tabs of Library), System, Settings. Your name at the right opens *My profile* and *Switch profile*. *TV apps* is now **Remote Apps** and *TV tools* is **Remote Tools**, everywhere.

**A worker recovers from a network outage by itself.** Agent files only; no database migration.
- **`agent/mount-watchdog.sh`**: install it once on a worker PC (`sudo ./agent/mount-watchdog.sh --install`) and a timer checks the shares' marker files every minute. A stale or unmounted share is mounted again from `/etc/fstab`; a worker container that cannot see the shares afterwards is restarted (at most once in ten minutes), and one that failed to start for want of a share is started. It never creates a marker and never touches a share that is mounted but unmarked. Tests: `tests/v2/test_mount_watchdog.py`.
- **Mount options.** `agent/README.md` has a "Surviving a network outage" section: add `x-systemd.automount` and a wait for the network to the shares' `/etc/fstab` lines, so a mount that fails at boot with "Network is unreachable" is tried again on first use. SyncHub's generated lines are unchanged.
- It also documents the bind-mount `:rslave` option and warns against making Docker depend on the mounts.

## 1.2.0

SyncHub and the worker agent now share one version number (agent 0.5.0 becomes 1.2.0, so update every worker: `docs/UPGRADE.md`). From here on both are raised together at each release.

**A file's tracks show what really happens, and a file can be redone.** No database migration.
- **Tracks after a decision.** Once a file is approved or migrated, its Tracks table lists each track as *keep*, *removed* or *dropped* (MKV cannot hold it), using the approved choices and the conversion profile's subtitle rule. Before, every track said *keep* because the page only knew the suggestion of a pending file.
- **Redo with other settings.** On an approved or converted file's page, *Redo with new settings* takes it back to pending (optionally scanning its folder again) so you can pick another profile or other tracks and approve it again. It needs the source: after the source is deleted, only the converted copy is left. A worker never overwrites a file, so for an already converted file you remove the converted copy first and tick the box saying so.

**One page per person, and new-episode alerts.** Everything about a person is now together: People, then *Open*. Database migration 019.
- **A page for each person** (People, *Open*, or *My profile* in the top bar for your own): *Profile* (names, Jellyfin link, and a switch for administrator alerts), *Access* (pages they may open, rating limit, PIN) and *Notifications* (where to send them, what to tell them, new episodes, quiet hours and grouping, and what was sent). The People list now shows each person's PIN state and admin alerts at a glance. Another person's delivery methods hold private keys, so only they can change them; you see a summary.
- **Administrator alerts are chosen on the person**, not in Settings. People who were chosen before keep it.
- **Settings has one Notifications block**: the master switch, the Pushover application token and the optional Apprise address, and how long to keep history. The old Notifications page address redirects to your own page.
- **New-episode alerts.** For shows on your watchlist or that you requested. Later episodes arrive as one notice per show ("S1E2 and S1E3 of Severance are now in the library"); the first episode is still the "title I wanted" notice. Each person chooses *when* (when it reaches the library, when it airs, or both) and *for which shows* (watchlist, requests, or both), and can **mute a single show** with the switch on its page. The airing notice is checked hourly and is sent once per show per day.

**Preview clips before a compression (Library, Settings, *Preview clips before compressing*).** A worker cuts a short window of the film, compresses it with exactly the settings the real job would use, makes the matching unmodified clip and sends both to SyncHub. You watch them side by side, with the numbers, and answer. Database migration 018; the worker agent needs the new `preview` operation, so update every worker (`docs/UPGRADE.md`); a worker without it is simply not given preview jobs.
- **When you are asked.** *Every time* (the default while you learn to trust it), *until I have approved a few like it*, *only when it is close to the edge* (HDR, interlaced, or within a quarter of the quality floor), or *never*. "Like it" means the same resolution class, codec family, HDR type, bit depth and 10 GB size band. Approving without changes counts toward trust; changing the target or rejecting starts that kind over. This applies to new Radarr/Sonarr downloads: a compression waiting for you gets its preview made for you (switchable) and shows a **Watch the preview** button. A downloaded film is not compressed until you answer, even in *Replace when safe* mode, unless the setting is *never*.
- **Any Library file.** A file's page has **Make a preview** when the size rules would compress it. Approving there only records that the size looks right; the Library approval still decides.
- **The clip.** 45 seconds by default (30 to 60), a random stretch away from the first and last tenth, or **Another clip** for the most demanding stretch (found by sampling 16 places for the most video data). Both clips are MP4 with the video and one stereo AAC track; the unmodified one is copied when MP4 can hold it and otherwise re-encoded at high quality (HEVC for HDR so the colours stay). Kept 7 days, then removed; so are the clips of answered previews after a day.
- **The review screen.** Two players that start, pause and seek together, download links for browsers that cannot decode HEVC, the video bitrate before and after, and an estimate of the whole film's size from that window (a busier or calmer part will differ). Buttons: *Looks good*, *Try this target* (a new clip at the size typed), *Another clip*, *Leave the file alone* and *Not good enough*. Typing a different target and pressing *Looks good* compresses at that size for that film only.
- Not done: gating a Library file's own approval on a preview (previews there are on demand), the four-sample calibration, VMAF.

**Size policy for big movies (off by default).** Library, Settings, *Compress movies that are too big*. A movie over the limit (default 30 GB) is re-encoded to HEVC so it ends under the target (default 25 GB). It applies to approved Library files and to Radarr/Sonarr downloads (in *Replace when safe* mode a plain compression runs on its own).
- **Tracks first.** Foreign tracks are removed before anything is re-encoded; if that alone brings the film under the limit, it is not compressed.
- **A ceiling, not a goal.** The encode is constant quality (CRF, default 22) with a bitrate cap set from the target after audio and subtitles, so the result cannot pass the target but may end well under it. The cap is never above 90 % of the source's own video bitrate.
- **Quality floor.** If fitting the target would give fewer bits per pixel than HEVC needs at that resolution (0.05 at 2160p, 0.06 at 1440p, 0.07 at 1080p, 0.09 below), the import waits on the Library page with the numbers; approving accepts the lower quality. Audio that alone leaves no room is blocked.
- **HDR.** HDR10 and HLG are kept (10-bit, colour tags, mastering display and light level read from the file). Dolby Vision profile 7 and 8 become HDR10 and the Dolby layer is lost (a setting can ask first); profile 5 is left alone (a setting can compress it as HDR10, which looks wrong). An HDR picture is never turned into H.264. Interlaced pictures are deinterlaced.
- **Size check.** If the result is still over the limit it is tried once more two quality steps lower, then held for a person.
- Uses the conversion profiles' fields (`video_codec`, `crf`, `preset`, `ten_bit`); a profile you chose that encodes to HEVC keeps its own quality and only gets the cap. The analysis now records bit depth, HDR type, Dolby Vision profile and track bitrates (analysis version 2: the next scan looks at every file again). Database migration 017. Not done: the four-sample calibration, chunked resumable encodes and VMAF checks.

**Conversion and migration module.** Profiles, rename only, a cancel that stays cancelled, deleting sources later, telling Radarr/Sonarr, and the Dashboard stages of a job. Database migration 016; the worker agent is 0.5.0, so update every worker (`docs/UPGRADE.md`).
- **Conversion profiles** (Library, *Conversion profiles*). A profile sets the video (keep it, HEVC or H.264), the quality (CRF) and encoder speed, 10-bit, the audio bitrate and what happens to subtitles: remove other languages or keep every subtitle. Built in: *Standard* (today's behaviour), *Keep all subtitles*, *Move only* (copies the file exactly, nothing inside changes), *HEVC smaller / balanced / high quality* (HEVC 10-bit, CRF 27 / 23 / 20). Make your own on the same page. The default is set under Settings; each file can use another one on its page. A job carries a copy of its profile, so changing a profile later does not change jobs already queued. A job that needs a profile only goes to an agent that supports it, and an HDR video is never re-encoded by a profile (it is refused with the reason).
- **Rename only.** A file on any share can be renamed into the Movies / TV Shows layout *inside its own share*: no copy, nothing in the file changes, and its subtitle and info files (Heat.en.srt, Heat.nfo) follow it. A file already on the destination share at the wrong path is now suggested this instead of a copy next to itself. Choose it on a file's page under *How should it be handled?*. Radarr/Sonarr are always told the new location afterwards (unless set to leave them alone).
- **A cancelled job stays cancelled.** The file shows as cancelled on the Library page with a **Queue again** button; *Queue them now* no longer revives cancelled files and no longer retries failed ones (they have the same button).
- **Delete the source later.** Off by default. Under Settings choose 7, 14 or 30 days: after a verified copy or conversion a worker deletes the source only if the library copy still matches what was verified and the source is the file that was copied. Turning it back to Off stops every pending deletion; any file's source can be kept from its page.
- **Radarr and Sonarr.** Choose what they are told after a migration: nothing, the new location (Radarr's folder is changed without moving files, Sonarr's only when no other episode of the show is left in the old folder), stop monitoring, or stop tracking (Radarr only: Sonarr cannot forget one episode without deleting its file, so TV is unmonitored). And when: right after the copy, or only when the source is deleted. Set each share's Radarr and Sonarr path on the Storage page.
- **Job stages.** Jobs show one set of labels everywhere: Queued, Assigned to a worker, Transferring to worker, Working, Converting, Transferring to library, Completed, Needs you, Failed, Cancelled. The Dashboard shows the same stages for the title being handled (Transferring to Worker, Working, Converting, Transferring to Library, then In Library); a title already in the library shows its stage while it is converted and goes back to In Library without a new arrival notice.
- Agent 0.5.0: `rename` and `delete_source` operations, HEVC/H.264 profile encodes. Not done yet: per-file Jellyfin updates with an "In Library" confirmation (after the first real run).

**One Media page.** Library, Workers and Storage are now tabs of one page (the menu entries and the /library, /workers and /storage addresses still work and open their own tab). On the Workers tab the *More* menu now opens above the table instead of being cut off by it, and the inner Workers/Jobs/Worker Status switch is drawn as pills. Troubleshooting: a worker whose token SyncHub no longer accepts (docs/DEPLOY.md, docs/UPGRADE.md).

**Worker upgrades.** `agent/update-worker.sh --report` prints a worker's current state without changing anything, and `docs/UPGRADE.md` is the step-by-step upgrade guide (SyncHub first, then each worker; report, dry run, update, check, roll back).

**Download pipeline (off by default).** A file Radarr or Sonarr imports can now be checked and, where the rules call for it, replaced in place. Switch it on under Library, Settings, *New Radarr/Sonarr downloads*: *Ask me first* lists each import on the Library page with a **Replace it** button, *Replace when safe* converts files whose plan is plain (tracks removed, lossless remux, English audio confirmed) and still asks about the rest.
- **Flow.** The import webhook (Radarr `Download`, Sonarr `Download` and `ImportComplete`) leaves a row; a worker scans the file's folder (the Library's analysis and track rules), SyncHub decides, and a `download` job converts the file on the worker and swaps the result in under the same base name (an `.avi` becomes `.mkv` beside it, the old file is removed). The file's modified date is kept so Jellyfin's "date added" does not move. Then Radarr/Sonarr is asked to rescan the title and Jellyfin to scan.
- **Originals are kept on the worker** in `work/originals/` for *Keep originals (days)* (default 30; 0 drops the original once the replacement is verified), with a `meta.json` saying where each came from. The worker removes them only after that time. The Workers page shows how many are held.
- **Safe by construction.** The worker checks the file on the share is still the one that was analysed before and again just before the swap; the new file is written as `.synchub-partial`, verified, and renamed in. Nothing is replaced if the file changed.
- **Needs setup.** Each share on the Storage page needs the path Radarr/Sonarr see for it. An import no share covers is listed as blocked with that reason.
- Agent: `replace` conversions, originals folder and sweep. Rebuild the worker (`docker compose up -d --build`). Database migration 015. Not done yet: the size policy for 30 GB+ movies and preview clips (next PRs).

Notifications: each person chooses what they hear about and when.

**Notifications**
- **What to tell me about**: an on/off switch per kind of notification on the Notifications page. Administrator alerts show only for the profiles chosen under Settings, Notifications, *Who gets administrator alerts*.
- **Quiet hours** (per person, with a time zone) and **grouping** (every 15 minutes or hour). Ordinary notices wait for the end of quiet hours or the next group time and are then sent as one message. Urgent ones (worker offline, share not mounted) always come through at once.
- **New notices**: a wanted title reaches the library (a movie, or the first episode of a show; a title above the person's rating limit is never named to them), a job fails or needs a decision (or finishes, off by default), a worker goes offline or comes back, a share stops working or recovers, and a Google TV has not accepted SyncHub's ADB key. Conditions notify once when they change, not on every check, and a first look says nothing. More than 50 titles arriving in one pass is treated as an import and is not announced.

Approved Library files are now processed: approving queues a job, a worker converts the file and brings it into the destination share, and Jellyfin is told.

**Library processing**
- **Approving queues a job.** Approving a file (one by one, in bulk or after testing) creates a `library` job: source share and path, destination share and path (the Movies / TV Shows layout) and the approved plan. The next free worker that has both shares ready takes it; if every worker is busy it waits in the queue. Rejecting or undoing takes a waiting job back; a file that changed on disk withdraws its waiting job along with the approval.
- **Migration queue panel** on the Library page: how many files are in the queue, running, waiting for a decision, failed and completed. Files approved before this release show a **Queue them now** button.
- **Completed means done.** A file's migration status moves to *in progress* when a worker takes it and to *completed* only after the converted file has been copied into the destination share and verified. A failed or held job shows as failed or manual review and follows retries, skips and cancels from the Workers page.
- **Agent `convert` operation**: copies the source in, runs ffmpeg for the approved plan (lossless remux to MKV, H.264 re-encode, audio to AAC, tracks removed, English default), checks the result (video present, planned track counts, duration within 0.5 %, clean decode at the end), then copies it out with the usual verification. The source is never changed.
- **Jellyfin** is asked to scan its libraries each time a file arrives (`POST /Library/Refresh`). Best effort: if Jellyfin is unreachable the file is still in place and Jellyfin finds it on its next scheduled scan.

Worker setup, worker logs and a Worker Status tab.

**Workers**
- **`agent/setup-worker.sh`**: one script that sets up (and later updates) a worker PC. It installs the dependencies, asks SyncHub for the worker's settings and shares, pulls the latest code from GitHub, updates `/etc/fstab` (one marked block, with a backup) and a private SMB credentials file, mounts the shares, writes `.env`, builds and starts the worker, marks the shares and checks it. `--mode native` sets up a PC without Docker; `--dry-run` shows what it would do. The Setup dialog on the Workers page has the command as its first tab. New worker API calls for it: `POST /api/worker/v1/setup/<file>`.
- **Logs button** on the Workers page: fetches the tail of a worker's own log (`worker.jsonl` and its rotated files) into SyncHub, with a level filter, search, copy and download. Worker API: the poll answer carries `worker_log`, and the agent answers with `POST /api/worker/v1/log`.
- **Worker Status tab**: per worker, the CPU (model, cores, threads, instruction sets, use, load), memory, graphics cards, system, ffmpeg and ffprobe, hardware decoders, VMAF, and a table of encoders that says which **work** (a test frame was encoded), which are built into ffmpeg but **failed** (usually no GPU or driver) and which are not tested. The agent also tests SVT-AV1 and the AV1 hardware encoders now.
- Agent 0.4.0. An older agent still works; the new tab says its hardware has not been reported, and the Logs button needs 0.4.0.
- Database migration 013 (worker logs).

## 1.1.1

Where each person is in what they watch, with TVs that pick up from there, and the groundwork for notifications (Pushover). The database upgrades itself on start (migrations 011 and 012) and saves a copy first; going back to an older image afterwards is not supported, so restore a backup if you ever need to (docs/DEPLOY.md, section 6).

**Watch progress and resuming**
- Each profile's Jellyfin watch data (what they have watched, and where they stopped) is copied from Jellyfin: a **Watch history** task (with the Jellyfin sync and in *Run all*) and a re-read of one item right after a playback stop event. Database migration 012.
- Movie and show pages show **Your progress**: status, position and percentage, last watched, how many times; for a show, how many episodes watched, what to continue with and what was watched last. Each episode in a season shows its own status.
- **Watch now** says **Resume** (at 42:10, or S2E4 at 12:30) and a TV picks up where the person using the page left off; the menu has **Start from the beginning**. Before, a title always started from the beginning, a show dropped the position of the episode they were in, and the search dialog's *Resume at* showed the Jellyfin administrator's position instead of the viewer's.
- A deep link (Roku) cannot be moved to a position because the official app accepts no remote commands; the progress box says so instead of claiming it. A direct stream cannot start part-way either (a transcoded one can); both say so.

**Notifications: the foundation** (see docs/DESIGN_NOTIFICATIONS.md; nothing is sent about requests or episodes yet)
- A **Notifications** page and permission: each person adds a Pushover user key (checked with Pushover, which also lists their devices), sends a test, switches a method off or removes it, and sees a history of what was sent. Keys are masked, never sent back to a browser and blanked from the log viewer; a profile without a PIN cannot change them once any profile has one. Profiles that have a saved page list need **Notifications** added on People (guests do not get it).
- Settings, Connections, Notifications: the Pushover application token (with a *Test token* that shows the month's remaining allowance), the master switch, the Apprise address (now for administrator alerts) and how long the history is kept.
- A delivery layer that more methods can be added to as one file each: an outbox that sends from a scheduler job (so `SYNCHUB_SCHEDULER=0` silences it), retries temporary failures, never repeats a refusal, switches off a recipient Pushover says is invalid, and holds Pushover when its monthly allowance is used up or its token is rejected.
- Database migration 011 (delivery methods, events, the outbox and history). The old single Apprise notifier is gone.

## 1.1.0

The whole-house TV remote, parental controls, and a published Docker image.

**TV remote** (Roku, Google TV, Android TV)
- Remote page with now playing (a clock that runs smoothly between updates), D-pad, volume, power and sleep, and quick-launch apps; TV apps picks what each remote shows; TVs adds, edits and removes TVs and finds them on the network; TV tools is the testing page.
- Plays Jellyfin titles: wakes the TV, opens the app and plays, going Home first where the TV needs it (screensaver, a Roku already playing something). A show plays its next episode. A Google TV that is on the player screen gets the old title stopped first, and one that ignores the command gets Home, a reopen and one more try.
- **Watch now** (dashboard, movie, show and episode pages) offers This device or any TV, and a TV opens its Remote page with each step shown. The progress box has a Close button when playback worked and stays open, with Try again, when it did not.
- A **Playing now** strip on the dashboard; TV settings are backed up with the database (`.tv.zip`).

**Pages and menu**
- Menu: Dashboard, Remote, Search, Media, System (Run, Monitor, Admin, TV), Settings. Settings in three tabs; People joins profiles, PINs and permissions; What it's doing now is its own page; Workers and Jobs are tabs.
- Dashboard sorts by **Date Added** and shows it; the System menu no longer opens under the search bar; "Match & update" shows correctly; Clear History on Payloads works with CSRF protection on.

**Ratings and parental controls**
- Movie and show pages show the US age rating and the TMDB audience score.
- A most-mature-rating limit for every profile and for guests, applied to the dashboard, pages, search, requests and the Remote. Unrated titles are hidden from anyone with a limit.
- Guests, and any profile without a PIN, get only the Dashboard and Remote and nothing above PG (both changeable). Nothing is restricted until some profile has a PIN, so first-time setup works.

**Deployment**
- GitHub Actions runs the tests and publishes the image to `ghcr.io/thebumgreg/synchub` (`:latest` and `:1.1.0` from main). An Unraid template makes installing and updating a few clicks in the Docker tab. The image includes `adb`, and its key is kept in `/data/tv`. `SYNCHUB_SCHEDULER=0` starts the app without background jobs, for trying a copy of a live database. The version is shown on every page.
- Database migrations 009 (date added) and 010 (ratings).

## 1.0

Docker deployment (app image, database snapshot and restore tools, CSRF protection), workers and the Library, Radarr/Sonarr/Jellyfin live updates, search and add, profiles with PINs and permissions.
