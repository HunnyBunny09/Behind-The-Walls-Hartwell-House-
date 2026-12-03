<script setup lang="ts">
import { ENDING_TITLES, formatDuration } from '~/composables/useHartwellGame'
import type { Certificate } from '~/types/game'

const props = defineProps<{ cert: Certificate }>()

const info = computed(() => ENDING_TITLES[props.cert.ending] || { title: props.cert.ending, badge: '', good: false })
const good = computed(() => info.value.good)
const perfect = computed(() => props.cert.ending === 'front_door')
const issued = computed(() => new Date(props.cert.finished_at).toLocaleString())
</script>

<template>
  <article
    class="panel-decay max-w-2xl w-full mx-auto p-6 md:p-8 space-y-6"
    :class="{ 'certificate-torn': !perfect, 'bg-[#100b0a]': !good }"
    :aria-label="`Exit certificate: ${info.title}`"
  >
    <header class="flex flex-wrap items-start justify-between gap-3 border-b border-stone-700 pb-4">
      <div>
        <div class="font-crt text-lg text-stone-400">HARTWELL HOUSE · CERTIFICATE OF {{ good ? 'DEPARTURE' : 'RESIDENCE' }}</div>
        <h1 class="font-scratch text-3xl mt-1" :class="good ? 'text-stone-100' : 'text-red-300'">{{ info.title }}</h1>
        <div class="text-xs text-stone-500 mt-1">Issued {{ issued }}</div>
      </div>
      <div class="text-right">
        <div class="text-sm text-stone-300">{{ cert.username }}</div>
        <div
          class="font-crt text-2xl px-3 py-0.5 border mt-1"
          :class="good ? 'border-amber-500 text-amber-300 bg-amber-950/30' : 'border-red-700 text-red-500 bg-red-950/40'"
        >
          {{ cert.game_id }}
        </div>
        <div class="font-crt text-base mt-1" :class="good ? 'text-amber-500' : 'text-red-500'">{{ info.badge }}</div>
      </div>
    </header>

    <blockquote class="font-scratch text-lg italic border-l-2 pl-4" :class="good ? 'text-stone-200 border-amber-600' : 'text-red-200 border-red-800'">
      “{{ cert.final_words }}”
      <footer class="text-xs text-stone-500 not-italic mt-2">— The Landlady</footer>
    </blockquote>

    <div v-if="cert.lodger" class="text-sm text-stone-400 italic font-scratch">
      Your name is written beneath {{ cert.lodger.name }} ({{ cert.lodger.year }}) in the ledger. {{ cert.lodger.fate }}
    </div>

    <div class="grid grid-cols-2 sm:grid-cols-3 gap-3 text-center">
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">FINAL SCORE</div>
        <div class="font-crt text-3xl text-amber-400">{{ cert.score }}</div>
      </div>
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">QUESTIONS USED</div>
        <div class="font-crt text-3xl text-stone-200">{{ cert.questions }}</div>
      </div>
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">WHISPERS TAKEN</div>
        <div class="font-crt text-3xl" :class="cert.hints ? 'text-red-400' : 'text-stone-200'">{{ cert.hints }}</div>
      </div>
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">TIME SURVIVED</div>
        <div class="font-crt text-2xl text-stone-200">{{ formatDuration(cert.duration_seconds) }}</div>
      </div>
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">ROOMS SOLVED</div>
        <div class="font-crt text-3xl text-stone-200">{{ cert.rooms_completed.length }}/8</div>
      </div>
      <div class="bg-black/50 border border-stone-800 p-3">
        <div class="text-xs text-stone-400">RUN RANK</div>
        <div class="font-crt text-3xl text-stone-200">#{{ cert.leaderboard_position }}<span class="text-base text-stone-500"> / {{ cert.total_runs }}</span></div>
      </div>
    </div>

    <div class="grid sm:grid-cols-2 gap-4 text-sm">
      <div>
        <div class="font-crt text-base text-stone-400 tracking-widest">ROOMS VISITED</div>
        <p class="text-stone-300">{{ cert.rooms_visited.join(' · ') || '—' }}</p>
        <div class="font-crt text-base text-stone-400 tracking-widest mt-3">OBJECTS NAMED</div>
        <ul class="text-stone-300">
          <li v-for="r in cert.rooms_completed" :key="r.name">{{ r.name }} — <span class="text-amber-200">{{ r.answer }}</span> (+{{ r.score }})</li>
          <li v-if="!cert.rooms_completed.length" class="text-stone-500">None.</li>
        </ul>
      </div>
      <div>
        <div class="font-crt text-base text-stone-400 tracking-widest">FINAL SANITY</div>
        <p :class="cert.sanity <= 4 ? 'text-red-400' : 'text-stone-300'">{{ cert.sanity }}/20 · {{ cert.wrong_guesses }} wrong guesses</p>
        <div class="font-crt text-base text-stone-400 tracking-widest mt-3">CARRIED OUT</div>
        <p class="text-stone-300">{{ cert.items.join(', ') || 'Nothing.' }}</p>
      </div>
    </div>

    <details class="text-xs text-stone-400">
      <summary class="cursor-pointer font-crt text-base tracking-widest">SCORE LEDGER</summary>
      <ul class="mt-2 divide-y divide-stone-800/70 border border-stone-800">
        <li v-for="(s, i) in cert.score_breakdown" :key="i" class="flex justify-between px-3 py-1">
          <span>{{ s.reason }}</span><span class="font-crt text-base" :class="s.points < 0 ? 'text-red-400' : 'text-amber-300'">{{ s.points > 0 ? '+' : '' }}{{ s.points }}</span>
        </li>
      </ul>
    </details>
  </article>
</template>
