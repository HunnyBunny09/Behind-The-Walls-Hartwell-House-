// Client-side view of the game. The server owns every rule: this composable only
// sends the player's intent (ask, guess, inspect...) and renders the returned view.
import type { GameView, LastAction, RoomId } from '~/types/game'

// ----------------------------------------------------------------------------
// Presentation-only data: map geometry and the look of each room.
// ----------------------------------------------------------------------------
export interface RoomLayout { x: number; y: number; w: number; h: number; cx: number; cy: number }

export const ROOM_ORDER: RoomId[] = ['foyer', 'hallway', 'dining_room', 'east_room', 'study', 'drawing_room', 'attic', 'bedroom']

export const ROOM_LAYOUT: Record<RoomId, RoomLayout> = {
  bedroom:      { x: 20,  y: 20,  w: 140, h: 85, cx: 90,  cy: 62 },
  attic:        { x: 180, y: 20,  w: 140, h: 85, cx: 250, cy: 62 },
  east_room:    { x: 340, y: 20,  w: 140, h: 85, cx: 410, cy: 62 },
  study:        { x: 20,  y: 130, w: 140, h: 85, cx: 90,  cy: 172 },
  hallway:      { x: 180, y: 130, w: 140, h: 85, cx: 250, cy: 172 },
  drawing_room: { x: 340, y: 130, w: 140, h: 85, cx: 410, cy: 172 },
  foyer:        { x: 20,  y: 240, w: 140, h: 85, cx: 90,  cy: 282 },
  dining_room:  { x: 340, y: 240, w: 140, h: 85, cx: 410, cy: 282 }
}

export interface RoomLook {
  wall: string        // wallpaper base colour
  floor: string
  glow: string        // light colour
  pattern: 'damask' | 'stripes' | 'panels' | 'bare' | 'books' | 'beams'
  icon: string
}

export const ROOM_LOOK: Record<RoomId, RoomLook> = {
  foyer:        { wall: '#2a1d17', floor: '#1a120d', glow: 'rgba(212,140,56,0.35)', pattern: 'panels',  icon: '🚪' },
  hallway:      { wall: '#3a1f22', floor: '#170f0c', glow: 'rgba(230,190,120,0.25)', pattern: 'damask', icon: '🕰' },
  dining_room:  { wall: '#3b1216', floor: '#1b0f0c', glow: 'rgba(255,170,90,0.3)',  pattern: 'stripes', icon: '🍽' },
  east_room:    { wall: '#22252a', floor: '#121212', glow: 'rgba(150,170,200,0.22)', pattern: 'bare',   icon: '🪟' },
  study:        { wall: '#1d2419', floor: '#14110c', glow: 'rgba(160,220,140,0.22)', pattern: 'books',  icon: '📻' },
  drawing_room: { wall: '#311a28', floor: '#170e12', glow: 'rgba(255,160,70,0.4)',  pattern: 'damask', icon: '🕯' },
  attic:        { wall: '#1f1a14', floor: '#14100b', glow: 'rgba(170,190,230,0.25)', pattern: 'beams',  icon: '🗝' },
  bedroom:      { wall: '#2b2226', floor: '#16110f', glow: 'rgba(240,200,200,0.22)', pattern: 'stripes', icon: '🛏' }
}

// Where each inspectable sits in the room scene (percent of the scene box) and how it is drawn.
export type PropKind =
  | 'telephone' | 'coatrack' | 'letter' | 'door' | 'clock' | 'mirror' | 'ear' | 'crack' | 'portrait' | 'table'
  | 'chair' | 'silver' | 'shelf' | 'window' | 'sheet' | 'scratches' | 'radio' | 'books' | 'lamp' | 'drawer'
  | 'candelabra' | 'hearth' | 'sofa' | 'seance' | 'trunks' | 'chest' | 'journal' | 'moon' | 'wardrobe' | 'bed'
  | 'vanity' | 'pillow'

