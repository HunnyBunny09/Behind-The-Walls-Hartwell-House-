<!-- Shown when a room's hidden object is identified (data computed by the server) -->
<script setup lang="ts">
import type { Lodger, RoomId } from '~/types/game'

defineProps<{
  secret: string
  points: number
  breakdown: { reason: string; points: number }[]
  unlocked: RoomId[]
  lodger: Lodger | null
  roomNames: Record<string, string>
  escapeReady: boolean
}>()
const emit = defineEmits<{ close: []; map: [] }>()
</script>

<template>
  <div class="fixed inset-0 z-[65] bg-black/90 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Mystery solved">
    <div class="panel-decay max-w-lg w-full p-7 space-y-5 discovery-pop border-amber-700/70 text-center">
      <div class="font-crt text-lg text-amber-500 tracking-[0.3em]">THE HOUSE GIVES IT UP</div>
      <h2 class="font-scratch text-4xl text-amber-200 uppercase">{{ secret }}</h2>
      <p v-if="lodger" class="font-scratch text-sm text-stone-400 italic">
        It belonged to {{ lodger.name }}, lodger of {{ lodger.year }}. {{ lodger.fate }}
      </p>

      <div class="text-left border border-stone-800 bg-black/40 divide-y divide-stone-800/70">
        <div v-for="b in breakdown" :key="b.reason" class="flex justify-between px-3 py-1.5 text-sm">
          <span class="text-stone-300">{{ b.reason }}</span>
          <span class="font-crt text-lg text-amber-300">+{{ b.points }}</span>
        </div>
        <div class="flex justify-between px-3 py-2 text-sm">
          <span class="text-stone-100 font-bold">Room total</span>
          <span class="font-crt text-xl text-amber-200">+{{ points }}</span>
        </div>
      </div>

      <p v-if="unlocked.length" class="text-sm text-stone-300">
        Doors unlock somewhere in the house:
        <span class="text-amber-300">{{ unlocked.map((r) => roomNames[r] || r).join(', ') }}</span>
      </p>
      <p v-if="escapeReady" class="font-scratch text-red-300">Every room has spoken. The front door is listening.</p>

      <div class="flex flex-col sm:flex-row gap-3 justify-center pt-1">
        <button class="btn-horror btn-blood font-scratch text-lg" autofocus @click="emit('map')">
          {{ escapeReady ? 'Go to the front door →' : 'Choose your next room →' }}
        </button>
        <button class="btn-horror" @click="emit('close')">Stay here</button>
      </div>
    </div>
  </div>
</template>
