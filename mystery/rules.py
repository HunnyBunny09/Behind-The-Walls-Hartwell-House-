"""The hidden objects and the deterministic Twenty Questions answer engine.

CODE OWNS FATE: every YES / NO / SOMETIMES / UNSURE comes from the predefined
attribute table below. The AI never sees the hidden object and never decides
an answer — it only voices the answer this module returns.
"""
import re
from dataclasses import dataclass

from mystery.settings import clean_text

MAX_QUESTIONS = 20
HINT_AFTER = 10
TIMER_AFTER = 15
TIMER_SECONDS = 180
FORCED_GUESS_SECONDS = 60
MAX_LINE = 200

YES, NO, SOMETIMES, UNSURE = "YES", "NO", "SOMETIMES", "UNSURE"


class BadMove(Exception):
    pass


# ----------------------------------------------------------------------------
# Hidden objects. `facts` are the canonical descriptions; `clues` are released
# by inspecting the room; `hint` is the Landlady's whisper. None of them name
# the object.
# ----------------------------------------------------------------------------
SECRETS = [
    {
        "id": "telephone", "name": "telephone", "aliases": ["phone", "rotary phone", "telephone set"],
        "facts": [
            "It is an old electronic device with a rotary dial",
            "It connects people who are far apart",
            "It sits on a small table in the foyer",
            "It rings mostly after midnight",
        ],
        "clues": [
            "A cord runs from the side table into the wall, and the wall hums back.",
            "Someone has worn a brass ring of numbers smooth with one finger.",
            "You catch yourself listening for a bell that has not rung yet.",
        ],
        "hint": "It was made so far-away voices could sit beside you. Mine still do, after midnight.",
    },
    {
        "id": "grandfather_clock", "name": "grandfather clock", "aliases": ["clock", "longcase clock", "grandfather"],
        "facts": [
            "It is very tall and stands on the floor",
            "It has a pendulum inside a dark wooden case",
            "It chimes on the hour",
            "It chimes thirteen times some nights",
        ],
        "clues": [
            "Something in the corridor counts, patiently, under its breath.",
            "A long shadow at the end of the hall swings left... then right...",
            "The air smells of dark varnish and oil, like the inside of a cabinet.",
        ],
        "hint": "It is taller than you, it never sits down, and it always knows how late it is.",
    },
    {
        "id": "mirror", "name": "mirror", "aliases": ["looking glass", "looking-glass"],
        "facts": [
            "It hangs on a wall",
            "It is made mostly of glass in a heavy frame",
            "It reflects whatever stands before it",
            "People avoid looking into it at night",
        ],
        "clues": [
            "The wallpaper behind you appears again in front of you.",
            "Cold, smooth and silvered — something here keeps whatever looks at it.",
            "Your own breath fogs a surface that is not a window.",
        ],
        "hint": "It shows you to yourself, dear. It simply does not always give you back.",
    },
    {
        "id": "portrait", "name": "portrait", "aliases": ["painting", "oil painting"],
        "facts": [
            "It hangs on a wall in a gilt frame",
            "It depicts a person who is no longer alive",
            "It is painted, not photographed",
            "No one remembers commissioning it",
        ],
        "clues": [
            "Brushstrokes, cracked like dry riverbeds, hold a stare.",
            "Linseed oil and old varnish; a gilt edge catches the candle.",
            "Someone in this room has not blinked since 1889.",
        ],
        "hint": "Someone sat very still for a very long time so that it could be made. They are still sitting.",
    },
    {
        "id": "music_box", "name": "music box", "aliases": ["musicbox", "musical box"],
        "facts": [
            "It is small enough to hold in two hands",
            "It has a lid that opens",
            "It plays a slow, off-key tune when wound",
            "It has a little metal mechanism inside",
        ],
        "clues": [
            "Three notes play from nowhere, and the fourth never comes.",
            "A tiny comb of metal teeth, and a spring wound by no one.",
            "Velvet lining, and a lid hinged like a mouth.",
        ],
        "hint": "Lift its lid and it sings for you, slowly, until it runs down.",
    },
    {
        "id": "radio", "name": "radio", "aliases": ["wireless", "old radio", "radio set"],
        "facts": [
            "It is an old electronic device with dials and a speaker",
            "It can produce voices and music",
            "It is large and heavy, with a wooden case",
            "Its stations play broadcasts from years ago",
        ],
        "clues": [
            "A warm smell of dust burning on old glass valves.",
            "A dial, a needle, and stations that stopped broadcasting long ago.",
            "Static breathes behind the bookcases, then says a word.",
        ],
        "hint": "It speaks with voices that are not in the room — and some of them are not anywhere anymore.",
    },
    {
        "id": "candle", "name": "candle", "aliases": ["candles", "wax candle", "taper"],
        "facts": [
            "It is made of wax and has a wick",
            "It gives light when it burns",
            "It melts as it burns",
            "It is whole again by morning",
        ],
        "clues": [
            "Something sweet and greasy hangs in the air, like a chapel after the service.",
            "Drips have hardened into pale fingers on the mantel.",
            "Every shadow in the room leans toward one small, steady point.",
        ],
        "hint": "It gives itself away a little more every evening, and still it is whole by morning.",
    },
    {
        "id": "journal", "name": "journal", "aliases": ["diary", "notebook", "logbook"],
        "facts": [
            "It is small enough to hide in a coat pocket",
            "It is bound in leather and full of paper pages",
            "People write in it",
            "The handwriting in it changes halfway through",
        ],
        "clues": [
            "Brittle pages flutter where there is no draught.",
            "Ink stains on the floorboards, and the smell of old leather.",
            "Someone's handwriting changes halfway through a sentence.",
        ],
        "hint": "People pour themselves into it, a line at a time. Ruth poured in a little too much.",
    },
    {
        "id": "key", "name": "key", "aliases": ["keys", "skeleton key", "iron key"],
        "facts": [
            "It is small and made of metal",
            "It is old and rusted",
            "It unlocks something",
            "It is warm to the touch",
        ],
        "clues": [
            "Rust flakes on the floorboards in a narrow, toothed shape.",
            "Something small and heavy is warm under the dust, as though recently held.",
            "Every keyhole in the attic seems to be waiting.",
        ],
        "hint": "It is small, it is cold iron, and it was made to fit something it has never found.",
    },
    {
        "id": "doll", "name": "doll", "aliases": ["porcelain doll", "dolly"],
        "facts": [
            "It has a painted porcelain face",
            "It wears old-fashioned clothes",
            "It is small enough to hold in one arm",
            "Its glass eyes do not quite close",
        ],
        "clues": [
            "Two glass eyes catch the candlelight from somewhere low.",
            "A tiny lace hem pokes out from beneath the bed covers.",
            "The faint smell of old perfume and cold glaze.",
        ],
        "hint": "It has a little painted face, and it has waited a very long time for its girl to come home.",
    },
]

