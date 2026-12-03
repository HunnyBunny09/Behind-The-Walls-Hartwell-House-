<script setup lang="ts">
import type { GameView } from '~/types/game'

const props = defineProps<{ game: GameView; secondsLeft: number | null; showRoomCounter?: boolean }>()
const emit = defineEmits<{ pause: [] }>()
const audio = useHorrorAudio()

const sanityColor = computed(() =>
  props.game.sanity <= 4 ? 'bg-red-600' : props.game.sanity <= 9 ? 'bg-red-800' : props.game.sanity <= 14 ? 'bg-amber-600' : 'bg-stone-300'
)
const timerText = computed(() => {
  if (props.secondsLeft === null) return null
  const m = Math.floor(props.secondsLeft / 60)
  const s = props.secondsLeft % 60
  return `${m}:${s.toString().padStart(2, '0')}`
})
// At low sanity the house stops using your name.
const displayName = computed(() =>
  ['low', 'critical'].includes(props.game.sanity_tier) ? props.game.player.game_id : props.game.player.username
)
</script>

<template>
  <header class="panel-decay px-3 py-2.5 flex flex-wrap items-center justify-between gap-3">
    <div class="flex items-center gap-3 min-w-0">
      <NuxtLink to="/dashboard" class="font-scratch text-lg text-stone-100 no-underline hidden sm:inline">HARTWELL</NuxtLink>
      <span class="font-crt text-base px-2 py-0.5 bg-black/60 border border-stone-700 text-amber-400 truncate" :title="game.player.game_id">
        {{ displayName }}
      </span>
      <span class="font-crt text-sm text-stone-500 hidden md:inline">{{ game.player.game_id }}</span>
    </div>

    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 font-crt text-lg">
      <div class="flex items-center gap-2" :aria-label="`Sanity ${game.sanity} of 20`">
        <span class="text-stone-400">SANITY</span>
        <div class="w-24 h-2.5 bg-black/70 border border-stone-700" role="progressbar" :aria-valuenow="game.sanity" aria-valuemin="0" aria-valuemax="20">
          <div class="h-full transition-all duration-700" :class="sanityColor" :style="{ width: `${(game.sanity / 20) * 100}%` }" />
        </div>
        <span :class="game.sanity <= 4 ? 'text-red-500 animate-pulse' : 'text-stone-100'">{{ game.sanity }}</span>
      </div>
      <div><span class="text-stone-400">SCORE</span> <span class="text-amber-300">{{ game.score }}</span></div>
      <div v-if="showRoomCounter">
        <span class="text-stone-400">Q</span>
        <span class="text-stone-100">{{ game.room.questions_used }}/{{ game.room.max_questions }}</span>
      </div>
      <div><span class="text-stone-400">ROOMS</span> <span class="text-stone-100">{{ game.rooms_completed }}/8</span></div>
      <div
        v-if="timerText"
        class="px-2 border animate-pulse"
        :class="game.room.timer.expired ? 'border-red-500 bg-red-950/60 text-red-300' : 'border-red-800 bg-red-950/30 text-red-400'"
        role="timer"
        :aria-label="game.room.timer.expired ? 'Time left for your forced guess' : 'Candle time left'"
      >
        {{ game.room.timer.expired ? 'GUESS NOW' : 'CANDLE' }} {{ timerText }}
      </div>
    </div>

    <div class="flex items-center gap-2">
      <button class="btn-horror text-xs py-1 px-2" :aria-pressed="audio.isMuted.value" @click="audio.initAudio(); audio.toggleMute()">
        {{ audio.isMuted.value ? 'Unmute' : 'Mute' }}
      </button>
      <label class="sr-only" for="hud-volume">Volume</label>
      <input
        id="hud-volume"
        type="range"
        min="0"
        max="1"
        step="0.05"
        class="w-16 accent-amber-600 hidden sm:block"
        :value="audio.volume.value"
        @input="audio.initAudio(); audio.setVolume(Number(($event.target as HTMLInputElement).value))"
      />
      <NuxtLink to="/inventory" class="btn-horror text-xs py-1 px-2 no-underline">Items ({{ game.inventory.length }})</NuxtLink>
      <button class="btn-horror text-xs py-1 px-2" @click="emit('pause')">Pause</button>
    </div>
  </header>
</template>
