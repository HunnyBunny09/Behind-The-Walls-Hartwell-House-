// All sound is synthesised live with the Web Audio API: no external files, no
// licensing issues and nothing that can 404. Audio only starts after an explicit
// user gesture (initAudio is called from click handlers).
import type { RoomId, SanityTier } from '~/types/game'

export type SfxName =
  | 'creak' | 'footsteps' | 'whisper' | 'knock' | 'telephone' | 'static' | 'clock' | 'impact'
  | 'heartbeat' | 'flicker' | 'paper' | 'flame' | 'wind' | 'scratch' | 'door' | 'discovery' | 'wrong'

interface RoomTone {
  base: number      // drone frequency (Hz)
  filter: number    // low-pass cutoff
  noise: number     // amount of air / hiss
  layer?: 'tick' | 'crackle' | 'static' | 'wind' | 'chime' | 'creaks' | 'hum'
}

const ROOM_TONES: Record<RoomId, RoomTone> = {
  foyer:        { base: 44, filter: 120, noise: 0.012, layer: 'wind' },
  hallway:      { base: 41, filter: 110, noise: 0.008, layer: 'tick' },
  dining_room:  { base: 49, filter: 140, noise: 0.006, layer: 'hum' },
  east_room:    { base: 38, filter: 100, noise: 0.02,  layer: 'wind' },
  study:        { base: 52, filter: 160, noise: 0.01,  layer: 'static' },
  drawing_room: { base: 46, filter: 130, noise: 0.008, layer: 'crackle' },
  attic:        { base: 36, filter: 95,  noise: 0.014, layer: 'creaks' },
  bedroom:      { base: 55, filter: 150, noise: 0.006, layer: 'chime' }
}

const TIER_SHIFT: Record<SanityTier, number> = { high: 0, medium: 4, low: 10, critical: 17, dead: 20 }

// ---- module-level singletons (one audio graph for the whole app) ----
let ctx: AudioContext | null = null
let master: GainNode | null = null
let droneOsc: OscillatorNode | null = null
let droneOsc2: OscillatorNode | null = null
let droneFilter: BiquadFilterNode | null = null
let noiseGain: GainNode | null = null
let noiseBuffer: AudioBuffer | null = null
let layerTimer: ReturnType<typeof setInterval> | null = null
let heartbeatTimer: ReturnType<typeof setInterval> | null = null
let currentRoom: RoomId = 'foyer'
const lastPlayed = new Map<string, number>()

const prefs = () => {
  if (typeof window === 'undefined') return { volume: 0.7, muted: false }
  try {
    const raw = window.localStorage.getItem('hh_audio')
    return raw ? { volume: 0.7, muted: false, ...JSON.parse(raw) } : { volume: 0.7, muted: false }
  } catch {
    return { volume: 0.7, muted: false }
  }
}

