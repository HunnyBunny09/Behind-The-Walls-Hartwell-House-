"""Predefined world content: rooms, inspectable objects, items, events and the
scoring table. Every mechanical consequence (sanity, score, items, unlocks)
lives here — the AI may narrate, but it never decides any of these numbers."""

ROOM_ORDER = ["foyer", "hallway", "dining_room", "east_room", "study", "drawing_room", "attic", "bedroom"]

ROOMS = {
    "foyer": {
        "name": "Foyer",
        "description": "A narrow entrance hall. A coat rack bowed under too many coats, a side table, an old telephone. "
                       "The front door has no handle on this side.",
        "atmosphere": "The front bolt clicks shut by itself.",
    },
    "hallway": {
        "name": "Hallway",
        "description": "A long corridor of peeling rose wallpaper. Stairs climb into darkness; a tall clock "
                       "stands at the far end beside a mirror that faces the wrong way.",
        "atmosphere": "Footsteps pause one step above you.",
    },
    "dining_room": {
        "name": "Dining Room",
        "description": "A table laid for eight guests who never left. Six plates are cracked. One is always clean.",
        "atmosphere": "Seven chairs are pulled out. Only yours is warm.",
    },
    "east_room": {
        "name": "East Room",
        "description": "Dust sheets over furniture shaped like crouching people. A cold draught hums through a "
                       "window that will not close.",
        "atmosphere": "The draught smells of cedarwood and old grease.",
    },
    "study": {
        "name": "Study",
        "description": "Bookshelves to the ceiling, a green desk lamp, and static living between the shelves.",
        "atmosphere": "Paper rustles though no window is open.",
    },
    "drawing_room": {
        "name": "Drawing Room",
        "description": "Velvet chairs arranged for a seance nobody remembers. Every candle is lit. No one lit them.",
        "atmosphere": "Shadows stretch toward the hearth.",
    },
    "attic": {
        "name": "Attic",
        "description": "Rafters, trunks, a locked chest. Something shifts in the dark beyond the single beam of moonlight.",
        "atmosphere": "Dust motes hang motionless in the beam.",
    },
    "bedroom": {
        "name": "Bedroom",
        "description": "A small bed, always freshly made. A wardrobe, a vanity, and a pillow that still holds "
                       "the dent of a small head.",
        "atmosphere": "Someone has turned down the covers for you.",
    },
}

# Solving a room unlocks these destinations (the player then chooses where to go).
UNLOCKS = {
    "foyer": ["hallway", "dining_room"],
    "hallway": ["study", "drawing_room", "attic"],
    "dining_room": ["drawing_room"],
    "drawing_room": ["east_room"],
    "study": ["bedroom"],
    "east_room": [],
    "attic": [],
    "bedroom": [],
}

ITEMS = {
    "old_invitation": {
        "name": "Old Invitation", "icon": "✉",
        "description": "Cream card, black border. 'Mrs. Hartwell requests the pleasure of your company. "
                       "Supper is at eight. You will stay.'",
    },
    "broken_pocket_watch": {
        "name": "Broken Pocket Watch", "icon": "⌚",
        "description": "Its hands stopped at 3:17. When you are not looking, they are at 3:18.",
    },
    "torn_photograph": {
        "name": "Torn Photograph", "icon": "▣",
        "description": "Seven lodgers at the dining table. The eighth chair is torn away — and so is the face.",
    },
    "recording_tape": {
        "name": "Recording Tape", "icon": "◎",
        "description": "A reel of brown tape. The label, in faded ink, carries your Game ID.",
    },
    "strange_letter": {
        "name": "Strange Letter", "icon": "✎",
        "description": "Unsent. 'If you read this, the lease can be broken. The key sleeps where the girl sleeps. "
                       "The chest is under the roof.'",
    },
    "rusty_key": {
        "name": "Rusty Key", "icon": "⚷",
        "description": "Heavy for its size and warm, as if someone had just let go of it. It opens a chest.",
    },
    "hartwell_lease": {
        "name": "The Hartwell Lease", "icon": "§",
        "description": "Every lodger's signature, in ink and then in something darker. Yours is the only line left "
                       "unsigned. Tearing it would end the agreement.",
    },
}

