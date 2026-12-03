// Shapes returned by the Hartwell House API (twenty/game.py::get_view).
// The browser never computes score, sanity, room access, timers or endings —
// it only renders what the server sends.

export type RoomId =
  | 'foyer'
  | 'hallway'
  | 'dining_room'
  | 'east_room'
  | 'study'
  | 'drawing_room'
  | 'attic'
  | 'bedroom'

export type RoomStatus = 'locked' | 'unlocked' | 'active' | 'completed'
export type GameStatus = 'active' | 'paused' | 'won' | 'lost' | 'abandoned'
export type SanityTier = 'high' | 'medium' | 'low' | 'critical' | 'dead'
export type Answer = 'YES' | 'NO' | 'SOMETIMES' | 'UNSURE' | 'CORRECT' | 'WRONG'
export type EndingId = 'front_door' | 'agreement' | 'cracked' | 'long_stay' | 'impatient'

export interface Player {
  id: number
  game_id: string
  username: string
  email: string
  created_at: string
}

export interface Lodger {
  name: string
  year: number
  fate: string
}

export interface RoomSummary {
  id: RoomId
  name: string
  status: RoomStatus
  is_current: boolean
  questions_used: number
  room_score: number
  answer: string | null
  completed_at: string | null
  unlocks: RoomId[]
}

export interface QuestionRecord {
  id: number
  kind: 'question' | 'guess'
  question: string
  answer: Answer
  counted: boolean
  dialogue: string | null
  created_at: string
}

export interface Inspectable {
  id: string
  label: string
  inspected: boolean
  locked: boolean
  result: string | null
  cost: number | null
}

export interface TimerState {
  active: boolean
  seconds_left: number | null
  expired: boolean
  forced_seconds_left: number | null
}

export interface RoomDetail {
  id: RoomId
  name: string
  description: string
  atmosphere: string
  status: RoomStatus
  questions_used: number
  max_questions: number
  questions_left: number
  wrong_guesses: number
  must_guess: boolean
  room_score: number
  answer: string | null
  lodger: Lodger | null
  history: QuestionRecord[]
  timer: TimerState
  hint: { available: boolean; state: 'accepted' | 'declined' | null; text: string | null; after: number }
  clues: string[]
  inspectables: Inspectable[]
}

export interface InventoryItem {
  id: string
  name: string
  icon: string
  description: string
  room: RoomId
  room_name: string
  discovered_at: string
}

export interface Discovery {
  id: string
  room: RoomId
  text: string
  clue: string | null
  created_at: string
}

export interface PendingEvent {
  id: string
  title: string
  description: string
  sound: string
  choices: { id: string; label: string; subtext: string }[]
}

export interface LogLine {
  id: number
  room: RoomId | null
  who: 'you' | 'host' | 'system'
  text: string
  answer: Answer | null
  created_at: string
}

export interface LastAction {
  type: 'enter' | 'answer' | 'guess' | 'hint' | 'inspect' | 'event' | 'escape'
  [key: string]: unknown
}

export interface GameView {
  id: string
  status: GameStatus
  ending: EndingId | null
  lost_reason: string | null
  final_words: string | null
  player: { username: string; game_id: string }
  sanity: number
  sanity_tier: SanityTier
  score: number
  total_questions: number
  hints_used: number
  wrong_guesses: number
  inspections_used: number
  started_at: string
  finished_at: string | null
  duration_seconds: number
  current_room: RoomId
  rooms_completed: number
  escape_ready: boolean
  rooms: RoomSummary[]
  room: RoomDetail
  inventory: InventoryItem[]
  discoveries: Discovery[]
  pending_event: PendingEvent | null
  log: LogLine[]
  server_time: string
  ai_problem: string | null
  last: LastAction | null
}

export interface HistoryEntry {
  id: string
  status: GameStatus
  ending: EndingId | null
  score: number
  sanity: number
  questions: number
  hints: number
  rooms_completed: number
  started_at: string
  finished_at: string | null
  duration_seconds: number
}

export interface LeaderboardEntry {
  rank: number
  username: string
  game_id: string
  score: number
  total_score: number
  best_score: number
  rooms_completed: number
  is_me: boolean
}

export interface LeaderboardResponse {
  category: 'total' | 'best'
  entries: LeaderboardEntry[]
  me: LeaderboardEntry | null
  me_in_top: boolean
  players_ranked: number
  tie_rule: string
}

export interface Certificate {
  id: string
  username: string
  game_id: string
  status: 'won' | 'lost'
  ending: EndingId
  final_words: string
  score: number
  questions: number
  hints: number
  wrong_guesses: number
  sanity: number
  duration_seconds: number
  rooms_visited: string[]
  rooms_completed: { name: string; answer: string; score: number }[]
  items: string[]
  score_breakdown: { reason: string; points: number; room: string | null }[]
  leaderboard_position: number
  total_runs: number
  lodger: Lodger | null
  finished_at: string
}

export interface ProfileResponse {
  player: Player
  stats: { games_finished: number; total_score: number; best_score: number; escapes: number; rooms_completed: number }
  history: HistoryEntry[]
}

export interface SetupStatus {
  configured: boolean
  key_hint: string | null
  key_source: 'environment' | 'settings' | null
  model: string
  email: string | null
  email_source: 'environment' | 'settings' | null
  reset_enabled: boolean
  problem: string | null
  settings_file: string | null
}
