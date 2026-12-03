<!-- The explorable room: a drawn scene with clickable objects to inspect. -->
<script setup lang="ts">
import { ROOM_LOOK, ROOM_PROPS } from '~/composables/useHartwellGame'
import type { RoomDetail } from '~/types/game'

const props = defineProps<{ room: RoomDetail; disabled: boolean; dark?: boolean }>()
const emit = defineEmits<{ inspect: [id: string] }>()

const look = computed(() => ROOM_LOOK[props.room.id])
const shaking = ref<string | null>(null)

const click = (id: string) => {
  if (props.disabled) return
  shaking.value = id
  setTimeout(() => (shaking.value = null), 500)
  emit('inspect', id)
}

const costText = (c: number | null) => (c ? `${c > 0 ? '+' : ''}${c} sanity` : '')
</script>

<template>
  <section class="space-y-2" :aria-label="`${room.name} — objects you can inspect`">
    <div class="scene" :class="{ 'lights-out': dark }" :style="{ background: look.floor }">
      <div class="scene-wall" :class="`pattern-${look.pattern}`" :style="{ backgroundColor: look.wall }" />
      <div class="scene-floor" />
      <div class="scene-light" :style="{ background: `radial-gradient(ellipse at 50% 35%, ${look.glow}, transparent 65%)` }" />
      <div class="scene-fog" />

      <button
        v-for="obj in room.inspectables"
        :key="obj.id"
        type="button"
        class="hotspot"
        :class="{ 'is-done': obj.inspected, 'inspect-shake': shaking === obj.id }"
        :style="{
          left: `${ROOM_PROPS[obj.id]?.x ?? 0}%`,
          top: `${ROOM_PROPS[obj.id]?.y ?? 0}%`,
          width: `${ROOM_PROPS[obj.id]?.w ?? 10}%`,
          height: `${ROOM_PROPS[obj.id]?.h ?? 10}%`
        }"
        :disabled="disabled"
        :aria-label="`${obj.label}${obj.inspected ? ' (already searched)' : obj.locked ? ' (locked)' : ''}${obj.cost ? `, ${costText(obj.cost)}` : ''}`"
        @click="click(obj.id)"
      >
        <SceneProp v-if="ROOM_PROPS[obj.id]" :kind="ROOM_PROPS[obj.id]!.kind" :dim="obj.inspected" />
        <span class="hotspot-label">{{ obj.inspected ? '✓ ' : obj.locked ? '⛓ ' : '' }}{{ obj.label }}</span>
      </button>

      <div class="absolute left-3 bottom-2 right-3 flex justify-between items-end pointer-events-none">
        <span class="font-scratch text-xl md:text-2xl text-stone-200/90 drop-shadow">{{ room.name }}</span>
        <span class="font-crt text-sm text-stone-400/80 italic hidden sm:inline">"{{ room.atmosphere }}"</span>
      </div>
    </div>

    <!-- Keyboard / small-screen friendly list of the same objects -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
      <button
        v-for="obj in room.inspectables"
        :key="`list-${obj.id}`"
        class="btn-horror text-xs text-left flex items-center justify-between gap-2"
        :disabled="disabled"
        @click="click(obj.id)"
      >
        <span>
          <span v-if="obj.inspected" class="text-stone-500">✓ </span>
          <span v-else-if="obj.locked" class="text-stone-500">⛓ </span>
          {{ obj.label }}
        </span>
        <span v-if="obj.cost" class="font-crt text-sm" :class="obj.cost < 0 ? 'text-red-400' : 'text-emerald-400'">
          {{ obj.cost > 0 ? '+' : '' }}{{ obj.cost }}
        </span>
      </button>
    </div>
  </section>
</template>
