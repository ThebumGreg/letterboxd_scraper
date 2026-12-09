"""The Elf on the Shelf morning screen (plans/elf-morning-welcome-plan.md): a full-screen elf scene that the TV page shows during the season.
Everything is worked out here from the date and the settings; the page draws it. Nothing is loaded from the internet."""
import logging
import secrets
from datetime import date, datetime, timedelta

from synchub import db, settings
from synchub.dashboard import config

logger = logging.getLogger(__name__)

# (for the little ones, for the big kids). One pair a day from the first morning; the last pair repeats.
NOTES = [
    ("I flew all the way from the North Pole! Can you find me?", "Day one. I've already judged the thermostat."),
    ("I'm so excited to be here! Look high and low!", "Yes, I am a bit judgy. It's the job."),
    ("What do elves eat for breakfast? Jingle bell cereal!", "I'd say 'dad joke', but I'm legally an elf."),
    ("I watched everyone brush their teeth. Great job!", "Teenagers: the bar is 'teeth brushed.' You cleared it."),
    ("Santa says hi! He's checking his list today.", "I report to a man who works one night a year. Think about that."),
    ("Guess what? It's snowing at the North Pole, brrr!", "Cold up there. Wi-Fi's worse."),
    ("I love the smell of cocoa in the morning!", "Nobody tell Santa I tried the marshmallows."),
    ("Today I'm going to listen for the reindeer!", "Rudolph sends his regards. Dasher is a diva."),
    ("Be kind to somebody today and I'll tell Santa!", "Small kindness, big points. I keep score."),
    ("Did you know elves can count to a thousand?", "I counted the presents. Not saying how many. Maybe."),
    ("Wiggle your toes if you're ready for Christmas!", "Wiggle your toes if you still have homework."),
    ("My hat jingles when I'm happy. Jingle jingle!", "Jingle. That's all the energy I have."),
    ("I saw someone help with the dishes. Santa knows!", "I saw someone NOT help with the dishes. Santa knows."),
    ("Why did the elf go to school? To learn his elf-abet!", "I workshop these. The workshop is tough."),
    ("Look at all the lights! My favorites are the blue ones.", "I've seen that one string that never works. We all have."),
    ("The reindeer are practicing for the big night!", "Flight plan: rooftops, chimneys, one very large cookie."),
    ("Snowflakes are every elf's favorite dance partners!", "Elf fact: I am legally allowed to nap on the job."),
    ("I'm writing Santa a letter about how good you've been!", "Be good. Or at least be quiet about it."),
    ("Only a few more sleeps until Santa comes!", "Final stretch. Hydrate and find your wrapping paper."),
    ("Cookies for Santa and carrots for the reindeer!", "The cookie quality control team is, apparently, me."),
    ("I can hear sleigh bells. Can you?", "Sleigh bells or Dad's phone? It's a coin flip."),
    ("The North Pole is getting ready. Wrapping, wrapping!", "Wrapping paper count: over 9000. Tape count: zero."),
    ("It's almost time. I'm so excited I could jingle!", "Tomorrow is the big one. Try to look surprised."),
    ("Tonight is Christmas Eve! Santa is coming!", "Last night on the clock. I'll miss you. A little."),
]


# Tonight's hiding ideas for the parents: (idea, effort 1 = a minute, 2 = a few minutes, 3 = a bit of setup). One a night from the season's first morning; the parent page can pick another.
IDEAS = [
    ("Sitting in the fruit bowl with a banana for a hat", 1), ("In the fridge, hugging the milk", 1), ("On top of the cereal boxes, holding a spoon", 1),
    ("Reading a bedtime story to the stuffed animals", 1), ("Hanging from the Christmas tree like an ornament", 1), ("Sitting in a mug with a candy cane", 1),
    ("Peeking out of the shoe basket by the door", 1), ("Wrapped in toilet paper like a mummy (leave the roll beside him)", 2), ("Sliding down the stair railing with a tissue parachute", 2),
    ("Playing cards with a teddy bear, cards fanned out", 2), ("Taking a snow bath in a bowl of marshmallows", 2), ("Fishing in the sink with a candy-cane rod and gummy fish", 2),
    ("Holding a sign that says 'Good morning!' on the bathroom mirror", 1), ("Camping in a sock with a flashlight", 2), ("Building a fort out of blocks or Legos", 2),
    ("Drawing a face on the mirror with a dry-erase marker", 2), ("Sitting on the TV remote with a 'Santa is watching' note", 1), ("Dangling from the curtain rod on a ribbon", 1),
    ("Tucked into the egg tray in the fridge, nest of eggs and all", 1), ("Writing a letter to Santa at a tiny desk made from a book", 2), ("Zip-lining across the kitchen on a string of yarn", 3),
    ("Having a tea party with the dolls and cups", 2), ("A cotton-ball snowball fight with the stuffed animals", 3), ("Hiding on the bookshelf between two books", 1),
    ("Napping in the pet's bed (or on the couch cushion where the pet sits)", 1), ("Sitting at the computer keyboard, 'typing' a letter to the North Pole", 1), ("Floating in a bowl of water on a paper boat", 2),
    ("Tucked into the laundry basket, wearing a sock as a sleeping bag", 1), ("Standing at the front door, watching for Santa", 1), ("Guarding a pile of wrapped presents", 2),
    ("Climbing the bookcase with candy-cane ice axes", 3), ("In the cookie jar, caught red-handed with a cookie", 1),
]
SCENES = {
    "hiding": "Hiding: can you find me?",
    "reindeer": "The reindeer were here",
    "santa": "Santa is coming",
    "northpole": "At the North Pole",
    "resting": "Resting today",
}
# What each scene says: (title, little-kid note, big-kid line). {n} is the elf's name. "hiding" uses the day's note from NOTES instead.
SCENE_TEXT = {
    "reindeer": ("The reindeer were here last night!", "Look for glitter, hoof prints and sleigh bells! What did they leave?", "Rudolph claims he didn't touch anything. Rudolph is lying."),
    "northpole": ("{n} flew to the North Pole!", "He is telling Santa who has been kind. He'll be back tomorrow!", "Business trip. He'll want a frequent flyer card."),
    "resting": ("{n} is resting today", "He flew a long way last night and he is too sleepy to move. Zzz...", "Even elves have off days. Don't wake him."),
}


