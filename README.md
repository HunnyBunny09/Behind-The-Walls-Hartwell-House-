# Hartwell House — The Twenty Questions

You received an invitation to an old boarding house. The door has locked behind you. Mrs. Hartwell died decades
ago, but her house still plays her game. **Eight rooms each hide one object. You get twenty yes-or-no questions per
room to name it.** Your sanity carries from room to room. The lower it falls, the stranger the house becomes. Solve
every room and you may leave through the front door. Lose your mind and you stay for supper, forever.

> Developers: see [DEVELOPING.md](DEVELOPING.md) and [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Install and play

**Download page: [Releases](https://github.com/HunnyBunny09/Behind-The-Walls-Hartwell-House-/releases/latest)**

You do **not** need Python, Node.js, Docker or a terminal. You only need your own **OpenAI API key**.

### 1. Download
From the Releases page, download the file for your computer:

| Your computer | File |
|---|---|
| Windows 10 or 11 (64-bit) | `HartwellHouse-Setup-<version>.exe` |
| Ubuntu 22.04 or newer, Debian 12 or newer (64-bit) | `HartwellHouse-<version>.deb` |

### 2. Run it
- **Windows:** double-click the `.exe`, then click **Next** and **Finish**. Windows may say *"Windows protected your PC"*
  because the installer is not code-signed. Click **More info**, then **Run anyway**.
- **Linux:** double-click the `.deb` and click **Install**. Or, in a terminal:
  `sudo apt install ./HartwellHouse-<version>.deb`

### 3. Open the game
Use **Hartwell House** in the Start menu or on the desktop (Windows), or in your applications menu (Linux). A small
"Hartwell House" window opens and the game opens in your web browser. **Closing that small window stops the game.**

### 4. First time only: settings
A settings window appears before the login page:

![The first-run settings pop-up](docs/setup-popup.png)

1. Paste your **OpenAI API key**. *Where do I get a key?* → <https://platform.openai.com/api-keys>
2. Press **Test key**. When it says the key works, **Save and play** unlocks.
3. **Optional:** add your e-mail address and an **app password** if you want *Forgot password* to work.
   An app password is not your normal e-mail password. In Gmail, go to Google Account → Security →
   2-Step Verification → App passwords. Press **Test email** to receive a test letter.
   If you don't want this, press **Skip email**. The game works fully, but a forgotten password cannot be
   recovered.

You can change these later under **Settings** (top menu, or the in-game pause menu).

### 5. Create an account and play
Register with a username, e-mail and password. You receive a permanent Game ID (for example `SOUL-00001`).
Read the invitation, then step into the Foyer.

---

## How to play

| What you do | How |
|---|---|
| Inspect objects in a room | Click them in the room picture, or use the list of buttons below it. Some cost sanity, some reveal clues or items |
| Ask a yes/no question | Type it and press **Ask**, or click a quick question. The house answers **YES, NO, SOMETIMES** or **UNSURE** |
| Name the hidden object | Switch to **Final guess**, type its name, and press **Guess** |
| Move between rooms | **The House** (map): click an unlocked room |
| Pause, sound, settings | The **Pause** and **Mute** buttons and the volume slider at the top |
| Full screen | **F11** in your browser |
| Keyboard | **Tab** moves between buttons and map rooms, **Enter** or **Space** activates them |

### Rules
- **20 questions per room.** Questions the house cannot understand are answered UNSURE and are **not counted**.
  Questions that name an object ("Is it a clock?") are refused; use **Final guess** for that.
- **Wrong guess:** −3 sanity, −2 points, and it uses one question. After question 20 you **must** guess, and a
  wrong guess then ends your stay.
- **The whisper:** after question 10, the Landlady offers a hint. Listening costs you that room's +5 bonus, and
  your best ending becomes *The Agreement*. Refusing gives +2.
- **The candle:** after question 15, a 3-minute timer starts. When it burns out you lose 3 sanity and have 60
  seconds for one final guess. Pausing freezes it.
- **Sanity** starts at 20 and never resets between rooms. Entering a new room costs 1. Some objects and encounters
  cost or restore sanity. At 0, the house keeps you.
- **Rooms unlock** as you solve them: Foyer → Hallway & Dining Room → Study, Drawing Room & Attic → Bedroom &
  East Room. Solve all eight, then approach the **front door**. A certain key and a certain chest make leaving
  easier.
- **Score:**
  - +10 for each object you name;
  - +1 for every 2 unused questions;
  - +5 for solving a room without the whisper;
  - +3 for solving a room without a wrong guess;
  - +2 for each new clue or item;
  - +20 for escaping, +10 more with the Hartwell Lease, and +1 per remaining sanity point.
- **Endings:** The Front Door, The Agreement, Cracked, The Long Stay and The Impatient One. Your exit certificate
  shows which one you earned.

## What it costs you
The game uses **your** OpenAI key, so OpenAI charges **your** account. In our test with `gpt-6-luna` (20 games,
see [submission/cost_report.md](submission/cost_report.md)), one room of 20 moves cost about **$0.0005**. A complete
8-room stay costs about **$0.004**. Only the Landlady's spoken lines use the AI. The answers, the hints and your
score are decided by the game itself, so a missing or rejected key never breaks the game: she simply uses written
lines instead.

## Where your data lives
Your accounts, saved games, leaderboard and settings (including your key) stay **on your computer**, outside the
install folder:

- **Windows:** `%APPDATA%\HartwellHouse\` (paste this into File Explorer's address bar)
- **Linux:** `~/.config/hartwell-house/` (only your user account can read the settings file)

Updating the game keeps this data.

## Uninstall
- **Windows:** Settings → Apps → *Hartwell House* → Uninstall. You will be asked **"Also remove my data?"**; the
  default is **No**.
- **Linux:** remove *Hartwell House* in the App Center, or run `sudo apt remove hartwell-house`. Your data is kept.
  To delete it too, run `rm -rf ~/.config/hartwell-house`.

## Troubleshooting
| Problem | What to do |
|---|---|
| The page does not open | Look at the small Hartwell House window: it shows the address, such as `http://127.0.0.1:8401`. Click **Open the game**, or type that address into your browser |
| "Key rejected" or "no credit" | Open **Settings**, paste a working key, and press **Test key**. Check your credit at platform.openai.com |
| Port in use | Nothing to do: the game picks a free port automatically and shows it in the small window |
| I want to change my key or e-mail | **Settings** in the top menu or the pause menu |
| Forgot password says reset is off | Add an e-mail and app password in **Settings** |
| Windows blocks the installer | Click **More info**, then **Run anyway** |
