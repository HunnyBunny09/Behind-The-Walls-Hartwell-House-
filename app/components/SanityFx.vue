<script setup lang="ts">
// Visual effects driven ONLY by the authoritative sanity tier sent by the server.
import type { SanityTier } from '~/types/game'

const props = defineProps<{ tier: SanityTier; sanity: number }>()

const motes = Array.from({ length: 22 }, (_, i) => ({
  left: `${(i * 37) % 100}%`,
  delay: `${(i * 1.7) % 14}s`,
  duration: `${14 + ((i * 5) % 12)}s`,
  size: `${2 + (i % 3)}px`
}))

const shadowKey = ref(0)
const showShadow = ref(false)
const glitchKey = ref(0)
const showGlitch = ref(false)
let timer: ReturnType<typeof setInterval> | null = null

// Frequency of disturbances grows as sanity falls.
const disturbEvery = computed(() => ({ high: 0, medium: 0, low: 22000, critical: 11000, dead: 0 })[props.tier])

const schedule = () => {
  if (timer) clearInterval(timer)
  timer = null
  if (!disturbEvery.value) return
  timer = setInterval(() => {
    if (document.hidden) return
    if (Math.random() < 0.5) {
      shadowKey.value++
      showShadow.value = true
      setTimeout(() => (showShadow.value = false), 2900)
    } else {
      glitchKey.value++
      showGlitch.value = true
      setTimeout(() => (showGlitch.value = false), 400)
    }
  }, disturbEvery.value)
}

watch(() => props.tier, schedule)
// A brief glitch whenever sanity drops.
watch(() => props.sanity, (now, before) => {
  if (before !== undefined && now < before) {
    glitchKey.value++
    showGlitch.value = true
    setTimeout(() => (showGlitch.value = false), 400)
  }
})
onMounted(schedule)
onUnmounted(() => timer && clearInterval(timer))
</script>

<template>
  <div aria-hidden="true">
    <div class="dust-layer">
      <span
        v-for="(m, i) in motes"
        :key="i"
        class="dust-mote"
        :style="{ left: m.left, animationDelay: m.delay, animationDuration: m.duration, width: m.size, height: m.size }"
      />
    </div>
    <div v-if="showShadow" :key="`s${shadowKey}`" class="shadow-figure" />
    <div v-if="showGlitch" :key="`g${glitchKey}`" class="glitch-flash" />
    <div v-if="tier === 'critical'" class="heartbeat-edge" />
  </div>
</template>
