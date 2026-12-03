-- Hartwell House — initial schema.
--
-- SOURCE OF TRUTH
--   * games.current_sanity is the only authoritative sanity value.
--   * games.total_score is the only authoritative cumulative score. It is
--     changed exclusively by mystery/game.py::_add_score, which writes the
--     matching row to score_events in the same transaction, so
--     SUM(score_events.points) == games.total_score at all times (audit log).
--   * room_progress.room_score is the per-room breakdown of that total.
--   * room_progress.sanity_at_entry / sanity_at_exit are snapshots only.

CREATE TABLE players (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id        TEXT    NOT NULL UNIQUE,                 -- SOUL-00001, derived from id
    username       TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    email          TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash  TEXT    NOT NULL,
    created_at     TEXT    NOT NULL,
    updated_at     TEXT    NOT NULL
);

CREATE TABLE sessions (
    token_hash    TEXT    PRIMARY KEY,
    player_id     INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    remember      INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL,
    expires_at    TEXT    NOT NULL,
    last_seen_at  TEXT    NOT NULL
);
CREATE INDEX idx_sessions_player ON sessions(player_id);

CREATE TABLE password_resets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash  TEXT    NOT NULL UNIQUE,
    player_id   INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    created_at  TEXT    NOT NULL,
    expires_at  TEXT    NOT NULL,
    used        INTEGER NOT NULL DEFAULT 0 CHECK (used IN (0, 1))
);
CREATE INDEX idx_resets_player ON password_resets(player_id);

CREATE TABLE games (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    public_id         TEXT    NOT NULL UNIQUE,              -- opaque id used in URLs
    player_id         INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    status            TEXT    NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active', 'paused', 'won', 'lost', 'abandoned')),
    current_room      TEXT    NOT NULL DEFAULT 'foyer',
    current_sanity    INTEGER NOT NULL DEFAULT 20 CHECK (current_sanity BETWEEN 0 AND 20),
    total_score       INTEGER NOT NULL DEFAULT 0 CHECK (total_score >= 0),
    total_questions   INTEGER NOT NULL DEFAULT 0,
    hint_used         INTEGER NOT NULL DEFAULT 0,           -- number of whispers accepted
    wrong_guesses     INTEGER NOT NULL DEFAULT 0,
    inspections_used  INTEGER NOT NULL DEFAULT 0,
    pending_event     TEXT,                                 -- event id awaiting a choice
    lost_reason       TEXT,                                 -- sanity | questions | timer
    ending            TEXT CHECK (ending IS NULL OR ending IN
                      ('front_door', 'agreement', 'cracked', 'long_stay', 'impatient')),
    final_words       TEXT,
    started_at        TEXT    NOT NULL,
    updated_at        TEXT    NOT NULL,
    active_since      TEXT,                                 -- start of the current un-paused stretch
    paused_at         TEXT,
    finished_at       TEXT,
    duration_seconds  INTEGER NOT NULL DEFAULT 0            -- active play time (pauses excluded)
);
CREATE INDEX idx_games_player ON games(player_id, status);
-- A player may only have ONE unfinished run at a time.
CREATE UNIQUE INDEX uq_games_one_open ON games(player_id) WHERE status IN ('active', 'paused');

CREATE TABLE room_progress (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id          INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id          TEXT    NOT NULL,
    secret_id        TEXT    NOT NULL,
    status           TEXT    NOT NULL CHECK (status IN ('locked', 'unlocked', 'active', 'completed')),
    questions_used   INTEGER NOT NULL DEFAULT 0 CHECK (questions_used BETWEEN 0 AND 20),
    wrong_guesses    INTEGER NOT NULL DEFAULT 0,
    hint_state       TEXT CHECK (hint_state IS NULL OR hint_state IN ('accepted', 'declined')),
    clues_found      INTEGER NOT NULL DEFAULT 0,
    room_score       INTEGER NOT NULL DEFAULT 0,
    sanity_at_entry  INTEGER,
    sanity_at_exit   INTEGER,
    timer_deadline   TEXT,                                  -- set at question 15 (server clock)
    timer_expired    INTEGER NOT NULL DEFAULT 0,
    forced_deadline  TEXT,                                  -- last moment for the forced guess
    entered_at       TEXT,
    completed_at     TEXT,
    UNIQUE (game_id, room_id)
);
CREATE INDEX idx_room_progress_game ON room_progress(game_id);

CREATE TABLE question_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id     TEXT    NOT NULL,
    kind        TEXT    NOT NULL DEFAULT 'question' CHECK (kind IN ('question', 'guess')),
    question    TEXT    NOT NULL,
    answer      TEXT    NOT NULL,                           -- YES/NO/SOMETIMES/UNSURE or CORRECT/WRONG
    counted     INTEGER NOT NULL DEFAULT 1,
    dialogue    TEXT,                                       -- the Landlady's line (AI or scripted)
    created_at  TEXT    NOT NULL
);
CREATE INDEX idx_question_history_game ON question_history(game_id, room_id);

CREATE TABLE inventory (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id        INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    item_id        TEXT    NOT NULL,
    room_id        TEXT    NOT NULL,
    discovered_at  TEXT    NOT NULL,
    UNIQUE (game_id, item_id)
);

CREATE TABLE discoveries (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id       INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id       TEXT    NOT NULL,
    discovery_id  TEXT    NOT NULL,                         -- inspectable object id
    text          TEXT    NOT NULL,
    clue          TEXT,
    created_at    TEXT    NOT NULL,
    UNIQUE (game_id, discovery_id)
);

CREATE TABLE game_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id     TEXT    NOT NULL,
    event_id    TEXT    NOT NULL,
    choice_id   TEXT,                                       -- NULL while the choice is pending
    created_at  TEXT    NOT NULL,
    resolved_at TEXT,
    UNIQUE (game_id, event_id)
);

CREATE TABLE score_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id     TEXT,
    reason      TEXT    NOT NULL,
    points      INTEGER NOT NULL,
    created_at  TEXT    NOT NULL
);
CREATE INDEX idx_score_events_game ON score_events(game_id);

-- Narrative feed shown on the scratch wall (Landlady lines, observations).
CREATE TABLE game_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id     TEXT,
    who         TEXT    NOT NULL CHECK (who IN ('you', 'host', 'system')),
    text        TEXT    NOT NULL,
    answer      TEXT,                                       -- YES/NO/... badge for answer lines
    created_at  TEXT    NOT NULL
);
CREATE INDEX idx_game_log_game ON game_log(game_id);

CREATE INDEX idx_games_finished ON games(status, total_score DESC, finished_at);
