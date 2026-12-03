<script setup lang="ts">
import type { LeaderboardResponse } from '~/types/game'

useHead({ title: 'Leaderboard — Hartwell House' })
const { fetchMe } = useAuth()
await fetchMe()

const category = ref<'total' | 'best'>('total')
const { data, pending, error, refresh } = await useAsyncData(
  'hh_leaderboard',
  () => api<LeaderboardResponse>('/leaderboard', { query: { category: category.value } }),
  { watch: [category] }
)
</script>

<template>
  <section class="panel-decay p-5 md:p-6 space-y-4">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <div class="font-crt text-lg text-amber-500/80 tracking-widest">THE LEDGER OF LODGERS</div>
        <h1 class="font-scratch text-3xl text-stone-100">Leaderboard</h1>
      </div>
      <div class="flex gap-2" role="tablist" aria-label="Category">
        <button role="tab" :aria-selected="category === 'total'" class="btn-horror text-xs" :class="{ 'border-amber-500 text-amber-200': category === 'total' }" @click="category = 'total'">
          All-time cumulative
        </button>
        <button role="tab" :aria-selected="category === 'best'" class="btn-horror text-xs" :class="{ 'border-amber-500 text-amber-200': category === 'best' }" @click="category = 'best'">
          Best single game
        </button>
      </div>
    </div>

    <p v-if="error" class="text-sm text-red-400" role="alert">
      The ledger could not be read. <button class="underline" @click="refresh()">Try again</button>
    </p>
    <p v-else-if="pending" class="font-crt text-xl text-amber-400/80 animate-pulse">Turning the pages…</p>
    <template v-else-if="data">
      <p v-if="!data.entries.length" class="text-sm text-stone-400 italic">No one has finished a stay yet. The first page is waiting for you.</p>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left font-crt text-base text-stone-400 border-b border-stone-700">
              <th class="py-2 pr-2">Rank</th>
              <th class="py-2 pr-2">Lodger</th>
              <th class="py-2 pr-2">Game ID</th>
              <th class="py-2 pr-2 text-right">{{ category === 'total' ? 'Total score' : 'Best score' }}</th>
              <th class="py-2 pr-2 text-right">Rooms solved</th>
              <th class="py-2 text-right">{{ category === 'total' ? 'Best game' : 'Total score' }}</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="e in data.entries"
              :key="e.game_id"
              class="border-b border-stone-800/70"
              :class="e.is_me ? 'bg-amber-950/30 text-amber-200 font-bold' : 'text-stone-300'"
            >
              <td class="py-2 pr-2 font-crt text-lg">#{{ e.rank }}</td>
              <td class="py-2 pr-2">{{ e.username }}<span v-if="e.is_me" class="text-xs text-amber-400"> (you)</span></td>
              <td class="py-2 pr-2 font-crt text-base text-red-400/90">{{ e.game_id }}</td>
              <td class="py-2 pr-2 text-right font-crt text-lg">{{ e.score }}</td>
              <td class="py-2 pr-2 text-right">{{ e.rooms_completed }}</td>
              <td class="py-2 text-right">{{ category === 'total' ? e.best_score : e.total_score }}</td>
            </tr>
            <tr v-if="data.me && !data.me_in_top" class="bg-amber-950/30 text-amber-200 font-bold">
              <td class="py-2 pr-2 font-crt text-lg">#{{ data.me.rank }}</td>
              <td class="py-2 pr-2">{{ data.me.username }} <span class="text-xs">(you)</span></td>
              <td class="py-2 pr-2 font-crt text-base">{{ data.me.game_id }}</td>
              <td class="py-2 pr-2 text-right font-crt text-lg">{{ data.me.score }}</td>
              <td class="py-2 pr-2 text-right">{{ data.me.rooms_completed }}</td>
              <td class="py-2 text-right">{{ category === 'total' ? data.me.best_score : data.me.total_score }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="text-xs text-stone-500">
        Top 10 of {{ data.players_ranked }} lodgers. Only finished stays count (abandoned runs never do). {{ data.tie_rule }}
      </p>
    </template>
  </section>
</template>
