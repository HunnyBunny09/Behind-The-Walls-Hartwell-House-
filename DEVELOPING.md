# Developing Hartwell House

Players use the installer (see [README.md](README.md)). This file is for people who change the code.

## Getting the code

- **Collaborator:** the owner adds you under *Settings → Collaborators*. Accept the e-mail invitation, then run
  `git clone https://github.com/HunnyBunny09/Behind-The-Walls-Hartwell-House-.git`
- **Outside contributor:** *Fork* the repository on GitHub, clone your fork, and open a pull request to the original.

## Run it from source

You need **Python 3.12** and **Node.js 22 LTS** (20 or newer works). Docker is not needed: the database is an
embedded SQLite file. Work inside the project folder; the game needs **two terminal windows**.

1. **Settings.** Copy the template and fill in your key. Never share or commit `.env`.

   | Windows (PowerShell) | Linux |
   |---|---|
   | `Copy-Item .env.example .env` | `cp .env.example .env` |

   Set `OPENAI_API_KEY=` and `OPENAI_MODEL=` (for example `gpt-4o-mini`). To test *Forgot password* without real
   e-mail, set `MAIL_TO_CONSOLE=1`: reset links are then printed in terminal 1.

2. **Install the backend once.**

   | Windows (PowerShell) | Linux |
   |---|---|
   | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |

   (With Anaconda instead: `conda activate <env>`, then `python -m pip install -r requirements.txt` and use
   `python -m …` below.)

3. **Terminal 1: the backend** (API on http://127.0.0.1:8401; the database is created in `twenty/data/`).

   | Windows (PowerShell) | Linux |
   |---|---|
   | `.\.venv\Scripts\python.exe -m twenty.api` | `.venv/bin/python -m twenty.api` |

4. **Terminal 2: the page** (`npm install` only the first time).

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

5. Open **http://localhost:3010**.

**Try the installed layout without building an installer:** run `npm run generate` in `frontend/`, then start
terminal 1 again. FastAPI now also serves the built page at http://127.0.0.1:8401. Alternatively, run
`python -m twenty.launcher`, which is exactly what the desktop shortcut starts.

## Tests

| Windows (PowerShell) | Linux |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |

The tests use a **stand-in model**, so they cost nothing and make no OpenAI calls. They use a temporary database
and a temporary settings folder, so your own game data is never touched. **All tests must pass before you open a
pull request.** GitHub Actions runs them again before every installer build.

## Cost and speed report

```powershell
.\.venv\Scripts\python.exe -m twenty.report --runs 20
```

Set `OPENAI_PRICE_INPUT_PER_M` and `OPENAI_PRICE_OUTPUT_PER_M` in `.env` first (US dollars per million tokens). The
report plays scripted room investigations against the real model, using a throw-away database, and saves the
results in `reports/` (ignored by git). Copy the final run into `submission/` as `cost_report.md` and
`cost_report.csv`. The report is a developer tool; it is not part of the installer.

## Build the installers

Each installer is built **on its own operating system**, because PyInstaller does not cross-compile.

**Automatically (recommended).** Push a version tag. `.github/workflows/release.yml` runs the tests, builds on a
Windows runner and an Ubuntu 22.04 runner, and attaches both files to a GitHub Release:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

Watch the build under the **Actions** tab. The files then appear under **Releases**.

**By hand.**

| Windows (PowerShell, needs Inno Setup 6) | Linux (Ubuntu 22.04) |
|---|---|
| `.\installer\build_windows.ps1 -Version 1.0.0` | `bash installer/build_linux.sh 1.0.0` |
| → `dist\HartwellHouse-Setup-1.0.0.exe` | → `dist/HartwellHouse-1.0.0.deb` |

Each build:
1. runs `nuxt generate`;
2. bundles Python, all libraries, `twenty/` and the built page with PyInstaller (`installer/hartwell.spec`);
3. checks that no `.env` or `settings.json` slipped into the bundle;
4. packs the result with Inno Setup (`installer/windows/hartwell.iss`) or `dpkg-deb` (`installer/linux/`).

The installer contains **no key, no `.env`, no tests, no reports and no database**. Before publishing, test each
file on a clean machine with no Python, Node.js or Docker.

## Working rules

1. Never work on `main`. Create a branch with `git switch -c feature/<short-name>`, make small commits, push the
   branch, and open a pull request.
2. Never commit `.env`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key. Before you push,
   run both checks; each must print nothing:
   ```powershell
   git ls-files | Select-String -Pattern '(^|/)\.env$'
   git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"
   ```
   In cmd.exe, use `git ls-files | findstr /R "\.env$"` instead of the first line.
3. A pull request says what changed and how you checked it. Another team member reviews it before it is merged.
4. A new setting goes into `.env.example` with an empty value. The real value stays in your own `.env`, or in the
   player's `settings.json` for the installed game. If the pop-up should be able to change it, also add its name
   to `WRITABLE` in `twenty/settings.py`.

## Where things live

| To change | Edit |
|---|---|
| The hidden objects, their facts, clues and hints; the answer table; the 20-question, hint and timer rules | `twenty/rules.py` |
| Rooms, inspectable objects, items, encounters, scoring and sanity numbers | `twenty/content.py` |
| The game flow (ask, guess, hint, inspect, events, timer, escape, endings) | `twenty/game.py` |
| The Landlady's prompts and scripted fallback lines | `twenty/voice.py` |
| Which model is called, and how calls are timed and counted | `twenty/llm.py`, `twenty/meter.py` |
| Accounts, sessions, password reset, leaderboard | `twenty/accounts.py`, `twenty/leaderboard.py`, `twenty/security.py`, `twenty/mailer.py` |
| Database schema (Game ID trigger, NOCASE uniqueness) | `twenty/db.py`, `twenty/migrations/*.sql` (add a new numbered file; never edit an old one) |
| The first-run settings pop-up and the settings file | `twenty/settings.py`, the `/api/setup` endpoints in `twenty/api.py`, `frontend/app/components/SetupDialog.vue`, `frontend/app/composables/useSetup.ts` |
| A web endpoint | `twenty/api.py`, then allow its path in `frontend/server/api/[...path].ts` and list it in `ARCHITECTURE.md` |
| The desktop launcher (port, browser, window) | `twenty/launcher.py` |
| Map, room scenes, HUD, endings and certificate | `frontend/app/components/HouseMap.vue`, `RoomScene.vue`, `SceneProp.vue`, `GameHud.vue`, `ExitCertificate.vue`; pages in `frontend/app/pages/` |
| Sound | `frontend/app/composables/useHorrorAudio.ts` (synthesised; no audio files) |
| Installer scripts and the release workflow | `installer/`, `.github/workflows/release.yml` |
| Page styles | `frontend/app/assets/css/hartwell.css` |