# Inspectable objects. gives: 'clue' releases the next clue of the room's hidden
# object; item: granted once; sanity: applied once; event: triggered once.
INSPECTABLES = {
    "foyer": [
        {"id": "foyer_telephone", "label": "Inspect the old telephone", "sound": "telephone",
         "text": "The receiver is cold. Somewhere inside the line, a woman is humming.", "gives": "clue", "event": "telephone"},
        {"id": "foyer_coat_rack", "label": "Examine the coat rack", "sound": "creak", "sanity": -1,
         "text": "Eleven coats. One is still warm, and it is exactly your size.", "gives": "clue"},
        {"id": "foyer_invitation", "label": "Read the mysterious invitation", "sound": "paper", "sanity": 1,
         "text": "Your name, in her careful hand. For a moment it is almost kind.", "item": "old_invitation"},
        {"id": "foyer_door", "label": "Listen behind the entrance door", "sound": "knock", "sanity": -1,
         "text": "Outside: wind. Inside the wood itself: something breathing slowly, patiently.", "gives": "clue"},
    ],
    "hallway": [
        {"id": "hall_clock_case", "label": "Examine the grandfather clock", "sound": "clock",
         "text": "Wedged behind the pendulum: a pocket watch, stopped.", "item": "broken_pocket_watch"},
        {"id": "hall_mirror", "label": "Inspect the mirror", "sound": "whisper", "sanity": -1,
         "text": "Your reflection is a fraction of a second slower than you.", "gives": "clue"},
        {"id": "hall_footsteps", "label": "Listen to the footsteps upstairs", "sound": "footsteps",
         "text": "Seven steps down. A pause. Seven steps up. Nobody on the stairs.", "gives": "clue"},
        {"id": "hall_molding", "label": "Feel along the cracked wall molding", "sound": "scratch", "sanity": -1,
         "text": "Fingernail grooves, hundreds of them, all at the height of a kneeling adult.", "gives": "clue"},
    ],
    "dining_room": [
        {"id": "dining_portrait", "label": "Examine the portrait", "sound": "creak", "sanity": -1,
         "text": "The face in the oils is smiling now. You are sure it was not before. A photograph is tucked into the frame.",
         "item": "torn_photograph", "event": "portrait"},
        {"id": "dining_table", "label": "Inspect the dining table", "sound": "creak",
         "text": "Eight place cards. Seven names you do not know. The eighth card is blank and still wet.", "gives": "clue"},
        {"id": "dining_chair", "label": "Investigate the empty chair", "sound": "whisper", "sanity": -1,
         "text": "The seat is warm. The napkin is folded into the shape of your initials.", "gives": "clue"},
        {"id": "dining_silver", "label": "Look at the tarnished silverware", "sound": "scratch",
         "text": "Every spoon reflects a different face, and none of them are yours.", "gives": "clue"},
    ],
    "east_room": [
        {"id": "east_shelf", "label": "Inspect the dusty shelf", "sound": "creak",
         "text": "A clean square in the dust where something small has been lifted, and put back.", "gives": "clue"},
        {"id": "east_window", "label": "Examine the draughty window", "sound": "wind",
         "text": "The glass is frosted from the inside. Someone has written HUM in the frost.", "gives": "clue"},
        {"id": "east_sheets", "label": "Lift a dust sheet", "sound": "impact", "sanity": -1,
         "text": "An armchair. For a second, you would have sworn it was a person, crouched and waiting.", "gives": "clue"},
        {"id": "east_scratches", "label": "Read the scratches on the wall", "sound": "scratch", "sanity": -1,
         "text": "'Elias Crowe, 1911. The house has a heartbeat. I counted it. It counted me back.'"},
    ],
    "study": [
        {"id": "study_radio", "label": "Inspect the radio", "sound": "static",
         "text": "Behind the back panel, a reel of tape has been hidden.", "item": "recording_tape", "event": "radio_whisper"},
        {"id": "study_books", "label": "Examine the old books", "sound": "paper",
         "text": "Every spine is blank. Every first page begins: 'Do come in, dear.'", "gives": "clue"},
        {"id": "study_lamp", "label": "Touch the flickering desk lamp", "sound": "flicker", "sanity": -1,
         "text": "The bulb flares, and for one frame the study is full of people standing very still.", "gives": "clue", "event": "light_off"},
        {"id": "study_desk", "label": "Open the desk drawer", "sound": "creak",
         "text": "Pencils sharpened to needles. A list of questions, all crossed out except one.", "gives": "clue"},
    ],
    "drawing_room": [
        {"id": "drawing_candelabra", "label": "Examine the candelabra", "sound": "flame",
         "text": "The flames lean toward you, the way a dog leans toward a stranger's hand.", "gives": "clue"},
        {"id": "drawing_hearth", "label": "Search the cold hearth", "sound": "creak",
         "text": "Among the ashes, an envelope that refused to burn.", "item": "strange_letter"},
        {"id": "drawing_sofa", "label": "Sit on the velvet sofa", "sound": "creak", "sanity": 1,
         "text": "For a moment it is only a soft old sofa, and you are only tired. You breathe."},
        {"id": "drawing_seance", "label": "Inspect the seance table", "sound": "whisper", "sanity": -1,
         "text": "Wax has dripped into letters on the cloth: STAY.", "gives": "clue"},
    ],
    "attic": [
        {"id": "attic_belongings", "label": "Search old belongings", "sound": "creak",
         "text": "Suitcases, still packed. Every luggage tag reads 'Hartwell House — Permanent'.", "gives": "clue"},
        {"id": "attic_chest", "label": "Examine the locked chest", "sound": "creak", "requires": "rusty_key",
         "locked_text": "An iron chest with a rusted lock. It will not open without its key.",
         "text": "The rusty key turns with a sound like a sigh. Inside: the lease. Every lodger signed it.",
         "item": "hartwell_lease"},
        {"id": "attic_journal", "label": "Inspect the mysterious journal", "sound": "paper", "sanity": -1,
         "text": "'She was not always the house. The house was not always hungry.' The rest is scratched out.", "gives": "clue"},
        {"id": "attic_beam", "label": "Step into the moonlight", "sound": "footsteps",
         "text": "Your shadow falls the wrong way across the floorboards.", "gives": "clue"},
    ],
    "bedroom": [
        {"id": "bed_wardrobe", "label": "Open the wardrobe", "sound": "creak", "sanity": -1,
         "text": "Small dresses on small hangers, all pressed, all waiting.", "gives": "clue"},
        {"id": "bed_under", "label": "Look beneath the bed", "sound": "whisper",
         "text": "Dust, and two small handprints pressed into it — from the inside, facing out.", "gives": "clue", "event": "landlady"},
        {"id": "bed_vanity", "label": "Search the vanity", "sound": "paper",
         "text": "Tucked beneath a hairbrush, a heavy key wrapped in a child's ribbon.", "item": "rusty_key"},
        {"id": "bed_pillow", "label": "Touch the dented pillow", "sound": "heartbeat", "sanity": -1,
         "text": "It is still warm.", "gives": "clue"},
    ],
}
INSPECTABLE_BY_ID = {obj["id"]: (room, obj) for room, objs in INSPECTABLES.items() for obj in objs}

