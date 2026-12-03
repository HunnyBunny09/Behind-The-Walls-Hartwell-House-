<script setup lang="ts">
import { ROOM_LAYOUT, ROOM_LOOK } from '~/composables/useHartwellGame'
import type { RoomId, RoomSummary } from '~/types/game'

const props = defineProps<{
  rooms: RoomSummary[]
  currentRoom: RoomId
  disabled: boolean
}>()

const emit = defineEmits<{ selectRoom: [room: RoomId] }>()

const byId = computed(() => Object.fromEntries(props.rooms.map((r) => [r.id, r])) as Record<RoomId, RoomSummary>)
const links = computed(() => props.rooms.flatMap((r) => r.unlocks.map((to) => [r.id, to] as [RoomId, RoomId])))
const tokenPos = computed(() => ROOM_LAYOUT[props.currentRoom])
const layoutFor = (id: RoomId) => ROOM_LAYOUT[id]

const canEnter = (r: RoomSummary) => !props.disabled && r.status !== 'locked' && r.id !== props.currentRoom

const roomClass = (r: RoomSummary) => {
  if (r.id === props.currentRoom) return 'room-rect room-current'
  if (r.status === 'locked') return 'room-rect room-locked'
  if (r.status === 'completed') return 'room-rect room-visited'
  return 'room-rect room-reachable'
}

const statusLabel = (r: RoomSummary) =>
  r.id === props.currentRoom ? 'You are here' : { locked: 'Locked', unlocked: 'Unlocked', active: 'In progress', completed: 'Solved' }[r.status]

const onRoom = (r: RoomSummary) => {
  if (canEnter(r)) emit('selectRoom', r.id)
}
</script>

<template>
  <div class="panel-decay p-4 space-y-3">
    <div class="flex items-center justify-between border-b border-stone-800 pb-2">
      <h2 class="font-scratch text-lg text-amber-400/90">The House</h2>
      <span class="font-crt text-base text-stone-400">
        SOLVED {{ rooms.filter((r) => r.status === 'completed').length }}/8
      </span>
    </div>

    <svg viewBox="0 0 500 340" class="w-full select-none" role="group" aria-label="House map">
      <defs>
        <radialGradient id="candleGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="rgba(255, 180, 80, 0.45)" />
          <stop offset="100%" stop-color="rgba(255, 180, 80, 0)" />
        </radialGradient>
      </defs>

      <g>
        <line
          v-for="[a, b] in links"
          :key="`${a}-${b}`"
          :x1="layoutFor(a).cx"
          :y1="layoutFor(a).cy"
          :x2="layoutFor(b).cx"
          :y2="layoutFor(b).cy"
          :class="byId[a]?.status === 'completed' ? 'corridor corridor-active' : 'corridor'"
        />
      </g>

      <g
        v-for="room in rooms"
        :key="room.id"
        :tabindex="canEnter(room) ? 0 : -1"
        role="button"
        :aria-disabled="!canEnter(room)"
        :aria-label="`${room.name}: ${statusLabel(room)}`"
        @click="onRoom(room)"
        @keydown.enter.prevent="onRoom(room)"
        @keydown.space.prevent="onRoom(room)"
      >
        <rect
          :x="layoutFor(room.id).x"
          :y="layoutFor(room.id).y"
          :width="layoutFor(room.id).w"
          :height="layoutFor(room.id).h"
          rx="3"
          :class="roomClass(room)"
          :style="room.status === 'locked' ? 'cursor:not-allowed' : ''"
        />
        <text :x="layoutFor(room.id).x + 10" :y="layoutFor(room.id).y + 20" class="room-label">
          {{ ROOM_LOOK[room.id].icon }} {{ room.name }}
        </text>
        <text :x="layoutFor(room.id).x + 10" :y="layoutFor(room.id).y + layoutFor(room.id).h - 10" class="room-sublabel">
          {{ statusLabel(room)?.toUpperCase() }}{{ room.status === 'completed' ? ` · +${room.room_score}` : '' }}
        </text>
        <text
          v-if="room.status === 'locked'"
          :x="layoutFor(room.id).x + layoutFor(room.id).w - 22"
          :y="layoutFor(room.id).y + 22"
          class="lore-marker"
          style="fill:#6b5f50"
        >⛓</text>
        <text
          v-else-if="room.status === 'completed'"
          :x="layoutFor(room.id).x + layoutFor(room.id).w - 20"
          :y="layoutFor(room.id).y + 22"
          class="lore-marker"
        >✦</text>
      </g>

      <g class="token" :style="{ transform: `translate(${tokenPos.cx}px, ${tokenPos.cy}px)` }">
        <circle r="26" fill="url(#candleGlow)" class="token-aura" />
        <g class="token-body">
          <path d="M-7 14 L-5 -2 Q0 -7 5 -2 L7 14 Q0 10 -7 14 Z" fill="#3a2f26" stroke="#8a755a" stroke-width="1" />
          <circle cy="-6" r="4.5" fill="#e6d9bf" />
          <rect x="6" y="0" width="2.5" height="6" fill="#d9c9a8" />
          <circle class="flame" cx="7.2" cy="-2.2" r="2" fill="#ffb347" />
        </g>
      </g>
    </svg>

    <ul class="flex flex-wrap gap-x-4 gap-y-1 text-[11px] font-crt tracking-wide text-stone-400" aria-label="Legend">
      <li><span class="inline-block w-3 h-3 align-middle mr-1 border border-amber-500 bg-amber-900/50" /> Current</li>
      <li><span class="inline-block w-3 h-3 align-middle mr-1 border border-dashed border-amber-500" /> Unlocked</li>
      <li><span class="inline-block w-3 h-3 align-middle mr-1 border border-stone-500 bg-stone-700" /> Solved (revisit)</li>
      <li><span class="inline-block w-3 h-3 align-middle mr-1 border border-stone-800 bg-black" /> Locked</li>
    </ul>
  </div>
</template>

<style scoped>
.room-locked {
  fill: rgba(8, 7, 6, 0.95);
  stroke: #241d18;
  opacity: 0.7;
}
</style>
