<script setup lang="ts">
definePageMeta({ middleware: 'auth', layout: 'game' })
useHead({ title: 'Inventory — Hartwell House' })
const g = useHartwellGame()
const roomName = (id: string) => g.game.value?.rooms.find((r) => r.id === id)?.name ?? id
</script>

<template>
  <GameShell v-slot="{ game }">
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <section class="lg:col-span-7 panel-decay p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h1 class="font-scratch text-2xl text-amber-400/90">Your pockets</h1>
          <NuxtLink :to="`/room/${game.current_room}`" class="btn-horror text-xs no-underline">Back to the {{ game.room.name }}</NuxtLink>
        </div>
        <InventoryList :items="game.inventory" />
      </section>
      <section class="lg:col-span-5 panel-decay p-5 space-y-3">
        <h2 class="font-scratch text-xl text-amber-400/90">Discoveries</h2>
        <p v-if="!game.discoveries.length" class="text-sm text-stone-500 italic">You have not searched anything yet.</p>
        <ul class="space-y-3 max-h-[60vh] overflow-y-auto pr-1">
          <li v-for="d in game.discoveries" :key="d.id" class="border-l-2 border-stone-700 pl-3 text-sm">
            <div class="font-crt text-sm text-stone-500">{{ roomName(d.room) }}</div>
            <p class="text-stone-300 font-scratch">{{ d.text }}</p>
            <p v-if="d.clue" class="text-amber-200/90 text-xs mt-1">Clue: {{ d.clue }}</p>
          </li>
        </ul>
      </section>
    </div>
  </GameShell>
</template>