export const ROOM_PROPS: Record<string, { kind: PropKind; x: number; y: number; w: number; h: number }> = {
  foyer_telephone:   { kind: 'telephone', x: 8,  y: 52, w: 16, h: 22 },
  foyer_coat_rack:   { kind: 'coatrack',  x: 28, y: 22, w: 14, h: 56 },
  foyer_invitation:  { kind: 'letter',    x: 50, y: 66, w: 12, h: 10 },
  foyer_door:        { kind: 'door',      x: 70, y: 14, w: 22, h: 66 },
  hall_clock_case:   { kind: 'clock',     x: 6,  y: 12, w: 14, h: 68 },
  hall_mirror:       { kind: 'mirror',    x: 30, y: 18, w: 16, h: 40 },
  hall_footsteps:    { kind: 'ear',       x: 56, y: 10, w: 16, h: 22 },
  hall_molding:      { kind: 'crack',     x: 76, y: 30, w: 18, h: 40 },
  dining_portrait:   { kind: 'portrait',  x: 38, y: 8,  w: 22, h: 30 },
  dining_table:      { kind: 'table',     x: 24, y: 56, w: 50, h: 22 },
  dining_chair:      { kind: 'chair',     x: 78, y: 46, w: 14, h: 32 },
  dining_silver:     { kind: 'silver',    x: 8,  y: 58, w: 12, h: 14 },
  east_shelf:        { kind: 'shelf',     x: 6,  y: 22, w: 22, h: 30 },
  east_window:       { kind: 'window',    x: 38, y: 10, w: 22, h: 40 },
  east_sheets:       { kind: 'sheet',     x: 66, y: 46, w: 26, h: 32 },
  east_scratches:    { kind: 'scratches', x: 34, y: 58, w: 22, h: 18 },
  study_radio:       { kind: 'radio',     x: 8,  y: 50, w: 18, h: 26 },
  study_books:       { kind: 'books',     x: 32, y: 8,  w: 34, h: 40 },
  study_lamp:        { kind: 'lamp',      x: 72, y: 40, w: 14, h: 24 },
  study_desk:        { kind: 'drawer',    x: 58, y: 64, w: 30, h: 16 },
  drawing_candelabra:{ kind: 'candelabra',x: 8,  y: 34, w: 16, h: 34 },
  drawing_hearth:    { kind: 'hearth',    x: 36, y: 34, w: 26, h: 44 },
  drawing_sofa:      { kind: 'sofa',      x: 68, y: 54, w: 26, h: 22 },
  drawing_seance:    { kind: 'seance',    x: 10, y: 72, w: 22, h: 12 },
  attic_belongings:  { kind: 'trunks',    x: 6,  y: 56, w: 26, h: 22 },
  attic_chest:       { kind: 'chest',     x: 40, y: 60, w: 20, h: 18 },
  attic_journal:     { kind: 'journal',   x: 68, y: 62, w: 12, h: 12 },
  attic_beam:        { kind: 'moon',      x: 44, y: 6,  w: 16, h: 22 },
  bed_wardrobe:      { kind: 'wardrobe',  x: 6,  y: 12, w: 18, h: 66 },
  bed_under:         { kind: 'bed',       x: 34, y: 50, w: 36, h: 28 },
  bed_vanity:        { kind: 'vanity',    x: 76, y: 40, w: 18, h: 36 },
  bed_pillow:        { kind: 'pillow',    x: 40, y: 44, w: 12, h: 8 }
}

export const ENDING_TITLES: Record<string, { title: string; badge: string; good: boolean }> = {
  front_door: { title: 'THE FRONT DOOR', badge: 'RELEASED', good: true },
  agreement: { title: 'THE AGREEMENT', badge: 'BOUND', good: true },
  cracked: { title: 'CRACKED', badge: 'FRACTURED', good: true },
  long_stay: { title: 'THE LONG STAY', badge: 'RETAINED', good: false },
  impatient: { title: 'THE IMPATIENT ONE', badge: 'OVERDUE', good: false }
}

export const formatDuration = (s: number) => {
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  return h ? `${h}h ${m}m` : `${m}m ${sec.toString().padStart(2, '0')}s`
}

// ----------------------------------------------------------------------------