BY_ID = {s["id"]: s for s in SECRETS}

# Which objects can be hidden in which room (one is picked per room per game).
ROOM_SECRETS = {
    "foyer": ["telephone"],
    "hallway": ["grandfather_clock", "mirror"],
    "dining_room": ["portrait"],
    "east_room": ["music_box"],
    "study": ["radio"],
    "drawing_room": ["candle"],
    "attic": ["journal", "key"],
    "bedroom": ["doll"],
}

LODGERS = {
    "doll":              {"name": "Clara Whitlow",  "year": 1911, "fate": "She stayed to keep it company. The doll still waits for her to wake."},
    "mirror":            {"name": "Edmund Voss",    "year": 1923, "fate": "He looked too long. The glass kept what it saw."},
    "music_box":         {"name": "Tilly Marsh",    "year": 1934, "fate": "She wound it every night until it began winding for her."},
    "radio":             {"name": "Walter Pike",    "year": 1947, "fate": "He kept tuning for a voice. It finally answered."},
    "grandfather_clock": {"name": "Agnes Thorne",   "year": 1902, "fate": "She counted the chimes. The thirteenth was hers."},
    "portrait":          {"name": "Lucien Hale",    "year": 1889, "fate": "He sat for it once. He is still sitting."},
    "journal":           {"name": "Ruth Calder",    "year": 1958, "fate": "She wrote until the ink was not her own."},
    "candle":            {"name": "Josiah Penn",    "year": 1917, "fate": "He swore he would not sleep in the dark. He didn't."},
    "telephone":         {"name": "Maribel Ostrow", "year": 1962, "fate": "She called for help. The line only ever rang inside."},
    "key":               {"name": "Thomas Greaves", "year": 1875, "fate": "He found the way out. It is why the house hid the key."},
}


