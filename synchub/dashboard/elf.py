"""The Elf on the Shelf morning screen (plans/elf-morning-welcome-plan.md): a full-screen elf scene that the TV page shows during the season.
Everything is worked out here from the date and the settings; the page draws it. Nothing is loaded from the internet."""
from datetime import date, datetime, timedelta

from synchub import settings
from synchub.dashboard import config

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
    if christmas:
        title, little, big = "Merry Christmas!", f"{elf} flew home to the North Pole. See you next year!", "Mission accomplished. Go open things."
        sleeps_text = "Santa came!"
    elif today.month == 12 and today.day == 24:
        title = f"Christmas Eve! {elf} says goodnight."
        sleeps_text = "Santa comes tonight!"
    else:
        title = f"{elf} has arrived!" if first else f"Good morning! {elf} is back!"
        sleeps_text = "1 sleep until Christmas" if n == 1 else f"{n} sleeps until Christmas"
    kids = [p["name"] for p in people if p.get("kind") == "school"] if isinstance(people, (list, tuple)) else []
    greet = f"Good morning, {config_join(kids)}!" if kids and not christmas else ""
    weekend = today.weekday() >= 5
    dash, show = config.number("dash_elf_dash_seconds", 180, 0, 3600), config.number("dash_elf_seconds", 120, 20, 3600)
    return {"name": elf, "title": title, "greet": greet, "note": little, "big": big, "sleeps": sleeps_text, "message": (settings.get("dash_elf_msg") or "").strip(),
            "clue": (settings.get("dash_elf_clue") or "").strip(), "calm": settings.get("dash_elf_calm") == "1", "first": first, "christmas": christmas,
            "loop": None if (weekend or not dash) else [dash, show]}


def config_join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