export const useHartwellGame = () => {
  const audio = useHorrorAudio()
  const game = useState<GameView | null>('hh_game', () => null)
  const loading = useState<boolean>('hh_game_loading', () => false)
  const busy = useState<boolean>('hh_game_busy', () => false)
  const error = useState<string | null>('hh_game_error', () => null)
  const fieldErrors = useState<Record<string, string>>('hh_game_fields', () => ({}))
  const lastAction = useState<LastAction | null>('hh_last_action', () => null)
  const timerSyncedAt = useState<number>('hh_timer_synced', () => Date.now())

  const apply = (view: GameView | null) => {
    const prevTier = game.value?.sanity_tier
    const prevRoom = game.value?.current_room
    game.value = view
    timerSyncedAt.value = Date.now()
    if (!view) return
    if (view.last) lastAction.value = view.last
    if (view.current_room !== prevRoom || view.sanity_tier !== prevTier) {
      audio.setRoom(view.current_room, view.sanity_tier)
      audio.setHeartbeat(view.sanity_tier === 'critical' && view.status === 'active')
    }
    if (view.status !== 'active') audio.setHeartbeat(false)
  }

  const clearErrors = () => {
    error.value = null
    fieldErrors.value = {}
  }

  const handle = (err: unknown) => {
    if (err instanceof ApiError) {
      error.value = err.message
      fieldErrors.value = err.fields
      if (err.status === 401) navigateTo('/login')
      return err
    }
    error.value = 'Something went wrong in the walls.'
    return null
  }

  const loadCurrent = async () => {
    loading.value = true
    clearErrors()
    try {
      const res = await api<{ game: GameView | null }>('/games/current')
      apply(res.game)
      return res.game
    } catch (err) {
      handle(err)
      return null
    } finally {
      loading.value = false
    }
  }

  const load = async (id: string) => {
    loading.value = true
    clearErrors()
    try {
      const res = await api<{ game: GameView }>(`/games/${id}`)
      apply(res.game)
      return res.game
    } catch (err) {
      handle(err)
      return null
    } finally {
      loading.value = false
    }
  }

  const refresh = async () => (game.value ? load(game.value.id) : loadCurrent())

  // Returns 'conflict' when an unfinished run exists and abandon wasn't confirmed.
  const startNew = async (abandonExisting = false): Promise<GameView | 'conflict' | null> => {
    busy.value = true
    clearErrors()
    try {
      const res = await api<{ game: GameView }>('/games', { method: 'POST', body: { abandon_existing: abandonExisting } })
      lastAction.value = null
      apply(res.game)
      return res.game
    } catch (err) {
      const e = handle(err)
      return e?.code === 'unfinished_game' ? 'conflict' : null
    } finally {
      busy.value = false
    }
  }

  const act = async (path: string, body: Record<string, unknown> = {}) => {
    if (!game.value || busy.value) return null
    busy.value = true
    clearErrors()
    try {
      const res = await api<{ game: GameView }>(`/games/${game.value.id}${path}`, { method: 'POST', body })
      apply(res.game)
      return res.game
    } catch (err) {
      const e = handle(err)
      // The server state moved on (timer burned out, game ended, event pending...) — resync.
      if (e && [409, 403, 404].includes(e.status)) await refresh()
      if (e && ['game_over', 'pending_event'].includes(e.code)) error.value = e.message
      return null
    } finally {
      busy.value = false
    }
  }

  const enterRoom = async (room: RoomId) => {
    const v = await act(`/rooms/${room}/enter`)
    if (v) {
      audio.play('door')
      if ((v.last as { first_visit?: boolean })?.first_visit) audio.play('creak')
    }
    return v
  }

  const ask = async (text: string) => {
    const v = await act('/ask', { text })
    if (v?.last?.type === 'answer') audio.play(v.last.answer === 'YES' ? 'scratch' : v.last.answer === 'NO' ? 'knock' : 'whisper')
    if (v?.pending_event) audio.play(v.pending_event.sound)
    return v
  }

  const guess = async (text: string) => {
    const v = await act('/guess', { text })
    if (v?.last?.type === 'guess') audio.play(v.last.correct ? 'discovery' : 'wrong')
    return v
  }

  const answerWhisper = async (accept: boolean) => {
    const v = await act('/hint', { accept })
    if (v) audio.play('whisper')
    return v
  }

  const inspect = async (objectId: string) => {
    const v = await act('/inspect', { object_id: objectId })
    if (v?.last?.type === 'inspect') audio.play(v.last.sound as string)
    if (v?.pending_event) setTimeout(() => audio.play(v.pending_event?.sound), 900)
    return v
  }

  const chooseEvent = async (choiceId: string) => act('/event', { choice_id: choiceId })
  const pause = async () => act('/pause')
  const resume = async () => act('/resume')
  const abandon = async () => act('/abandon')
  const escape = async () => act('/escape')

  // Seconds left on the candle, counted down locally between server syncs.
  const now = useState<number>('hh_now', () => Date.now())
  const secondsLeft = computed(() => {
    const t = game.value?.room.timer
    if (!t || game.value?.status !== 'active') return t?.expired ? t.forced_seconds_left : t?.seconds_left ?? null
    const elapsed = Math.floor((now.value - timerSyncedAt.value) / 1000)
    const base = t.expired ? t.forced_seconds_left : t.seconds_left
    return base === null ? null : Math.max(0, base - elapsed)
  })

  return {
    game,
    loading,
    busy,
    error,
    fieldErrors,
    lastAction,
    now,
    secondsLeft,
    clearErrors,
    loadCurrent,
    load,
    refresh,
    startNew,
    enterRoom,
    ask,
    guess,
    answerWhisper,
    inspect,
    chooseEvent,
    pause,
    resume,
    abandon,
    escape
  }
}

// Ticks `now` every 250 ms while a page that shows timers is mounted, and asks
// the server for fresh state the moment a countdown reaches zero.
export const useGameClock = () => {
  const { now, secondsLeft, game, refresh, busy } = useHartwellGame()
  let handle: ReturnType<typeof setInterval> | null = null
  let requested = false
  onMounted(() => {
    handle = setInterval(() => {
      now.value = Date.now()
      if (secondsLeft.value === 0 && game.value?.status === 'active' && !requested && !busy.value) {
        requested = true
        refresh().finally(() => setTimeout(() => { requested = false }, 1500))
      }
    }, 250)
  })
  onUnmounted(() => {
    if (handle) clearInterval(handle)
  })
}
