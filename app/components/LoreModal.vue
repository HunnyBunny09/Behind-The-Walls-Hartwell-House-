<!-- app/components/LoreModal.vue — the result of inspecting an object (text, clue, item) -->
<script setup lang="ts">
defineProps<{
  label: string
  text: string
  clue?: string | null
  item?: { name: string; icon: string; description: string } | null
  sanityDelta?: number
  points?: number
  locked?: boolean
}>()

const emit = defineEmits<{ close: [] }>()
</script>

<template>
  <div class="fixed inset-0 z-[55] bg-black/80 flex items-center justify-center p-4" role="dialog" aria-modal="true" :aria-label="label" @click.self="emit('close')">
    <div class="panel-decay lore-paper max-w-md w-full p-6 space-y-4">
      <div class="font-crt text-base text-amber-500/90 uppercase tracking-widest">{{ locked ? 'Locked' : 'You look closer' }}</div>
      <h3 class="font-scratch text-2xl text-stone-100">{{ label }}</h3>
      <p class="font-scratch text-sm text-stone-300 leading-relaxed italic">{{ text }}</p>

      <div v-if="clue" class="border border-amber-800/60 bg-amber-950/20 p-3">
        <div class="font-crt text-sm text-amber-400 tracking-widest">CLUE</div>
        <p class="font-scratch text-sm text-amber-100">{{ clue }}</p>
      </div>

      <div v-if="item" class="border border-stone-700 bg-black/40 p-3 flex gap-3 discovery-pop">
        <div class="text-3xl leading-none" aria-hidden="true">{{ item.icon }}</div>
        <div>
          <div class="font-crt text-sm text-amber-400 tracking-widest">ADDED TO YOUR POCKETS</div>
          <div class="text-stone-100 font-bold">{{ item.name }}</div>
          <p class="text-xs text-stone-400">{{ item.description }}</p>
        </div>
      </div>

      <div class="flex items-center justify-between pt-1">
        <span class="text-xs font-crt tracking-widest">
          <span v-if="sanityDelta" :class="sanityDelta < 0 ? 'text-red-400' : 'text-emerald-400'">
            {{ sanityDelta > 0 ? '+' : '' }}{{ sanityDelta }} SANITY
          </span>
          <span v-if="points" class="text-amber-300 ml-2">+{{ points }} PTS</span>
        </span>
        <button class="btn-horror text-xs px-4" autofocus @click="emit('close')">Step back</button>
      </div>
    </div>
  </div>
</template>
