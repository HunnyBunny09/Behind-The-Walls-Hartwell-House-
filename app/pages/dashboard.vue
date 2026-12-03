<script setup lang="ts">
import { formatDuration } from '~/composables/useHartwellGame'
import type { ProfileResponse } from '~/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Dashboard — Hartwell House' })

const { player } = useAuth()
const g = useHartwellGame()
const audio = useHorrorAudio()
const confirmOpen = ref(false)

const { data: profile } = await useAsyncData('hh_dash_profile', () => api<ProfileResponse>('/profile'))
await g.loadCurrent()

const current = computed(() => (g.game.value && ['active', 'paused'].includes(g.game.value.status) ? g.game.value : null))

const continueGame = async () => {
  audio.initAudio()
  if (!current.value) return
  if (current.value.status === 'paused') await g.resume()
  if (g.game.value) await navigateTo(`/room/${g.game.value.current_room}`)
}

const newGame = () => {
  if (current.value) confirmOpen.value = true
  else navigateTo('/story')
}

const abandonAndStart = async () => {
  const res = await g.startNew(true)
  confirmOpen.value = false
  if (res && res !== 'conflict') await navigateTo('/story?fresh=1')
}
</script>

<template>
  <div class="space-y-5">
    <section class="panel-decay p-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <div class="font-crt text-lg text-amber-500/80 tracking-widest">WELCOME BACK, LODGER</div>
        <h1 class="font-scratch text-3xl text-stone-100">{{ player?.username }}</h1>
        <div class="font-crt text-2xl text-red-400">{{ player?.game_id }}</div>
      </div>
      <div class="grid grid-cols-3 gap-3 text-center">
        <div class="bg-black/50 border border-stone-800 px-4 py-2">
          <div class="text-[10px] text-stone-400">TOTAL SCORE</div>
          <div class="font-crt text-3xl text-amber-300">{{ profile?.stats.total_score ?? 0 }}</div>
        </div>
        <div class="bg-black/50 border border-stone-800 px-4 py-2">
          <div class="text-[10px] text-stone-400">BEST RUN</div>
          <div class="font-crt text-3xl text-stone-200">{{ profile?.stats.best_score ?? 0 }}</div>
        </div>
        <div class="bg-black/50 border border-stone-800 px-4 py-2">
          <div class="text-[10px] text-stone-400">ESCAPES</div>
          <div class="font-crt text-3xl text-stone-200">{{ profile?.stats.escapes ?? 0 }}</div>
        </div>
      </div>
    </section>

    <section class="panel-decay p-6 space-y-4">
      <h2 class="font-scratch text-xl text-amber-400/90">Your current stay</h2>
      <div v-if="current" class="grid grid-cols-2 md:grid-cols-5 gap-3 text-center">
        <div class="bg-black/50 border border-stone-800 p-3">
          <div class="text-[10px] text-stone-400">STATUS</div>
          <div class="font-crt text-2xl" :class="current.status === 'paused' ? 'text-stone-300' : 'text-emerald-400'">{{ current.status.toUpperCase() }}</div>
        </div>
        <div class="bg-black/50 border border-stone-800 p-3">
          <div class="text-[10px] text-stone-400">SCORE</div>
          <div class="font-crt text-2xl text-amber-300">{{ current.score }}</div>
        </div>
        <div class="bg-black/50 border border-stone-800 p-3">
          <div class="text-[10px] text-stone-400">SANITY</div>
          <div class="font-crt text-2xl" :class="current.sanity <= 4 ? 'text-red-500' : 'text-stone-200'">{{ current.sanity }}/20</div>
        </div>
        <div class="bg-black/50 border border-stone-800 p-3">
          <div class="text-[10px] text-stone-400">ROOMS SOLVED</div>
          <div class="font-crt text-2xl text-stone-200">{{ current.rooms_completed }}/8</div>
        </div>
        <div class="bg-black/50 border border-stone-800 p-3">
          <div class="text-[10px] text-stone-400">TIME INSIDE</div>
          <div class="font-crt text-2xl text-stone-200">{{ formatDuration(current.duration_seconds) }}</div>
        </div>
      </div>
      <p v-else class="text-sm text-stone-400">You are not inside the house. Yet.</p>
      <p v-if="g.error.value" class="text-sm text-red-400" role="alert">{{ g.error.value }}</p>

      <div class="flex flex-wrap gap-3">
        <button v-if="current" class="btn-horror btn-blood font-scratch text-lg" :disabled="g.busy.value" @click="continueGame">
          Continue — {{ current.room.name }} →
        </button>
        <button class="btn-horror font-scratch text-lg" :disabled="g.busy.value" @click="newGame">Start new game</button>
        <NuxtLink to="/leaderboard" class="btn-horror font-scratch text-lg no-underline">Leaderboard</NuxtLink>
        <NuxtLink to="/history" class="btn-horror font-scratch text-lg no-underline">Game history</NuxtLink>
      </div>
    </section>

    <RulesPanel />

    <ConfirmRunDialog v-if="confirmOpen" :busy="g.busy.value" @resume="confirmOpen = false; continueGame()" @abandon="abandonAndStart" @cancel="confirmOpen = false" />
  </div>
</template>
