<script setup lang="ts">
import { ENDING_TITLES, formatDuration } from '~/composables/useHartwellGame'
import type { HistoryEntry } from '~/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Game history — Hartwell House' })

const { data, error, pending } = await useAsyncData('hh_history', () => api<{ games: HistoryEntry[] }>('/games'))
const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : '—')
</script>

<template>
  <section class="panel-decay p-5 md:p-6 space-y-4">
    <div>
      <div class="font-crt text-lg text-amber-500/80 tracking-widest">EVERY NIGHT YOU SPENT HERE</div>
      <h1 class="font-scratch text-3xl text-stone-100">Game history</h1>
    </div>
    <p v-if="error" class="text-sm text-red-400" role="alert">Your history could not be loaded.</p>
    <p v-else-if="pending" class="font-crt text-xl text-amber-400/80 animate-pulse">Remembering…</p>
    <p v-else-if="!data?.games.length" class="text-sm text-stone-400 italic">No stays yet. <NuxtLink to="/story">Accept the invitation.</NuxtLink></p>
    <div v-else class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="text-left font-crt text-base text-stone-400 border-b border-stone-700">
            <th class="py-2 pr-2">Started</th>
            <th class="py-2 pr-2">Outcome</th>
            <th class="py-2 pr-2 text-right">Score</th>
            <th class="py-2 pr-2 text-right">Rooms</th>
            <th class="py-2 pr-2 text-right">Questions</th>
            <th class="py-2 pr-2 text-right">Whispers</th>
            <th class="py-2 pr-2 text-right">Time</th>
            <th class="py-2" />
          </tr>
        </thead>
        <tbody>
          <tr v-for="h in data.games" :key="h.id" class="border-b border-stone-800/70 text-stone-300">
            <td class="py-2 pr-2 whitespace-nowrap">{{ fmt(h.started_at) }}</td>
            <td class="py-2 pr-2">
              <span v-if="h.ending" :class="ENDING_TITLES[h.ending]?.good ? 'text-amber-300' : 'text-red-400'">{{ ENDING_TITLES[h.ending]?.title }}</span>
              <span v-else class="text-stone-500 uppercase text-xs">{{ h.status }}</span>
            </td>
            <td class="py-2 pr-2 text-right font-crt text-lg">{{ h.score }}</td>
            <td class="py-2 pr-2 text-right">{{ h.rooms_completed }}/8</td>
            <td class="py-2 pr-2 text-right">{{ h.questions }}</td>
            <td class="py-2 pr-2 text-right">{{ h.hints }}</td>
            <td class="py-2 pr-2 text-right whitespace-nowrap">{{ formatDuration(h.duration_seconds) }}</td>
            <td class="py-2 text-right whitespace-nowrap">
              <NuxtLink v-if="h.status === 'won' || h.status === 'lost'" :to="`/certificate/${h.id}`" class="text-xs">Certificate</NuxtLink>
              <NuxtLink v-else-if="h.status === 'active' || h.status === 'paused'" to="/dashboard" class="text-xs">Continue</NuxtLink>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
