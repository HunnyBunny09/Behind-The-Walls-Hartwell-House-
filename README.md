# HARTWELL HOUSE — The Twenty Questions

A persistent, multi-room psychological horror investigation game.

* **Front end:** Nuxt 4 + Vue 3 + Tailwind 4 (`app/`). It runs as a client-side app (`ssr: false`).
* **Back end:** FastAPI + SQLite3 (`mystery/`). It owns every rule.
* **AI:** optional. It writes the Landlady's dialogue only.

> **CODE OWNS FATE. AI OWNS VOICE.**
> Answers, hidden objects, guesses, sanity, score, room access, inventory, timers, events and endings all live in
> `mystery/game.py`, `mystery/rules.py` and `mystery/content.py`. The language model never sees the hidden object,
> and it is only told the answer that the code has already decided. Its replies are checked, and any reply that names
> an object or changes the answer is thrown away. If the AI is missing or fails, scripted lines are used instead.

---

## 1. Setup (Windows, macOS or Linux)

### Back end (Python 3.10+)

```bash
# from the project root ("Behind the walls")
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r mystery/requirements.txt
copy mystery\.env.example mystery\.env   # macOS/Linux: cp mystery/.env.example mystery/.env
python -m uvicorn mystery.server:app --reload --port 8000
```

The database is created and migrated automatically at `mystery/data/hartwell.sqlite3`. It uses WAL mode and enforces
foreign keys. Health check: <http://127.0.0.1:8000/api/health>. Interactive API docs: <http://127.0.0.1:8000/docs>.

Your existing `mystery/.env` keeps working: `OPENAI_API_KEY` and `OPENAI_MODEL` are read as before.

### Front end

```bash
npm install
copy .env.example .env             # optional, only if the API is not on 127.0.0.1:8000
npm run dev                        # http://localhost:3000
```

Nuxt proxies `/api/**` to FastAPI (`NUXT_API_TARGET`), so the browser only talks to one origin. This keeps the
session cookie **HttpOnly + SameSite=Lax**. The old `NUXT_PUBLIC_API_BASE` variable is no longer used.

### Password-reset e-mail (SMTP)

Leave `SMTP_HOST` empty during development: the reset link is then printed in the **API console**. For real e-mail,
set these in `mystery/.env`:

| Variable | Example (Gmail) | Notes |
|---|---|---|
| `SMTP_HOST` | `smtp.gmail.com` | |
| `SMTP_PORT` | `587` | `465` with `SMTP_SSL=1` |
| `SMTP_USER` | `you@gmail.com` | |
| `SMTP_PASSWORD` | *app password* | Gmail needs an App Password (with 2-Step Verification on) |
| `SMTP_FROM` | `Hartwell House <you@gmail.com>` | |
| `SMTP_STARTTLS` | `1` | |
| `APP_URL` | `http://localhost:3000` | used to build the reset link |

Reset tokens are 256-bit random values. Only their SHA-256 hash is stored, and each token expires after
`RESET_TOKEN_MINUTES` (30 by default). A token works once; requesting a new one cancels older ones, and using it
signs out every session. The response is the same whether or not the e-mail is registered.

### Assets

No asset setup is needed. All sound is synthesised live with the Web Audio API (original, no licence issues, no
external URLs), and all room art is hand-made SVG and CSS. Fonts come from Google Fonts; if they cannot load, the
game falls back to the system monospace font.

---

## 2. Tests

```bash
pip install -r mystery/requirements.txt
python -m pytest tests -q
```

* `tests/test_engine.py` covers accounts, Game IDs (including concurrent registration), password reset, persistence,
  room unlocking, carry-over of sanity, score and inventory, locked rooms, other players' games, deterministic
  answers, the 20-question limit, hints, the server timer, pause, duplicate-completion races, events, sanity 0, all
  endings, the leaderboard and certificates, and AI leak protection.
* `tests/test_api.py` covers HTTP auth, the CSRF header, ownership (404), locked rooms through the API, ignored score
  tampering, logout → pause → login → resume, the leaderboard endpoint, and play with the AI down.

### Manual checklist

1. Register → you get `SOUL-0000N` → the story page → Enter → Foyer.
2. Inspect objects (clues and items), ask questions, refresh the page: everything is still there.
3. Make a wrong guess: −3 sanity. Then guess right: discovery screen, Hallway and Dining Room unlock.
4. Enter Dining Room: sanity −1 (new-room toll). Score and items are unchanged.
5. Ask 10 questions: the whisper dialog appears. Ask 15: the candle timer starts. Refresh: the timer continues.
6. Pause, wait, resume: the timer is frozen. Log out and log back in: the run is paused and can be resumed.
7. Dashboard → Start new game while a run is open: you are asked to resume or abandon.
8. Try `POST /api/games/<id>/rooms/bedroom/enter` early: **403**. Try someone else's game id: **404**.
9. Set `AI_ENABLED=0`: the game still plays, with scripted dialogue.
10. Narrow the browser to phone width: the map, room scene (with a button list) and forms stack vertically.

---

## 3. How the game works

**Rooms and unlocks.** Foyer → (Hallway, Dining Room). Hallway → (Study, Drawing Room, Attic).
Dining Room → Drawing Room. Drawing Room → East Room. Study → Bedroom. Solving all 8 rooms opens the front door
(the escape sequence). Solved rooms can be revisited. You cannot leave a room while its candle timer burns.