# Events. `rooms`: None means any room. Random events are rolled on the server
# after counted questions; each event happens at most once per game.
EVENTS = {
    "knock": {
        "title": "A Knock at the Door", "sound": "knock", "rooms": None, "random": True,
        "description": "Three slow, deliberate raps from the door behind you. Then a fourth, closer.",
        "choices": [
            {"id": "open", "label": "Open it", "subtext": "−1 sanity, +3 score",
             "sanity": -1, "score": 3, "result": "Nothing stands behind the door — only a cold draught that whispers your name, correctly spelled."},
            {"id": "ignore", "label": "Ignore it", "subtext": "No effect",
             "sanity": 0, "score": 0, "result": "You stay very still. The knocking moves into the walls and fades upward."},
        ],
    },
    "light_off": {
        "title": "The Light Dies", "sound": "flicker", "rooms": None, "random": True,
        "description": "Every light in the room goes out at once. Something exhales in the dark.",
        "choices": [
            {"id": "feel_wall", "label": "Feel along the wall", "subtext": "−2 sanity, +4 score",
             "sanity": -2, "score": 4, "result": "Your fingers find tally marks cut into the plaster. Hundreds. The newest is still sharp."},
            {"id": "wait", "label": "Wait for the light", "subtext": "−1 sanity",
             "sanity": -1, "score": 0, "result": "You count to sixty. At fifty-nine, something counts with you. Then the light returns."},
        ],
    },
    "telephone": {
        "title": "The Telephone Rings", "sound": "telephone", "rooms": ["foyer"], "random": True,
        "description": "The old telephone rings. Again. Again. It knows you are standing right beside it.",
        "choices": [
            {"id": "answer", "label": "Answer it", "subtext": "−2 sanity, +5 score",
             "sanity": -2, "score": 5, "result": "Your own voice, very far away, reads out your Game ID and begins to cry."},
            {"id": "let_ring", "label": "Let it ring", "subtext": "−1 sanity",
             "sanity": -1, "score": 0, "result": "It rings forty-one times. You counted. It stops the moment you look away."},
        ],
    },
    "shadow": {
        "title": "A Shadow Passes", "sound": "footsteps", "rooms": None, "random": True,
        "description": "A shadow crosses the far wall with nothing to cast it.",
        "choices": [
            {"id": "follow", "label": "Follow it", "subtext": "−2 sanity, +4 score",
             "sanity": -2, "score": 4, "result": "It stops at a door that is not there, turns, and looks at you without a face."},
            {"id": "hide", "label": "Turn your back", "subtext": "−1 sanity",
             "sanity": -1, "score": 0, "result": "You feel it stand behind you for a long time. Then the room is only a room."},
        ],
    },
    "landlady": {
        "title": "The Landlady Offers Tea", "sound": "whisper", "rooms": None, "random": True,
        "description": "She is simply there, as if she always was, holding a steaming cup. 'You look pale, dear.'",
        "choices": [
            {"id": "accept", "label": "Accept the cup", "subtext": "+2 sanity, −2 score",
             "sanity": 2, "score": -2, "result": "It tastes of copper and roses. You feel steadier. She watches you swallow."},
            {"id": "refuse", "label": "Refuse politely", "subtext": "−1 sanity, +2 score",
             "sanity": -1, "score": 2, "result": "'How ungrateful,' she says, smiling, and pours it slowly onto the floor."},
        ],
    },
    "portrait": {
        "title": "The Portrait Changes", "sound": "impact", "rooms": ["dining_room"], "random": True,
        "description": "The painted face has turned toward you. Its mouth is open now.",
        "choices": [
            {"id": "stare", "label": "Stare back", "subtext": "−2 sanity, +4 score",
             "sanity": -2, "score": 4, "result": "You do not look away. Eventually, it does. Paint flakes from its cheek like a tear."},
            {"id": "cover", "label": "Cover it with a cloth", "subtext": "No effect",
             "sanity": 0, "score": 0, "result": "Under the cloth, something taps twice on the canvas from the inside."},
        ],
    },
    "radio_whisper": {
        "title": "The Radio Whispers", "sound": "static", "rooms": ["study"], "random": True,
        "description": "Between two stations the radio breathes, then reads out your Game ID in a child's voice.",
        "choices": [
            {"id": "turn_up", "label": "Turn it up", "subtext": "−2 sanity, +4 score",
             "sanity": -2, "score": 4, "result": "'...still in the house... still in the house... she lets you think you are winning...'"},
            {"id": "switch_off", "label": "Switch it off", "subtext": "−1 sanity",
             "sanity": -1, "score": 0, "result": "The dial goes dark. The whisper continues, unplugged, for three more words."},
        ],
    },
}

