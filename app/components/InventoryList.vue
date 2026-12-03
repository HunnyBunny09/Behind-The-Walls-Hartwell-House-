<script setup lang="ts">
import type { InventoryItem } from '~/types/game'

defineProps<{ items: InventoryItem[]; compact?: boolean }>()
const fmt = (iso: string) => new Date(iso).toLocaleString()
</script>

<template>
  <div>
    <p v-if="!items.length" class="text-sm text-stone-500 italic">Your pockets are empty. Inspect the rooms — the house hides things.</p>
    <ul v-else class="grid gap-3" :class="compact ? 'grid-cols-1' : 'grid-cols-1 sm:grid-cols-2'">
      <li v-for="item in items" :key="item.id" class="border border-stone-800 bg-black/40 p-3 flex gap-3">
        <div class="w-12 h-12 shrink-0 flex items-center justify-center text-2xl border border-stone-700 bg-stone-950" aria-hidden="true">
          {{ item.icon }}
        </div>
        <div class="min-w-0">
          <div class="text-stone-100 font-bold">{{ item.name }}</div>
          <p v-if="!compact" class="text-xs text-stone-400 leading-relaxed">{{ item.description }}</p>
          <div class="font-crt text-sm text-stone-500 mt-1">Found in the {{ item.room_name }}<span v-if="!compact"> · {{ fmt(item.discovered_at) }}</span></div>
        </div>
      </li>
    </ul>
  </div>
</template>
