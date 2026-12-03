<!-- Shared frame for every in-game page: loads the run, draws the HUD and the
     sanity effects, and handles pause, encounters, errors and game over. -->
<script setup lang="ts">
import type { GameView } from '~/types/game'

const props = defineProps<{ showRoomCounter?: boolean }>()
defineSlots<{ default(props: { game: GameView }): unknown }>()

const g = useHartwellGame()
const audio = useHorrorAudio()
const reduceFx = useState<boolean>('hh_reduce_fx', () => false)
const setup = useSetup()
useGameClock()

const ready = ref(false)
const leaving = ref(false)

const unlockAudio = () => {
  audio.initAudio()
  if (g.game.value) {
    audio.setRoom(g.game.value.current_room, g.game.value.sanity_tier)
    audio.setHeartbeat(g.game.value.sanity_tier === 'critical' && g.game.value.status === 'active')
  }
}

onMounted(async () => {
  try { reduceFx.value = localStorage.getItem('hh_reduce_fx') === '1' } catch { /* ignore */ }
  window.addEventListener('pointerdown', unlockAudio, { once: true })
  window.addEventListener('keydown', unlockAudio, { once: true })
  if (!g.game.value || !['active', 'paused'].includes(g.game.value.status)) {
    const current = await g.loadCurrent()
    if (!current) {
      await navigateTo('/dashboard')
      return
    }
  } else {
    await g.refresh()
  }
  ready.value = true
})

onUnmounted(() => {
  window.removeEventListener('pointerdown', unlockAudio)
  window.removeEventListener('keydown', unlockAudio)
})

// OpenAI rejected the saved key (revoked, no credit): tell the player and reopen Settings.
// The game keeps working with scripted lines meanwhile.
watch(
  () => g.game.value?.ai_problem,
  (problem) => {
    if (problem && !setup.open.value) setup.openSettings(problem)
  }
)

// Game over / victory → the ending screen (decided by the server).
watch(
  () => g.game.value?.status,
  (status) => {
    if (!g.game.value || leaving.value) return
    if (status === 'won' || status === 'lost') {
      leaving.value = true
      audio.setHeartbeat(false)
      audio.play(status === 'won' ? 'door' : 'impact')
      const id = g.game.value.id
      setTimeout(() => navigateTo(`/ending/${id}`), 1600)
    } else if (status === 'abandoned') {
      leaving.value = true
      navigateTo('/dashboard')
    }
  }
)

const atmosphere = computed(() => {
  const t = g.game.value?.sanity_tier
  return {
    'sanity-mid': t === 'medium',
    'sanity-low': t === 'low',
    'sanity-critical': t === 'critical',
    'reduce-fx': reduceFx.value
  }
})

const doPause = async () => {
  await g.pause()
}
const doResume = async () => {
  unlockAudio()
  await g.resume()
}
const doAbandon = async () => {
  await g.abandon()
}
const choose = async (id: string) => {
  await g.chooseEvent(id)
}
</script>

<template>
  <div class="house-atmosphere p-3 md:p-5" :class="atmosphere">
    <SanityFx v-if="g.game.value" :tier="g.game.value.sanity_tier" :sanity="g.game.value.sanity" />

    <div v-if="!ready || !g.game.value" class="min-h-[60vh] flex items-center justify-center font-crt text-2xl text-amber-400/80 animate-pulse">
      The house is remembering you…
    </div>

    <div v-else class="max-w-6xl mx-auto space-y-4 relative z-[45]">
      <GameHud :game="g.game.value" :seconds-left="g.secondsLeft.value" :show-room-counter="props.showRoomCounter" @pause="doPause" />

      <div v-if="g.error.value" class="panel-decay border-red-900 px-4 py-2 text-sm text-red-300 flex justify-between gap-3" role="alert">
        <span>{{ g.error.value }}</span>
        <button class="text-xs text-stone-400 hover:text-stone-100" @click="g.clearErrors()">dismiss</button>
      </div>

      <div
        v-if="g.game.value.status === 'won' || g.game.value.status === 'lost'"
        class="panel-decay p-6 text-center font-scratch text-2xl"
        :class="g.game.value.status === 'won' ? 'text-amber-200' : 'text-red-400'"
      >
        {{ g.game.value.status === 'won' ? 'The door opens…' : 'The house keeps what it is owed…' }}
      </div>

      <slot :game="g.game.value" />
    </div>

    <EventModal
      v-if="g.game.value?.pending_event && g.game.value.status === 'active'"
      :event="g.game.value.pending_event"
      :busy="g.busy.value"
      @choose="choose"
    />

    <PauseMenu v-if="g.game.value?.status === 'paused'" :busy="g.busy.value" @resume="doResume" @abandon="doAbandon" />
  </div>
</template>
