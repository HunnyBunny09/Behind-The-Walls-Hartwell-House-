<!-- app/components/EventModal.vue — an encounter chosen and resolved by the server -->
<script setup lang="ts">
import type { PendingEvent } from '~/types/game'

defineProps<{
  event: PendingEvent
  busy?: boolean
}>()

const emit = defineEmits<{
  choose: [choiceId: string]
}>()
</script>

<template>
  <div class="fixed inset-0 z-[60] bg-black/85 flex items-center justify-center p-4" role="dialog" aria-modal="true" :aria-label="event.title">
    <div class="panel-decay max-w-md w-full p-6 space-y-4 modal-in">
      <div class="font-crt text-base text-red-400 uppercase tracking-widest">The House Stirs</div>
      <h3 class="font-scratch text-2xl text-stone-100">{{ event.title }}</h3>
      <p class="text-sm text-stone-300 leading-relaxed">{{ event.description }}</p>

      <div class="space-y-2.5 pt-2">
        <button
          v-for="choice in event.choices"
          :key="choice.id"
          class="btn-horror w-full text-left"
          :disabled="busy"
          @click="emit('choose', choice.id)"
        >
          <div class="font-bold text-amber-200">{{ choice.label }}</div>
          <div class="text-xs text-stone-400">{{ choice.subtext }}</div>
        </button>
      </div>
    </div>
  </div>
</template>