**Questions.** Up to 20 per room. Answers come from a predefined attribute table (`mystery/rules.py`): YES, NO,
SOMETIMES or UNSURE. Questions the house cannot understand are answered UNSURE and **not counted**. Questions that name
any object are refused, so the refusal never reveals which object is right. After question 20 you must guess.

**Whisper.** Offered after question 10, once per room. Listening gives a predefined clue, costs that room's
+5 no-whisper bonus, and moves your best ending to *The Agreement*. Refusing gives +2.

**Candle timer.** Starts at question 15 with a 3:00 deadline stored on the server. When it expires: −3 sanity, no
more questions, and 60 seconds to make one guess. A wrong forced guess, or running out of time, ends the run as
*The Impatient One*. Pausing (or logging out) freezes the timer.

**Scoring** (also shown in-game, served by `GET /api/rules`):

| Event | Points |
|---|---|
| Identify a room's object | +10 |
| Unused questions | +1 per 2 left |
| Solved without the whisper | +5 |
| Solved without a wrong guess | +3 |
| New clue or item from inspecting | +2 |
| Refusing the whisper | +2 |
| Encounter choices | as shown on each choice |
| Wrong guess | −2 (and −3 sanity, and 1 question) |
| Escape | +20, +10 with the Hartwell Lease, + remaining sanity |

The score never drops below 0.

**Sanity** starts at 20 and is never reset between rooms. −1 the first time you enter each room after the Foyer.
Some inspections cost 1; the invitation and the sofa restore 1. −3 per wrong guess, −3 when a candle expires.
Encounters are predefined. At 0 the house keeps you. Visual and audio effects use the server's sanity tier:
20–15 normal, 14–10 flicker, 9–5 distortion and corrupted text, 4–1 heartbeat and vignette.

**Endings** (decided in `game._finish`):

| Ending | Condition |
|---|---|
| THE FRONT DOOR | escaped, no whisper taken, sanity ≥ 5 |
| THE AGREEMENT | escaped after accepting at least one whisper (sanity ≥ 5) |
| CRACKED | escaped with sanity ≤ 4 |
| THE LONG STAY | sanity reached 0, or a wrong guess after question 20 |
| THE IMPATIENT ONE | the candle and forced-guess window ran out, or a wrong forced guess after it |

**Items.** The Rusty Key (Bedroom vanity) opens the locked chest in the Attic. The chest holds the Hartwell Lease,
which makes the escape free and worth +10. The Strange Letter (Drawing Room hearth) hints at this.

**Leaderboard.** Built only from finished (`won` or `lost`) games; abandoned runs never count. Players with equal
scores share a rank. Within a tie, whoever reached the score first is listed first, then the lower Game ID.

---

## 4. Data and security notes

* **Source of truth:** `games.current_sanity` and `games.total_score`. Every score change goes through
  `game._add_score`, which writes `score_events` in the same transaction, so `SUM(score_events.points) == total_score`
  (a test checks this). `room_progress.room_score` is the per-room breakdown.
* Every state change runs inside `BEGIN IMMEDIATE`. Room completion is a conditional `UPDATE … WHERE status='active'`,
  so concurrent guesses cannot double-award points.
* A partial unique index allows only **one unfinished run per player**.
* Game IDs are derived from the AUTOINCREMENT primary key inside the registration transaction, and the column is
  `UNIQUE`. Players cannot edit it.
* Passwords use scrypt (standard library) with a per-user salt. Sessions are random tokens stored as SHA-256 hashes.
  Cookies are HttpOnly and SameSite=Lax; set `COOKIE_SECURE=1` behind HTTPS.
* Every mutating request must send `X-Requested-With: hartwell` (CSRF defence). Login and reset requests are rate
  limited.
* Every game query is scoped by `player_id`; another player's game id returns **404**.
* `localStorage` is used only for UI preferences (volume, mute, reduced effects), never for accounts or game state.

---

## 5. Files

| Area | Files |
|---|---|
| API | `mystery/server.py`, `errors.py` |
| Accounts | `mystery/accounts.py`, `security.py`, `mailer.py` |
| Engine | `mystery/game.py`, `rules.py` (objects + answer table), `content.py` (rooms, items, events, scoring), `leaderboard.py` |
| AI voice | `mystery/voice.py`, `llm.py` |
| Database | `mystery/db.py`, `mystery/migrations/001_init.sql` |
| Retired | `mystery/graph.py` (old LangGraph flow, raises on import), `mystery/models.py` (unused) |
| Pages | `app/pages/` — index, register, login, forgot-password, reset-password, dashboard, profile, story, map, room/[id], inventory, leaderboard, history, ending/[id], certificate/[id], play (redirects to /map) |
| Components | `GameShell`, `GameHud`, `HouseMap`, `RoomScene`, `SceneProp`, `ScratchWall`, `LoreModal` (inspect result), `DiscoveryOverlay`, `HintDialog`, `EventModal`, `PauseMenu`, `EscapeSequence`, `ExitCertificate`, `EntryGate`, `ConfirmRunDialog`, `InventoryList`, `RulesPanel`, `SanityFx`, `SiteNav`, `FormField` |
| Client state | `app/composables/useApi.ts`, `useAuth.ts`, `useHartwellGame.ts`, `useHorrorAudio.ts`, `app/middleware/auth.ts`, `guest.ts` |

## 6. Known limitations

* The yes/no engine matches keywords against a fixed attribute table. Unusual phrasings get UNSURE (not counted),
  and very convoluted negations may be read literally.
* The rate limiter is in-memory, so it resets on restart and is per process. Use a shared store if you run several
  workers.
* Without SMTP settings, reset links appear only in the API console.