export const useHorrorAudio = () => {
  const initial = prefs()
  const isMuted = useState<boolean>('horror_muted', () => initial.muted)
  const volume = useState<number>('horror_volume', () => initial.volume)
  const isUnlocked = useState<boolean>('horror_audio_unlocked', () => false)

  const save = () => {
    try {
      window.localStorage.setItem('hh_audio', JSON.stringify({ volume: volume.value, muted: isMuted.value }))
    } catch { /* storage unavailable — preferences just won't persist */ }
  }

  const applyMaster = () => {
    if (master && ctx) master.gain.setTargetAtTime(isMuted.value ? 0 : volume.value, ctx.currentTime, 0.15)
  }

  const makeNoise = () => {
    if (!ctx) return null
    if (!noiseBuffer) {
      noiseBuffer = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate)
      const data = noiseBuffer.getChannelData(0)
      for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
    }
    const src = ctx.createBufferSource()
    src.buffer = noiseBuffer
    return src
  }

  const initAudio = () => {
    if (typeof window === 'undefined') return
    if (!ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      if (!AudioCtx) return
      ctx = new AudioCtx()
      master = ctx.createGain()
      master.gain.value = 0
      master.connect(ctx.destination)

      // Two detuned drones through a low-pass filter: the house breathing.
      droneFilter = ctx.createBiquadFilter()
      droneFilter.type = 'lowpass'
      droneFilter.frequency.value = 120
      const droneGain = ctx.createGain()
      droneGain.gain.value = 0.07
      droneOsc = ctx.createOscillator()
      droneOsc.type = 'sawtooth'
      droneOsc.frequency.value = 44
      droneOsc2 = ctx.createOscillator()
      droneOsc2.type = 'triangle'
      droneOsc2.frequency.value = 44 * 1.498
      droneOsc.connect(droneFilter)
      droneOsc2.connect(droneFilter)
      droneFilter.connect(droneGain)
      droneGain.connect(master)
      droneOsc.start()
      droneOsc2.start()

      // Continuous air / hiss bed.
      const air = makeNoise()
      if (air) {
        air.loop = true
        const airFilter = ctx.createBiquadFilter()
        airFilter.type = 'bandpass'
        airFilter.frequency.value = 500
        airFilter.Q.value = 0.6
        noiseGain = ctx.createGain()
        noiseGain.gain.value = 0.01
        air.connect(airFilter)
        airFilter.connect(noiseGain)
        noiseGain.connect(master)
        air.start()
      }
    }
    if (ctx.state === 'suspended') void ctx.resume()
    isUnlocked.value = true
    applyMaster()
  }

  const toggleMute = () => {
    isMuted.value = !isMuted.value
    applyMaster()
    save()
  }

  const setVolume = (v: number) => {
    volume.value = Math.min(1, Math.max(0, v))
    applyMaster()
    save()
  }

  // ---------------------------------------------------------- one-shot sounds
  const env = (g: GainNode, t: number, peak: number, attack: number, decay: number) => {
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(peak, t + attack)
    g.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay)
  }

  const tone = (freq: number, end: number, type: OscillatorType, peak: number, dur: number, delay = 0) => {
    if (!ctx || !master) return
    const t = ctx.currentTime + delay
    const o = ctx.createOscillator()
    const g = ctx.createGain()
    o.type = type
    o.frequency.setValueAtTime(freq, t)
    o.frequency.exponentialRampToValueAtTime(Math.max(20, end), t + dur)
    env(g, t, peak, 0.01, dur)
    o.connect(g)
    g.connect(master)
    o.start(t)
    o.stop(t + dur + 0.05)
  }

  const noiseBurst = (filterType: BiquadFilterType, freq: number, peak: number, dur: number, delay = 0, q = 1) => {
    if (!ctx || !master) return
    const src = makeNoise()
    if (!src) return
    const t = ctx.currentTime + delay
    const f = ctx.createBiquadFilter()
    f.type = filterType
    f.frequency.value = freq
    f.Q.value = q
    const g = ctx.createGain()
    env(g, t, peak, 0.02, dur)
    src.connect(f)
    f.connect(g)
    g.connect(master)
    src.start(t, Math.random())
    src.stop(t + dur + 0.1)
  }

  const SFX: Record<SfxName, () => void> = {
    creak: () => { tone(180, 120, 'sawtooth', 0.05, 0.6); tone(240, 160, 'square', 0.015, 0.5, 0.05) },
    footsteps: () => [0, 0.55, 1.1, 1.65].forEach((d) => { noiseBurst('lowpass', 180, 0.25, 0.12, d); tone(70, 40, 'sine', 0.12, 0.12, d) }),
    whisper: () => { noiseBurst('bandpass', 2400, 0.08, 1.3, 0, 4); noiseBurst('bandpass', 3100, 0.05, 1.0, 0.4, 5) },
    knock: () => [0, 0.28, 0.56].forEach((d) => tone(120, 45, 'sine', 0.35, 0.16, d)),
    telephone: () => [0, 0.06, 0.12, 0.18, 0.24, 0.3, 1.4, 1.46, 1.52, 1.58, 1.64, 1.7].forEach((d) => tone(880, 860, 'square', 0.03, 0.05, d)),
    static: () => noiseBurst('highpass', 1800, 0.09, 1.4),
    clock: () => [0, 0.5, 1.0, 1.5].forEach((d, i) => tone(i % 2 ? 1500 : 1900, 1200, 'square', 0.025, 0.03, d)),
    impact: () => { tone(90, 30, 'sine', 0.6, 0.8); noiseBurst('lowpass', 400, 0.4, 0.5) },
    heartbeat: () => { tone(62, 30, 'sine', 0.35, 0.18); tone(52, 28, 'sine', 0.28, 0.18, 0.24) },
    flicker: () => [0, 0.07, 0.19, 0.24].forEach((d) => noiseBurst('highpass', 5000, 0.05, 0.03, d)),
    paper: () => [0, 0.12, 0.2].forEach((d) => noiseBurst('bandpass', 3500, 0.07, 0.08, d, 2)),
    flame: () => noiseBurst('lowpass', 900, 0.06, 1.2),
    wind: () => noiseBurst('bandpass', 400, 0.12, 2.5, 0, 0.8),
    scratch: () => { tone(1300, 200, 'triangle', 0.04, 0.12); tone(900, 180, 'triangle', 0.03, 0.12, 0.15) },
    door: () => { tone(110, 70, 'sawtooth', 0.08, 1.8); noiseBurst('lowpass', 300, 0.1, 1.2, 0.3) },
    discovery: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, f * 0.98, 'sine', 0.06, 0.9, i * 0.12)),
    wrong: () => { tone(220, 110, 'sawtooth', 0.08, 0.6); tone(233, 116, 'sawtooth', 0.06, 0.6) }
  }

  // Prevent stacking: the same sound can't fire again within 400 ms.
  const play = (name: SfxName | string | null | undefined) => {
    if (!name || !ctx || isMuted.value) return
    const fn = SFX[name as SfxName]
    if (!fn) return
    const now = performance.now()
    if (now - (lastPlayed.get(name) || 0) < 400) return
    lastPlayed.set(name, now)
    fn()
  }

  // ---------------------------------------------------------- room ambience
  const startLayer = (layer: RoomTone['layer']) => {
    if (layerTimer) clearInterval(layerTimer)
    layerTimer = null
    if (!layer) return
    const every = { tick: 1000, crackle: 700, static: 3500, wind: 6000, chime: 5000, creaks: 4500, hum: 8000 }[layer]
    layerTimer = setInterval(() => {
      if (!ctx || isMuted.value || document.hidden) return
      switch (layer) {
        case 'tick': tone(1700, 1400, 'square', 0.012, 0.02); break
        case 'crackle': if (Math.random() < 0.6) noiseBurst('highpass', 2500, 0.03, 0.04); break
        case 'static': if (Math.random() < 0.5) noiseBurst('highpass', 2000, 0.03, 0.8); break
        case 'wind': noiseBurst('bandpass', 300 + Math.random() * 200, 0.05, 3, 0, 0.7); break
        case 'chime': if (Math.random() < 0.5) [988, 784, 659].forEach((f, i) => tone(f, f, 'sine', 0.012, 1.2, i * 0.45)); break
        case 'creaks': if (Math.random() < 0.5) tone(160 + Math.random() * 60, 110, 'sawtooth', 0.02, 0.7); break
        case 'hum': tone(98, 96, 'sine', 0.02, 3); break
      }
    }, every)
  }

  const setRoom = (room: RoomId, tier: SanityTier = 'high') => {
    currentRoom = room
    if (!ctx || !droneOsc || !droneOsc2 || !droneFilter) return
    const t = ROOM_TONES[room]
    const base = t.base + TIER_SHIFT[tier] * 0.6
    droneOsc.frequency.setTargetAtTime(base, ctx.currentTime, 1.2)
    droneOsc2.frequency.setTargetAtTime(base * (tier === 'critical' ? 1.41 : 1.498), ctx.currentTime, 1.2)
    droneFilter.frequency.setTargetAtTime(t.filter + TIER_SHIFT[tier] * 6, ctx.currentTime, 1)
    noiseGain?.gain.setTargetAtTime(t.noise + TIER_SHIFT[tier] * 0.0015, ctx.currentTime, 1)
    startLayer(t.layer)
  }

  const setTier = (tier: SanityTier) => {
    setRoom(currentRoom, tier)
    setHeartbeat(tier === 'critical')
  }

  const setHeartbeat = (active: boolean) => {
    if (active && !heartbeatTimer) {
      heartbeatTimer = setInterval(() => {
        if (!ctx || isMuted.value) return
        tone(62, 30, 'sine', 0.3, 0.18)
        tone(52, 28, 'sine', 0.24, 0.18, 0.24)
      }, 1100)
    } else if (!active && heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  const stopAmbience = () => {
    if (layerTimer) clearInterval(layerTimer)
    layerTimer = null
    setHeartbeat(false)
  }

  return {
    isMuted,
    volume,
    isUnlocked,
    initAudio,
    toggleMute,
    setVolume,
    play,
    setRoom,
    setTier,
    setHeartbeat,
    stopAmbience,
    // backwards-compatible names used by the original components
    playScratch: () => play('scratch'),
    playKnock: () => play('knock')
  }
}