def lodger_for(secret_id: str):
    return LODGERS[secret_id]


# ----------------------------------------------------------------------------
# Attribute table. Order matters: the FIRST attribute whose pattern matches the
# question decides the answer, so specific concepts come before generic ones.
# ----------------------------------------------------------------------------
ATTRIBUTES: list[tuple[str, str]] = [
    ("human_use",   r"\b(humans?|people|persons?|someone|we|you)\b.*\b(use|used|uses|using)\b|\bused (by|for)\b|\buseful\b|\btool\b|\bpurpose\b"),
    ("music",       r"\b(music|musical|tune|tunes|melody|melodies|song|songs|sing|sings|singing|lullaby)\b"),
    ("voice",       r"\b(voice|voices|speak|speaks|talk|talks|talking|words?|whisper|whispers|say|says)\b"),
    ("time",        r"\b(time|hours?|minutes?|tick|ticks|ticking|late|o'clock)\b"),
    ("communicate", r"\b(communicat\w*|calls?|calling|message|messages|contact|connect\w* people|far away|distance)\b"),
    ("reflect",     r"\b(reflect\w*|see (yourself|myself|my face|your face)|shiny)\b"),
    ("write",       r"\b(write|writes|writing|written|read|reading|ink|handwriting|pen|pencil|text|letters)\b"),
    ("mechanical",  r"\b(mechanic\w*|mechanism|gears?|springs?|wind|winds|wound|clockwork|crank|moving parts)\b"),
    ("fire",        r"\b(fire|flame|flames|burn|burns|burning|lit|light it|melt|melts|smoke|wick)\b"),
    ("light",       r"\b(lights?|glow|glows|shine|shines|illuminat\w*|bright|dark)\b"),
    ("electric",    r"\b(electric\w*|electronic\w*|plug|plugged|batter(y|ies)|power|powered|wires?|socket|cord)\b"),
    ("metal",       r"\b(metal|metallic|iron|steel|brass|copper|tin|gold|silver|bronze)\b"),
    ("wood",        r"\b(wood|wooden|timber|oak|mahogany|tree)\b"),
    ("glass",       r"\b(glass|glassy)\b"),
    ("porcelain",   r"\b(porcelain|ceramic|china|clay)\b"),
    ("paper",       r"\b(paper|pages?|books?|leather|card)\b"),
    ("wax",         r"\bwax\b"),
    ("fabric",      r"\b(fabric|cloth|cotton|silk|lace|velvet|canvas|clothes|clothing|dress|textile)\b"),
    ("toy",         r"\b(toy|toys|play with|plaything|child|children|kids?|girl|boy)\b"),
    ("wear",        r"\b(wear|wears|wearing|worn|jewel\w*|accessory)\b"),
    ("eat",         r"\b(eat|eats|edible|food|drink|kitchen|cook\w*|taste)\b"),
    ("liquid",      r"\b(liquid|water|wet|fluid)\b"),
    ("alive",       r"\b(alive|living|breathe|breathes|breathing|organism|animal|creature|pet|human being|person)\b"),
    ("natural",     r"\b(plant|plants|flower|natural|grow|grows|organic)\b"),
    ("dangerous",   r"\b(danger\w*|hurt|harm\w*|kill|kills|deadly|weapon|sharp|cut|poison\w*|injur\w*)\b"),
    ("fragile",     r"\b(fragile|break|breaks|breakable|broken|crack|cracked|shatter\w*|delicate|brittle)\b"),
    ("valuable",    r"\b(valuable|expensive|precious|worth|money|costly|rare)\b"),
    ("decor",       r"\b(decor|decoration|decorative|ornament\w*|beautiful|pretty|display)\b"),
    ("numbers",     r"\b(numbers?|numerals?|digits?|dial|dials)\b"),
    ("unlock",      r"\b(unlock\w*|lock|locks|locked|door|doors)\b"),
    ("open",        r"\b(open|opens|opened|lid|close|closes|hinge\w*)\b"),
    ("face",        r"\b(face|faces|eyes?|human shape|figure|look like a (person|human))\b"),
    ("image",       r"\b(picture|image|painting|painted|photo\w*|art|artwork|depict\w*|show a)\b"),
    ("moves",       r"\b(move|moves|moving|walk|walks|motion|spin|spins|swing|swings|pendulum)\b"),
    ("wall",        r"\b(wall|walls|hang|hangs|hanging|hung|mounted)\b"),
    ("floor",       r"\b(floor|ground|stand|stands|standing)\b"),
    ("table",       r"\b(table|tables|shelf|shelves|desk|surface|mantel)\b"),
    ("furniture",   r"\b(furniture)\b"),
    ("small",       r"\b(small\w*|little|tiny|hand|hands|pocket|carry|portable|fit in|handheld|pick (it )?up|lift)\b"),
    ("big",         r"\b(big\w*|large\w*|huge|tall\w*|heavy|giant|massive)\b"),
    ("old",         r"\b(old|older|antique|ancient|vintage|years|age|aged)\b"),
    ("owner",       r"\b(owner|landlady|hartwell|mrs|her|she|previous|belong\w*|lodgers?|guests?|someone's|connected)\b"),
    ("temperature", r"\b(warm|hot|cold|temperature|heat)\b"),
    ("count",       r"\b(more than one|pair|several|many of them|a set|plural)\b"),
    ("inside_house",r"\b(inside|house|home|indoors|household|building)\b"),
    ("this_room",   r"\b(this room|in here|here|room)\b"),
    ("sound",       r"\b(sound|sounds|noise|noises|noisy|loud|ring|rings|ringing|chime|chimes|hear|heard|quiet|silent)\b"),
]
_COMPILED = [(key, re.compile(pattern)) for key, pattern in ATTRIBUTES]

