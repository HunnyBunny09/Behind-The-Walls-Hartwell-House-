<script setup lang="ts">
// The narrative feed. At low sanity the PRESENTATION becomes unreliable (words
// flicker, swap and smear), but the underlying log is never altered — the true
// record is always available in the room's question ledger and to screen readers.
import type { LogLine, SanityTier } from '~/types/game'

const props = defineProps<{
  lines: LogLine[]
  tier: SanityTier
  loading: boolean
  title?: string
}>()

const wall = ref<HTMLElement | null>(null)
const typed = ref('')
const typingId = ref<number | null>(null)
let typer: ReturnType<typeof setInterval> | null = null

const SWAPS: Record<string, string> = { YES: 'NO', NO: 'YES', SOMETIMES: 'ALWAYS', UNSURE: 'SHE KNOWS' }
const WHISPERS = ['let me out', 'behind you', 'she is listening', 'you were here before', 'count the doors']

// Deterministic per-line so the wall doesn't reshuffle on every render.
const corrupt = (line: LogLine) => {
  const chance = props.tier === 'critical' ? 0.45 : props.tier === 'low' ? 0.22 : 0
  const roll = ((line.id * 9301 + 49297) % 233280) / 233280
  if (!chance || roll > chance || line.who === 'you') return null
  if (line.answer && SWAPS[line.answer]) return { badge: SWAPS[line.answer], text: line.text }
  return { badge: null, text: `${line.text} …${WHISPERS[line.id % WHISPERS.length]}…` }
}

watch(
  () => props.lines.length,
  () => {
    nextTick(() => {
      if (wall.value) wall.value.scrollTop = wall.value.scrollHeight
    })
    const last = props.lines[props.lines.length - 1]
    if (typer) clearInterval(typer)
    if (last && last.who === 'host' && last.id !== typingId.value) {
      typingId.value = last.id
      typed.value = ''
      let i = 0
      const speed = props.tier === 'critical' || props.tier === 'low' ? 14 : 22
      typer = setInterval(() => {
        typed.value += last.text[i] || ''
        i++
        if (i >= last.text.length && typer) clearInterval(typer)
      }, speed)
    }
  },
  { immediate: true }
)
onUnmounted(() => typer && clearInterval(typer))
</script>

<template>
  <div class="panel-decay flex flex-col h-[360px] md:h-[420px]">
    <div class="flex items-center justify-between px-4 py-2.5 border-b border-stone-800">
      <span class="font-scratch text-base text-stone-300">{{ title || 'Scratches on the Plaster' }}</span>
      <span v-if="tier === 'low' || tier === 'critical'" class="font-crt text-sm text-red-500 animate-pulse">THE WALLS ARE SHIFTING</span>
    </div>

    <div ref="wall" class="flex-1 overflow-y-auto p-4 space-y-3 text-sm" aria-live="polite">
      <div
        v-for="(item, idx) in lines"
        :key="item.id"
        class="leading-relaxed"
        :class="{
          'text-stone-400 pl-3 border-l-2 border-stone-700': item.who === 'you',
          'text-amber-100 font-scratch text-base scratched-text': item.who === 'host',
          'text-amber-500/80 text-xs italic bg-amber-950/15 p-2 border border-amber-900/40': item.who === 'system'
        }"
      >
        <div class="text-[10px] uppercase tracking-widest opacity-60 mb-0.5 flex items-center gap-2">
          {{ item.who === 'you' ? 'You' : item.who === 'host' ? 'The Landlady' : 'Observation' }}
          <span
            v-if="item.answer"
            class="font-crt text-sm border px-1.5 not-italic"
            :class="`badge-${corrupt(item)?.badge || item.answer}`"
          >{{ corrupt(item)?.badge || item.answer }}</span>
        </div>
        <span class="sr-only">{{ item.answer ? `Answer: ${item.answer}. ` : '' }}{{ item.text }}</span>
        <span aria-hidden="true">
          <template v-if="idx === lines.length - 1 && item.who === 'host' && typingId === item.id && typed.length < item.text.length">
            {{ typed }}<span class="type-cursor">_</span>
          </template>
          <template v-else-if="corrupt(item)">
            <span class="corrupt-text">{{ corrupt(item)!.text }}</span>
          </template>
          <template v-else>{{ item.text }}</template>
        </span>
      </div>

      <div v-if="loading" class="font-crt text-lg text-amber-400/80 animate-pulse">Something scratches back inside the wall…</div>
    </div>
  </div>
</template>
