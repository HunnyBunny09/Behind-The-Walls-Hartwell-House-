<!-- Pause menu. Pausing is saved on the server and freezes the candle timer. -->
<script setup lang="ts">
const props = defineProps<{ busy?: boolean }>()
const emit = defineEmits<{ resume: []; abandon: [] }>()
const audio = useHorrorAudio()
const setup = useSetup()
const reduceFx = useState<boolean>('hh_reduce_fx', () => false)
const confirmAbandon = ref(false)

const toggleFx = () => {
  reduceFx.value = !reduceFx.value
  try { localStorage.setItem('hh_reduce_fx', reduceFx.value ? '1' : '0') } catch { /* ignore */ }
}
</script>

<template>
  <div class="fixed inset-0 z-[70] bg-black/90 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Game paused">
    <div class="panel-decay max-w-sm w-full p-6 space-y-4 modal-in">
      <div class="font-crt text-2xl text-amber-400 tracking-[0.3em] text-center">PAUSED</div>
      <p class="text-xs text-stone-400 text-center">Your progress is saved. The candle will not burn while you are away.</p>

      <button class="btn-horror btn-blood w-full font-scratch text-lg" :disabled="props.busy" autofocus @click="emit('resume')">Resume</button>
      <NuxtLink to="/map" class="btn-horror w-full block text-center no-underline" @click="emit('resume')">House map</NuxtLink>
      <NuxtLink to="/inventory" class="btn-horror w-full block text-center no-underline" @click="emit('resume')">Inventory</NuxtLink>

      <button class="btn-horror w-full" @click="setup.openSettings()">Settings (OpenAI key, e-mail)</button>

      <div class="border-t border-stone-800 pt-4 space-y-3">
        <div class="flex items-center justify-between gap-3">
          <span class="text-sm text-stone-300">Sound</span>
          <button class="btn-horror text-xs" :aria-pressed="audio.isMuted.value" @click="audio.initAudio(); audio.toggleMute()">
            {{ audio.isMuted.value ? 'Muted' : 'On' }}
          </button>
        </div>
        <div class="flex items-center justify-between gap-3">
          <label for="pause-volume" class="text-sm text-stone-300">Volume</label>
          <input
            id="pause-volume"
            type="range"
            min="0"
            max="1"
            step="0.05"
            class="w-32 accent-amber-600"
            :value="audio.volume.value"
            @input="audio.initAudio(); audio.setVolume(Number(($event.target as HTMLInputElement).value))"
          />
        </div>
        <div class="flex items-center justify-between gap-3">
          <span class="text-sm text-stone-300">Reduce flashing &amp; motion</span>
          <button class="btn-horror text-xs" :aria-pressed="reduceFx" @click="toggleFx">{{ reduceFx ? 'On' : 'Off' }}</button>
        </div>
      </div>

      <div class="border-t border-stone-800 pt-4 space-y-2">
        <NuxtLink to="/dashboard" class="btn-horror w-full block text-center no-underline">Save &amp; leave to dashboard</NuxtLink>
        <button v-if="!confirmAbandon" class="text-xs text-red-400/80 hover:text-red-300 w-full" @click="confirmAbandon = true">
          Abandon this run…
        </button>
        <div v-else class="border border-red-900 bg-red-950/30 p-3 space-y-2 text-xs text-red-200">
          <p>Abandoning ends this run for good. It will not count on the leaderboard.</p>
          <div class="flex gap-2">
            <button class="btn-horror btn-blood flex-1 text-xs" :disabled="props.busy" @click="emit('abandon')">Abandon</button>
            <button class="btn-horror flex-1 text-xs" @click="confirmAbandon = false">Keep playing</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
