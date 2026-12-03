<!-- The final approach to the front door. The ending itself is decided by the server. -->
<script setup lang="ts">
const props = defineProps<{ hasLease: boolean; busy?: boolean }>()
const emit = defineEmits<{ confirm: []; cancel: [] }>()
const audio = useHorrorAudio()

const stage = ref<'approach' | 'opening'>('approach')
const lines = computed(() =>
  props.hasLease
    ? ['The lease is heavy in your pocket.', 'Every lock in the house is listening.', 'She is standing at the top of the stairs.']
    : ['The front door is unlocked.', 'Behind you, slow footsteps on the stairs.', 'Something wants you to stay for supper.']
)

const go = () => {
  stage.value = 'opening'
  audio.play('door')
  audio.play('heartbeat')
  setTimeout(() => emit('confirm'), 2600)
}
</script>

<template>
  <div class="fixed inset-0 z-[80] bg-black flex items-center justify-center" role="dialog" aria-modal="true" aria-label="The front door">
    <div class="absolute inset-0" :class="{ 'doors-open': stage === 'opening' }">
      <div class="absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(200,210,230,0.35),transparent_60%)]" />
      <div class="door-left" />
      <div class="door-right" />
    </div>
    <div class="relative z-10 max-w-md w-full p-6 text-center space-y-4 panel-decay">
      <div class="font-crt text-xl text-amber-400 tracking-[0.3em]">THE FRONT DOOR</div>
      <p v-for="(l, i) in lines" :key="l" class="prologue-line font-scratch text-stone-200" :style="{ animationDelay: `${i * 1.1}s` }">{{ l }}</p>
      <p class="text-xs text-stone-400">
        {{ hasLease ? 'Tearing the Hartwell Lease costs you nothing and earns +10.' : 'Without the Hartwell Lease she will grab at you as you leave: −2 sanity.' }}
      </p>
      <div v-if="stage === 'approach'" class="flex flex-col sm:flex-row gap-3 justify-center">
        <button class="btn-horror btn-blood font-scratch text-lg" :disabled="busy" @click="go">Open the door</button>
        <button class="btn-horror" @click="emit('cancel')">Not yet</button>
      </div>
      <div v-else class="font-crt text-2xl text-stone-300 animate-pulse">…</div>
    </div>
  </div>
</template>