def _day(value, fallback):
    try:
        return date.fromisoformat((value or "").strip())
    except ValueError:
        return fallback


def season(today):
    """(start, end) of the season. After the end date there is one more morning, Christmas morning, if the end is Dec 24."""
    start = _day(settings.get("dash_elf_start"), date(today.year, 12, 1))
    end = _day(settings.get("dash_elf_end"), date(today.year, 12, 24))
    return start, end


def active(today):
    """True while the elf screen is on: the switch is on and the date is in the season (plus Christmas morning after Dec 24)."""
    if settings.get("dash_elf_on") != "1":
        return False
    start, end = season(today)
    return start <= today <= end + timedelta(days=1)


def name():
    return (settings.get("dash_elf_name") or "").strip() or "Billy Bob"


def sleeps(today):
    """Nights until Christmas morning (0 on Christmas Eve night, i.e. 1 sleep on Dec 24)."""
    christmas = date(today.year, 12, 25)
    return max(0, (christmas - today).days)


def token():
    """The long random part of the parents' page address (/dash/elf/<token>); made the first time it is needed. Not the TV page's token."""
    value = settings.get("dash_elf_token")
    if not value:
        value = secrets.token_urlsafe(18)
        settings.set_value("dash_elf_token", value)
    return value


def _stamp(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def applies_on(stamp):
    """The morning a parent's change is for: one made before noon is for that day's screen, one made later is for tomorrow's."""
    when = _stamp(stamp)
    if not when:
        return None
    return when.date() + timedelta(days=1 if when.hour >= 12 else 0)


def parent(today):
    """What the parents set on their page for this morning: {"scene", "clue", "message"}. A change is only for the one morning it was made for, so yesterday's clue never shows twice."""
    scene = settings.get("dash_elf_scene")
    if applies_on(settings.get("dash_elf_set_at")) != today:
        return {"scene": "hiding", "clue": "", "message": ""}
    return {"scene": scene if scene in SCENES else "hiding", "clue": (settings.get("dash_elf_clue") or "").strip(), "message": (settings.get("dash_elf_msg") or "").strip()}


def save_parent(scene, clue, message, now=None):
    """Stores what the parents typed for the next screen. Returns an error message, or "" when it was saved."""
    from settings_validation import validate_setting
    now = now or config.now()
    if scene not in SCENES:
        return "Choose one of the scenes."
    clean = {}
    for key, value in (("dash_elf_clue", clue), ("dash_elf_msg", message)):
        ok, result = validate_setting(key, value or "")
        if not ok:
            return result
        clean[key] = result
    settings.set_value("dash_elf_scene", scene)
    for key, value in clean.items():
        settings.set_value(key, value)
    settings.set_value("dash_elf_set_at", now.isoformat())
    return ""


def mark_moved(now=None):
    settings.set_value("dash_elf_moved_at", (now or config.now()).isoformat())


def moved_for(today):
    """True when the elf was moved for this morning: the button was pressed since noon yesterday, or the parents set something for today."""
    if applies_on(settings.get("dash_elf_set_at")) == today:
        return True
    when = _stamp(settings.get("dash_elf_moved_at"))
    return bool(when) and when >= datetime.combine(today - timedelta(days=1), datetime.min.time(), tzinfo=when.tzinfo).replace(hour=12)


def idea_skip(day):
    value = settings.get("dash_elf_idea_skip") or ""
    when, _, count = value.partition(":")
    return int(count) if when == day.isoformat() and count.isdigit() else 0


def idea_for(day):
    """(idea, effort) for the morning of `day`: the same one all evening, one after another through the season, shifted by "Another idea" presses."""
    start, _ = season(day)
    return IDEAS[((day - start).days + idea_skip(day)) % len(IDEAS)]


def another_idea(day):
    settings.set_value("dash_elf_idea_skip", f"{day.isoformat()}:{idea_skip(day) + 1}")


def effort_words(effort):
    return {1: "a one-minute job", 2: "a few minutes", 3: "needs a little setup"}.get(effort, "")


def page(now, people=(), force=False):
    """What the TV page draws for the elf, or None outside the season. `force` is the preview (?elf=1 on the page)."""
    today = now.date()
    if not (force or active(today)):
        return None
    start, end = season(today)
    elf = name()
    n = sleeps(today)
    christmas = today.month == 12 and today.day == 25
    first = today == start
    index = min(max((today - start).days, 0), len(NOTES) - 1)
    little, big = NOTES[index]
    mine = {"scene": "hiding", "clue": "", "message": ""} if christmas else parent(today)
    scene = mine["scene"]
    if christmas:
        title, little, big = "Merry Christmas!", f"{elf} flew home to the North Pole. See you next year!", "Mission accomplished. Go open things."
        sleeps_text = "Santa came!"
    elif today.month == 12 and today.day == 24:
        title = f"Christmas Eve! {elf} says goodnight."
        sleeps_text = "Santa comes tonight!"
    elif scene == "santa":
        title = "Santa is coming!"
        sleeps_text = "Santa comes tonight!" if n <= 1 else f"{n} more sleeps until Santa!"
        little, big = f"{elf} is helping Santa get ready. Be kind and listen for sleigh bells!", "The list is final. The cookies are not."
    elif scene in SCENE_TEXT:
        title, little, big = (t.replace("{n}", elf) for t in SCENE_TEXT[scene])
        sleeps_text = "1 sleep until Christmas" if n == 1 else f"{n} sleeps until Christmas"
    else:
        title = f"{elf} has arrived!" if first else f"Good morning! {elf} is back!"
        sleeps_text = "1 sleep until Christmas" if n == 1 else f"{n} sleeps until Christmas"
    kids = [p["name"] for p in people if p.get("kind") == "school"] if isinstance(people, (list, tuple)) else []
    greet = f"Good morning, {config_join(kids)}!" if kids and not christmas else ""
    weekend = today.weekday() >= 5
    dash, show = config.number("dash_elf_dash_seconds", 180, 0, 3600), config.number("dash_elf_seconds", 120, 20, 3600)
    return {"name": elf, "title": title, "greet": greet, "note": little, "big": big, "sleeps": sleeps_text, "message": mine["message"], "scene": scene if not christmas else "christmas",
            "clue": mine["clue"], "calm": settings.get("dash_elf_calm") == "1", "first": first, "christmas": christmas,
            "loop": None if (weekend or not dash) else [dash, show]}


def config_join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def weekend_window():
    """(start, end) in minutes after midnight for the elf screen on Saturday and Sunday in the season; the parents can change it on their page."""
    return config.minutes(settings.get("dash_elf_wk_start"), 450), config.minutes(settings.get("dash_elf_wk_end"), 570)


# ------------------------------------------------------------------ the 9 pm idea and the 6 am "he has not moved" push
def _link():
    base = (settings.get("public_url") or settings.get("synchub_url") or "").rstrip("/")
    return f"{base}/dash/elf/{token()}" if base else None


def _send(code, day, payload):
    """One notification per person who switched the event on (Settings, My profile, Notifications), once a day: the dedupe key stops repeats."""
    from synchub.notifications import emit, store
    queued = 0
    with db.connection() as conn:
        for row in [dict(r) for r in conn.execute("SELECT id FROM profile WHERE is_active = 1")]:
            if store.wants(conn, row["id"], code):
                queued += len(emit.notify(conn, code, f"{code}:{day.isoformat()}:profile:{row['id']}", payload, profile_ids=[row["id"]]))
    return queued


def tick(now=None):
    """The minute job: from the idea time (default 21:00) the evening before a morning of the season, and from the rescue time (default 06:00) on a season morning
    when the elf has not been moved. Each runs inside a half hour window, so a restart does not miss it, and goes out once a day."""
    now = now or config.now()
    today = now.date()
    if settings.get("dash_elf_on") != "1":
        return 0
    minute = now.hour * 60 + now.minute
    start, end = season(today)
    sent = 0
    idea_at = config.minutes(settings.get("dash_elf_idea_time"), 1260)
    tomorrow = today + timedelta(days=1)
    if idea_at is not None and idea_at <= minute < idea_at + 30 and start <= tomorrow <= end:
        text, effort = idea_for(tomorrow)
        sent += _send("elf_idea", tomorrow, {"name": name(), "idea": text, "effort": effort_words(effort), "url": _link()})
    rescue_at = config.minutes(settings.get("dash_elf_rescue_time"), 360)
    if rescue_at is not None and rescue_at <= minute < rescue_at + 30 and start <= today <= end and not moved_for(today):
        sent += _send("elf_rescue", today, {"name": name(), "url": _link()})
    return sent
