<!-- The story / introduction. Emits `begin` when the player chooses to enter. -->
<script setup lang="ts">
defineProps<{ username: string; gameId: string; busy?: boolean; hasRun?: boolean }>()
const emit = defineEmits<{ begin: [] }>()

const skip = ref(false)

const PROLOGUE = [
  'The invitation arrived addressed to a name that is almost yours.',
  'Hartwell House stopped taking guests long ago. It never stopped keeping them.',
  'Mrs. Hartwell never turned anyone away. If you could not pay, she asked only that you play her game: twenty questions about something she had hidden in the house.',
  'Those who failed were never seen again. Mrs. Hartwell has been dead for decades. The house still hosts the game.',
  'It controls the doors, the lights, the sounds. It watches. It answers. Eight rooms, eight hidden things.',
  'Find every one, keep your mind, and the front door may let you go.',
  'The door locks behind you. Supper is ready.'
]

const STEP = 1.8
const delayFor = (i: number) => (skip.value ? '0s' : `${i * STEP}s`)
const durationFor = () => (skip.value ? '0.2s' : undefined)
</script>

<template>
  <div class="flex items-center justify-center p-2 md:p-6">
    <div class="panel-decay max-w-2xl w-full p-6 md:p-8 space-y-6 relative">
      <div class="font-crt text-lg uppercase tracking-widest text-amber-500/80">HARTWELL BOARDING HOUSE — EST. 1889</div>

      <div class="space-y-4 min-h-[18rem]">
        <p
          v-for="(line, i) in PROLOGUE"
          :key="`${i}-${skip}`"
          class="prologue-line font-scratch leading-relaxed"
          :class="i === 0 ? 'text-2xl md:text-3xl text-stone-100' : 'text-base text-stone-300'"
          :style="{ animationDelay: delayFor(i), animationDuration: durationFor() }"
        >
          {{ line }}
        </p>
      </div>

      <div
        :key="`form-${skip}`"
        class="prologue-line border-t border-stone-800 pt-6 space-y-4"
        :style="{ animationDelay: delayFor(PROLOGUE.length), animationDuration: durationFor() }"
      >
        <p class="font-scratch text-stone-300">
          The ledger already bears your name: <span class="text-amber-300">{{ username }}</span>,
          guest <span class="font-crt text-lg text-red-400">{{ gameId }}</span>.
        </p>
        <div class="flex flex-wrap items-center justify-between gap-4">
          <span class="text-xs text-stone-500">Entering enables sound. Use headphones. You can mute at any time.</span>
          <button class="btn-horror btn-blood font-scratch text-lg px-6" :disabled="busy" @click="emit('begin')">
            {{ hasRun ? 'Return to the house →' : 'Enter the house →' }}
          </button>
        </div>
      </div>

      <button v-if="!skip" class="absolute top-3 right-4 text-xs text-stone-600 hover:text-stone-300 transition" @click="skip = true">
        skip ›
      </button>
    </div>
  </div>
</template>
