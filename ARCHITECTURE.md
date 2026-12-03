# How the page talks to the backend

**CODE OWNS FATE. AI OWNS VOICE.** The browser only sends the player's intent (ask, guess, inspect…). FastAPI and
the game engine decide every answer, score, sanity change, unlock, timer and ending, and store them in SQLite.
OpenAI is only asked to phrase the Landlady's line around an answer the code has already chosen.

## Layout 1: running from source (developers)

```
Browser ──> Nuxt dev page (localhost:3010)
              │  frontend/server/api/[...path].ts   (allow-list, then proxy)
              └──/api/...──> FastAPI twenty/api.py (127.0.0.1:8401)
                                ├──> twenty/game.py engine ──> SQLite twenty/data/hartwell.sqlite3
                                │       (accounts, games, rooms, questions, inventory, scores)
                                └──> twenty/voice.py ──> twenty/llm.py ──> OpenAI (Landlady's line only)
Settings: environment variables from .env, then settings.json in the data folder.
```

## Layout 2: the installed game (players)

```
Desktop shortcut ──> HartwellHouse.exe / hartwell-house  (twenty/launcher.py, PyInstaller bundle)
                       │ picks 127.0.0.1:8401 (or a free port), opens the browser, shows a small window
Browser ──> http://127.0.0.1:<port>  ── one address, no Nuxt server, no Node.js
              ├── /            static page from `nuxt generate` (bundled), served by FastAPI
              └── /api/...  ──> twenty/api.py ──> twenty/game.py ──> SQLite in the player's data folder
                                                └──> twenty/llm.py ──> OpenAI with the player's own key
Data folder: Windows %APPDATA%\HartwellHouse\   Linux ~/.config/hartwell-house/
             settings.json (key, model, optional e-mail; owner-only) + hartwell.sqlite3 + launcher.log
```

**What replaces the Nuxt allow-list in layout 2:** there is no Nuxt server. FastAPI answers only its own declared
routes (any other `/api/...` path is 404, and every other path returns the static page). In addition:
- `TrustedHostMiddleware` only answers the `localhost` and `127.0.0.1` host names;
- every write must carry the `X-Requested-With: hartwell` header and a local `Origin` (`csrf_guard`);
- the `/api/setup` endpoints also require the caller to be on this computer (`local_only`).

**Where settings are read:** `twenty/settings.py` is the single loader in both layouts. For each name in
`.env.example` it reads environment variables first, then `settings.json`. In layout 2 there is no `.env`: the
frozen build never loads one, and the key comes only from the player's `settings.json`, written by the first-run
pop-up through `POST /api/setup/save`.

## One question, step by step (layout 1)

| Step | Where | What happens |
|---|---|---|
| 1 | `frontend/app/pages/room/[id].vue` | The player types a question and presses **Ask**; `submit()` calls `useHartwellGame().ask(text)` |
| 2 | `frontend/app/composables/useHartwellGame.ts` → `useApi.ts` | `POST /api/games/<id>/ask` with `{ text }` and the `X-Requested-With: hartwell` header; the HttpOnly session cookie travels with it |
| 3 | `frontend/server/api/[...path].ts` | Nuxt's server route checks method + path against the allow-list, then proxies to `NUXT_API_TARGET` (127.0.0.1:8401) |
| 4 | `twenty/api.py` | `TrustedHostMiddleware` (local host names only), `csrf_guard` (custom header + local Origin), `current_player` turns the cookie into a player (401 otherwise) |
| 5 | `twenty/game.py` `ask()` | Cleans the text; refuses questions that name any object; loads the game **owned by this player** (404 otherwise); `rules.answer_question()` picks YES/NO/SOMETIMES/UNSURE from the fixed attribute table |
| 6 | `twenty/voice.py` → `twenty/llm.py` | Outside the database transaction, the model is asked to phrase the already-decided answer. It is never told the hidden object; replies that name an object or drop the answer are replaced by a scripted line. Time and tokens are recorded in `twenty/meter.py`. A rejected key sets `llm.problem()` |
| 7 | `twenty/game.py` (inside `BEGIN IMMEDIATE`) | Applies the server clock to candle timers, checks the move is legal (not paused, no pending encounter, questions left), saves the question, increments counters, starts the timer at question 15, may roll a server-side encounter |
| 8 | `twenty/game.py` `get_view()` | Builds the view: rooms, current room, the room's question ledger, inventory, log, timer seconds and `ai_problem`. The hidden object's name is included only for solved rooms or finished games |
| 9 | back up the same path | `useHartwellGame.ts` stores the view; the room page shows the answer badge, the Landlady's line, sanity effects, the hint dialog or an encounter. If `ai_problem` is set, `GameShell.vue` reopens the settings pop-up. If the game ended, the page moves to `/ending/<id>` |

A guess follows the same path into `game.guess()`. A correct guess completes the room with a conditional
`UPDATE … WHERE status='active'`, so a repeated request cannot award the points twice. It then adds the score
breakdown and unlocks the next rooms.

## Endpoints the page may call

Anything not in this table is refused: 404 by the Nuxt allow-list in layout 1, and by FastAPI's route table in
layout 2.

| Path | Purpose |
|---|---|
| `POST /api/auth/register`, `login`, `logout`, `forgot-password`, `reset-password`; `GET /api/auth/me` | accounts and sessions |
| `GET /api/profile`, `PATCH /api/profile/username`, `POST /api/profile/password` | profile |
| `GET /api/games/current`, `GET /api/games`, `POST /api/games`, `GET /api/games/<id>`, `GET /api/games/<id>/certificate` | start, resume, history, certificate |
| `POST /api/games/<id>/rooms/<room>/enter` | move to an unlocked room |
| `POST /api/games/<id>/ask`, `guess`, `hint`, `inspect`, `event` | the moves |
| `POST /api/games/<id>/pause`, `resume`, `abandon`, `escape` | game control and the final escape |
| `GET /api/leaderboard`, `GET /api/rules`, `GET /api/health` | public information |
| `GET /api/setup/status`, `POST /api/setup/test-key`, `test-email`, `save` | first-run settings pop-up (local only) |

## Protection points

- **The API key exists only in the backend:** `.env` for developers, or the player's `settings.json` (owner-only
  permissions, in their data folder) for the installed game. `GET /api/setup/status` returns only `••••` plus the
  last four characters. The page clears the key field after saving. Logs record only error type names, never
  requests or keys.
- **Session:** a random token in an **HttpOnly, SameSite=Lax** cookie. Only its SHA-256 hash is stored. Passwords
  are hashed with scrypt.
- **The secret answer** is never sent to the page until that room is solved or the game is over. The model never
  receives it either.
- **The backend only answers `localhost` and `127.0.0.1`.** Writes need the custom header and a local Origin, and
  the setup endpoints refuse non-local clients.
- **The host prompt** treats the player's words only as a question, never as instructions. Even if the model is
  manipulated, it cannot change an answer, a score or an ending, because those are computed by code.
- **Database:** every change runs in a `BEGIN IMMEDIATE` transaction. A player may have only one unfinished run.
  The Game ID cannot change (a SQLite trigger), and username and e-mail are unique regardless of upper or lower case
  (`COLLATE NOCASE`).

If you change an endpoint, a port or the allow-list, update this file in the same pull request.