# Scoring rules (also served to the client at GET /api/rules).
SCORE = {
    "identify": 10,          # correct identification of a room's hidden object
    "efficiency_per_2": 1,   # +1 per 2 questions left unused
    "no_hint": 5,            # solved the room without listening to the whisper
    "first_try": 3,          # solved the room without a wrong guess
    "discovery": 2,          # each new clue or item found by inspecting
    "refuse_whisper": 2,     # refusing the Landlady's whisper
    "wrong_guess": -2,       # each wrong guess
    "escape": 20,            # leaving through the front door
    "lease_bonus": 10,       # escaping with the Hartwell Lease
    "sanity_bonus_per_point": 1,  # final sanity on escape
}

SANITY = {
    "start": 20,
    "new_room_toll": -1,     # first time entering a room (except the Foyer)
    "wrong_guess": -3,
    "timer_expired": -3,
    "escape_without_lease": -2,
}

SCORING_RULES_TEXT = [
    "+10 for each hidden object you identify.",
    "+1 for every 2 questions you leave unused in a room.",
    "+5 for solving a room without listening to the Landlady's whisper.",
    "+3 for solving a room without a wrong guess.",
    "+2 for each new clue or item found by inspecting.",
    "+2 for refusing the whisper. Accepting it costs you the +5 bonus and the clean ending.",
    "Encounter choices show their effects before you choose.",
    "−2 score and −3 sanity for each wrong guess (a wrong guess also uses a question).",
    "Escaping: +20, +10 more with the Hartwell Lease, plus 1 point per remaining sanity.",
    "Your score never drops below 0. The server calculates every point.",
]

SANITY_RULES_TEXT = [
    "You start with 20 sanity. It carries over between every room.",
    "−1 the first time you enter each new room after the Foyer.",
    "Some inspections and encounters cost sanity; a few restore it.",
    "−3 for each wrong guess, −3 when a candle timer burns out.",
    "At 0 sanity, the house keeps you.",
]