Y, N, S, U = YES, NO, SOMETIMES, UNSURE
_DEFAULTS = {key: N for key, _ in ATTRIBUTES} | {
    "old": Y, "owner": Y, "inside_house": Y, "this_room": Y, "temperature": U, "human_use": Y,
}
TABLE: dict[str, dict[str, str]] = {
    "telephone": {
        "voice": Y, "communicate": Y, "mechanical": Y, "electric": Y, "metal": Y, "fragile": S,
        "numbers": Y, "table": Y, "small": Y, "sound": Y,
    },
    "grandfather_clock": {
        "music": S, "time": Y, "mechanical": Y, "metal": Y, "wood": Y, "glass": Y, "valuable": Y,
        "decor": Y, "numbers": Y, "open": S, "face": S, "moves": Y, "floor": Y, "furniture": Y,
        "big": Y, "sound": Y,
    },
    "mirror": {
        "reflect": Y, "light": S, "metal": S, "wood": Y, "glass": Y, "dangerous": S, "fragile": Y,
        "valuable": Y, "decor": Y, "face": S, "image": Y, "wall": Y, "floor": S, "furniture": S, "big": Y,
    },
    "portrait": {
        "human_use": S, "metal": S, "wood": Y, "fabric": S, "fragile": S, "valuable": Y, "decor": Y,
        "face": Y, "image": Y, "moves": S, "wall": Y, "big": Y,
    },
    "music_box": {
        "music": Y, "reflect": S, "mechanical": Y, "metal": Y, "wood": Y, "porcelain": S, "fabric": S,
        "toy": S, "fragile": Y, "valuable": S, "decor": Y, "open": Y, "face": S, "moves": Y,
        "table": Y, "small": Y, "sound": Y,
    },
    "radio": {
        "music": Y, "voice": Y, "communicate": S, "light": S, "electric": Y, "metal": Y, "wood": Y,
        "glass": S, "fabric": S, "valuable": S, "numbers": Y, "table": Y, "furniture": S, "big": Y,
        "temperature": S, "sound": Y,
    },
    "candle": {
        "fire": Y, "light": Y, "wax": Y, "fabric": S, "liquid": S, "dangerous": S, "decor": S,
        "moves": S, "table": Y, "small": Y, "old": S, "temperature": Y, "count": Y,
    },
    "journal": {
        "communicate": S, "write": Y, "paper": Y, "fragile": Y, "valuable": S, "numbers": S,
        "open": Y, "table": S, "small": Y,
    },
    "key": {
        "metal": Y, "valuable": Y, "unlock": Y, "open": S, "floor": S, "small": Y, "temperature": Y,
    },
    "doll": {
        "human_use": S, "mechanical": S, "glass": S, "porcelain": Y, "fabric": Y, "toy": Y, "wear": S,
        "fragile": Y, "valuable": S, "decor": S, "face": Y, "moves": S, "table": S, "small": Y,
    },
}

