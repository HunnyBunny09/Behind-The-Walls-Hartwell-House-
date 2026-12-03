<!-- Interactive house map: choose your next room. -->
<script setup lang="ts">
import type { RoomId } from '~/types/game'

definePageMeta({ middleware: 'auth', layout: 'game' })
useHead({ title: 'The House — Hartwell House' })

const g = useHartwellGame()
const escaping = ref(false)

const go = async (room: RoomId) => {
  const v = await g.enterRoom(room)
  if (v) await navigateTo(`/room/${room}`)
}

const hasLease = computed(() => !!g.game.value?.inventory.some((i) => i.id === 'hartwell_lease'))

const doEscape = async () => {
  const v = await g.escape()
  escaping.value = false
  if (!v) return
  // GameShell navigates to the ending once the server reports the result.
}
</script>

<template>
  <GameShell v-slot="{ game }">
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-7 space-y-4">
        <HouseMap :rooms="game.rooms" :current-room="game.current_room" :disabled="game.status !== 'active' || g.busy.value" @select-room="go" />

        <div v-if="game.escape_ready" class="panel-decay border-red-900 p-5 space-y-3 text-center">
          <div class="font-crt text-xl text-red-400 tracking-[0.3em]">THE FRONT DOOR IS LISTENING</div>
          <p class="text-sm text-stone-300">Every room has given up its secret. You may try to leave.</p>
          <p v-if="!hasLease" class="text-xs text-stone-500">Somewhere under the roof, a chest still holds the Hartwell Lease…</p>
          <button class="btn-horror btn-blood font-scratch text-xl" :disabled="g.busy.value" @click="escaping = true">Approach the front door</button>
        </div>
      </div>

      <div class="lg:col-span-5 space-y-4">
        <div class="panel-decay p-4 space-y-2">
          <div class="font-crt text-base text-stone-400 tracking-widest">YOU ARE IN</div>
          <div class="font-scratch text-2xl text-stone-100">{{ game.room.name }}</div>
          <p class="text-sm text-stone-400">{{ game.room.description }}</p>
          <NuxtLink :to="`/room/${game.current_room}`" class="btn-horror w-full block text-center no-underline">Return to the {{ game.room.name }}</NuxtLink>
        </div>
        <div class="panel-decay p-4 space-y-2">
          <div class="flex justify-between items-center">
            <div class="font-crt text-base text-stone-400 tracking-widest">POCKETS</div>
            <NuxtLink to="/inventory" class="text-xs">Open inventory</NuxtLink>
          </div>
          <InventoryList :items="game.inventory" compact />
        </div>
        <ScratchWall :lines="game.log.slice(-40)" :tier="game.sanity_tier" :loading="g.busy.value" title="What the house has said" />
      </div>
    </div>

    <EscapeSequence v-if="escaping" :has-lease="hasLease" :busy="g.busy.value" @confirm="doEscape" @cancel="escaping = false" />
  </GameShell>
</template>
