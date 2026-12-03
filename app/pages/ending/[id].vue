<!-- Game-over or victory screen, depending on the ending the server decided. -->
<script setup lang="ts">
import { ENDING_TITLES } from '~/composables/useHartwellGame'
import type { Certificate } from '~/types/game'

definePageMeta({ middleware: 'auth', layout: 'game' })

const route = useRoute()
const audio = useHorrorAudio()
const { data, error } = await useAsyncData(`hh_ending_${route.params.id}`, () =>
  api<{ certificate: Certificate }>(`/games/${route.params.id}/certificate`)
)
const cert = computed(() => data.value?.certificate)
const info = computed(() => (cert.value ? ENDING_TITLES[cert.value.ending] : null))
const victory = computed(() => cert.value?.status === 'won')
useHead({ title: () => (victory.value ? 'You escaped — Hartwell House' : 'Game over — Hartwell House') })

const LOST_LINES: Record<string, string> = {
  long_stay: 'The lights go out, one by one. A new place is set at the table.',
  impatient: 'The candle drowns in its own wax. In the dark, a chair is pulled out for you.'
}
const WON_LINES: Record<string, string> = {
  front_door: 'Cold night air. Wet grass. Behind you, the door closes gently — almost politely.',
  agreement: 'You are outside. Somewhere in your ear, a whisper still lingers. A debt is a debt.',
  cracked: 'You are out. You think you are out. You count the windows. There is one more than before.'
}

onMounted(() => {
  audio.stopAmbience()
  audio.play(victory.value ? 'wind' : 'impact')
})
</script>

<template>
  <div class="house-atmosphere p-4 md:p-6" :class="{ 'sanity-critical': cert && !victory }">
    <SanityFx v-if="cert && !victory" tier="critical" :sanity="0" />
    <div class="max-w-3xl mx-auto relative z-[45] space-y-6 py-6">
      <p v-if="error" class="panel-decay p-6 text-red-400" role="alert">
        This ending could not be read. <NuxtLink to="/dashboard">Return to the dashboard</NuxtLink>
      </p>

      <template v-else-if="cert && info">
        <section class="text-center space-y-4 discovery-pop">
          <div class="font-crt text-xl tracking-[0.4em]" :class="victory ? 'text-amber-400' : 'text-red-500'">
            {{ victory ? 'YOU LEFT HARTWELL HOUSE' : 'GAME OVER' }}
          </div>
          <h1 class="font-scratch text-5xl md:text-6xl" :class="victory ? 'text-stone-100' : 'text-red-400'">{{ info.title }}</h1>
          <p class="font-scratch text-lg text-stone-300 max-w-xl mx-auto">
            {{ victory ? WON_LINES[cert.ending] : LOST_LINES[cert.ending] }}
          </p>
          <p v-if="!victory" class="font-crt text-3xl text-red-500 animate-pulse">{{ cert.game_id }}</p>
        </section>

        <ExitCertificate :cert="cert" />

        <div class="flex flex-wrap justify-center gap-3">
          <NuxtLink :to="`/certificate/${cert.id}`" class="btn-horror no-underline">Printable certificate</NuxtLink>
          <NuxtLink to="/leaderboard" class="btn-horror no-underline">Leaderboard</NuxtLink>
          <NuxtLink to="/story" class="btn-horror btn-blood font-scratch text-lg no-underline">Enter again →</NuxtLink>
          <NuxtLink to="/dashboard" class="btn-horror no-underline">Dashboard</NuxtLink>
        </div>
      </template>

      <p v-else class="font-crt text-2xl text-amber-400/80 animate-pulse text-center">The house is deciding…</p>
    </div>
  </div>
</template>