_NEGATED = re.compile(r"\b(it|they)\s+(is\s+|are\s+|does\s+|do\s+)?not\b|\bit\s+isn't\b|\bnot made\b")
_FLIP = {YES: NO, NO: YES, SOMETIMES: SOMETIMES, UNSURE: UNSURE}
_ALL_NAMES = sorted({n.lower() for s in SECRETS for n in [s["name"], *s["aliases"]]}, key=len, reverse=True)


@dataclass(frozen=True)
class Answer:
    answer: str          # YES / NO / SOMETIMES / UNSURE
    attribute: str | None  # None when the question was not understood
    counted: bool        # unrecognised questions do not use up a question


def clean_line(text: str) -> str:
    cleaned = clean_text(text)
    if not 2 <= len(cleaned) <= MAX_LINE or not re.search(r"[A-Za-z]", cleaned):
        raise BadMove(f"Type between 2 and {MAX_LINE} characters.")
    return cleaned


def names_an_object(question: str) -> bool:
    """True when a question names ANY hidden object (blocked for every room, so the
    refusal never leaks which object is the right one)."""
    lowered = question.lower()
    return any(re.search(rf"\b{re.escape(name)}\b", lowered) for name in _ALL_NAMES)


def answer_question(secret_id: str, question: str) -> Answer:
    q = question.lower()
    for key, pattern in _COMPILED:
        if pattern.search(q):
            value = TABLE[secret_id].get(key, _DEFAULTS[key])
            if _NEGATED.search(q):
                value = _FLIP[value]
            return Answer(value, key, True)
    return Answer(UNSURE, None, False)


def normal(text: str) -> str:
    cleaned = " ".join(re.findall(r"[a-z]+", text.lower()))
    cleaned = re.sub(r"^(is it|it is|it's|its)\s+", "", cleaned)
    cleaned = re.sub(r"^(a|an|the)\s+", "", cleaned)
    return cleaned.replace(" ", "")


def is_correct(secret_id: str, guess: str) -> bool:
    secret = BY_ID[secret_id]
    return normal(guess) in {normal(n) for n in [secret["name"], *secret["aliases"]]}


def mentions_any_secret(text: str) -> bool:
    return names_an_object(text)
