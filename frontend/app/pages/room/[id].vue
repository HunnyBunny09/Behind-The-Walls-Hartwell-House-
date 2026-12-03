<!-- A single room investigation: explore, inspect, ask, guess. -->
<script setup lang="ts">
import type { GameView, Inspectable, Lodger, RoomId } from '~/types/game'

definePageMeta({ middleware: 'auth', layout: 'game' })

const route = useRoute()
const g = useHartwellGame()
const audio = useHorrorAudio()
const roomId = computed(() => String(route.params.id) as RoomId)
useHead({ title: () => `${g.game.value?.room.name ?? 'Room'} — Hartwell House` })

const mode = ref<'ask' | 'guess'>('ask')
const input = ref('')
const hintDeferred = ref<Record<string, boolean>>({})
const inspectView = ref<{ label: string; text: string; clue?: string | null; item?: { name: string; icon: string; description: string } | null; sanityDelta?: number; points?: number; locked?: boolean } | null>(null)
const discovery = ref<{ secret: string; points: number; breakdown: { reason: string; points: number }[]; unlocked: RoomId[]; lodger: Lodger | null } | null>(null)
const entered = ref(false)

const QUICK = [
  'Is it alive?',
  'Is it made of metal?',
  'Is it something humans use?',
  'Can you hold it in one hand?',
  'Does it make a sound?',
  'Is it dangerous?',
  'Is it made of wood?',
  'Does it hang on a wall?',
  'Is it connected to the previous owner?'
]

// Make sure the server agrees we are standing in this room.
watch(
  () => g.game.value?.id,
  async (id) => {
    if (!id || entered.value) return
    entered.value = true
    if (g.game.value && g.game.value.current_room !== roomId.value && ['active'].includes(g.game.value.status)) {
      const v = await g.enterRoom(roomId.value)
      if (!v) await navigateTo('/map')
    }
  },
  { immediate: true }
)

const game = computed(() => g.game.value as GameView | null)
const room = computed(() => game.value?.room)
const playing = computed(() => game.value?.status === 'active' && !game.value?.pending_event)
const solved = computed(() => room.value?.status === 'completed')
const canAct = computed(() => playing.value && !g.busy.value && !solved.value)

watch(
  () => room.value?.must_guess,
  (must) => { if (must) mode.value = 'guess' },
  { immediate: true }
)

const showHint = computed(() => !!room.value?.hint.available && !hintDeferred.value[room.value.id] && playing.value)
watch(showHint, (v) => v && audio.play('whisper'))

const roomNames = computed(() => Object.fromEntries((game.value?.rooms || []).map((r) => [r.id, r.name])))
const roomLog = computed(() => (game.value?.log || []).filter((l) => l.room === roomId.value || l.room === null).slice(-60))

const submit = async () => {
  const text = input.value.trim()
  if (text.length < 2 || !canAct.value) return
  input.value = ''
  if (mode.value === 'ask') {
    await g.ask(text)
  } else {
    const v = await g.guess(text)
    const last = v?.last as { type: string; correct?: boolean; secret?: string; points?: number; breakdown?: { reason: string; points: number }[]; unlocked?: RoomId[]; lodger?: Lodger } | null
    if (last?.type === 'guess' && last.correct) {
      discovery.value = {
        secret: last.secret || '',
        points: last.points || 0,
        breakdown: last.breakdown || [],
        unlocked: last.unlocked || [],
        lodger: last.lodger || null
      }
    }
  }
}

const quick = async (q: string) => {
  mode.value = 'ask'
  if (canAct.value) await g.ask(q)
}

const inspect = async (id: string) => {
  const obj = room.value?.inspectables.find((o) => o.id === id) as Inspectable | undefined
  if (!obj || !game.value || game.value.status !== 'active') return
  if (obj.inspected) {
    inspectView.value = { label: obj.label, text: obj.result || '' }
    return
  }
  const v = await g.inspect(id)
  const last = v?.last as { type: string; label: string; text: string; clue: string | null; item: { name: string; icon: string; description: string } | null; sanity_delta: number; points: number; locked: boolean } | null
  if (last?.type === 'inspect') {
    inspectView.value = { label: last.label, text: last.text, clue: last.clue, item: last.item, sanityDelta: last.sanity_delta, points: last.points, locked: last.locked }
  }
}

const goMap = () => {
  discovery.value = null
  navigateTo('/map')
}

const whisper = async (accept: boolean) => {
  await g.answerWhisper(accept)
}
</script>

<template>
  <GameShell v-slot="{ game: gv }" show-room-counter>
    <div v-if="gv.current_room !== roomId" class="panel-decay p-6 text-center font-crt text-xl text-amber-400 animate-pulse">The door creaks open…</div>

    <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <!-- Left: the room itself -->
      <div class="lg:col-span-7 space-y-4">
        <RoomScene :room="gv.room" :disabled="gv.status !== 'active' || !!gv.pending_event || g.busy.value" :dark="gv.pending_event?.id === 'light_off'" @inspect="inspect" />

        <div class="panel-decay p-4 space-y-2 text-sm">
          <p class="text-stone-300 leading-relaxed">{{ gv.room.description }}</p>
          <div v-if="gv.room.clues.length" class="space-y-1">
            <div class="font-crt text-base text-amber-400 tracking-widest">CLUES FOUND HERE</div>
            <ul class="list-disc pl-5 text-amber-100/90 font-scratch">
              <li v-for="c in gv.room.clues" :key="c">{{ c }}</li>
            </ul>
          </div>
          <div v-if="gv.room.hint.state === 'accepted'" class="border border-red-900/60 bg-red-950/20 p-2 text-red-200 font-scratch">
            Her whisper: “{{ gv.room.hint.text }}”
          </div>
        </div>

        <!-- The true record: never corrupted, whatever the walls show. -->
        <details class="panel-decay p-4 text-sm" :open="gv.room.history.length > 0 && gv.room.history.length < 6">
          <summary class="cursor-pointer font-crt text-base text-stone-300 tracking-widest">
            QUESTION LEDGER ({{ gv.room.history.filter((h) => h.counted && h.kind === 'question').length }} asked here)
          </summary>
          <ol class="mt-2 space-y-1">
            <li v-for="(h, i) in gv.room.history" :key="h.id" class="flex justify-between gap-3 border-b border-stone-800/60 py-1">
              <span class="text-stone-300">
                <span class="text-stone-600 font-crt">{{ i + 1 }}.</span>
                {{ h.kind === 'guess' ? `Guess: ${h.question}` : h.question }}
                <span v-if="!h.counted" class="text-stone-600 text-xs">(not counted)</span>
              </span>
              <span class="font-crt text-base border px-1.5 shrink-0" :class="`badge-${h.answer}`">{{ h.answer }}</span>
            </li>
            <li v-if="!gv.room.history.length" class="text-stone-500 italic">No questions yet.</li>
          </ol>
        </details>
      </div>

      <!-- Right: the conversation -->
      <div class="lg:col-span-5 space-y-4">
        <ScratchWall :lines="roomLog" :tier="gv.sanity_tier" :loading="g.busy.value" />

        <div v-if="solved" class="panel-decay border-amber-800/60 p-4 space-y-3 text-center">
          <div class="font-crt text-lg text-amber-400 tracking-widest">SOLVED</div>
          <p class="font-scratch text-xl text-amber-100">It was the {{ gv.room.answer }}.</p>
          <p v-if="gv.room.lodger" class="text-xs text-stone-400 italic">It belonged to {{ gv.room.lodger.name }} ({{ gv.room.lodger.year }}).</p>
          <p class="text-xs text-stone-500">You can still search this room. Clues are no longer hidden here.</p>
          <NuxtLink to="/map" class="btn-horror btn-blood w-full block no-underline font-scratch text-lg">Choose your next room →</NuxtLink>
        </div>

        <div v-else class="panel-decay p-4 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex gap-2" role="tablist" aria-label="Action">
              <button
                role="tab"
                :aria-selected="mode === 'ask'"
                class="btn-horror text-xs"
                :class="{ 'border-amber-500 text-amber-200 bg-amber-950/30': mode === 'ask' }"
                :disabled="gv.room.must_guess"
                @click="mode = 'ask'"
              >
                Ask ({{ gv.room.questions_left }} left)
              </button>
              <button
                role="tab"
                :aria-selected="mode === 'guess'"
                class="btn-horror text-xs"
                :class="{ 'border-red-500 text-red-200 bg-red-950/30': mode === 'guess' }"
                @click="mode = 'guess'"
              >
                Final guess
              </button>
            </div>
            <button
              v-if="gv.room.hint.available && hintDeferred[gv.room.id]"
              class="btn-horror btn-blood text-xs"
              @click="hintDeferred[gv.room.id] = false"
            >
              She is whispering…
            </button>
          </div>

          <p v-if="gv.room.must_guess" class="text-sm text-red-300 font-scratch" role="alert">
            {{ gv.room.timer.expired ? 'The candle is out.' : 'No questions left.' }} You must name it now — a wrong guess here ends your stay.
          </p>
          <p v-else-if="mode === 'guess'" class="text-xs text-stone-400">
            A wrong guess costs 3 sanity, 2 points and one question.
          </p>

          <div v-if="mode === 'ask'" class="flex flex-wrap gap-1.5">
            <button
              v-for="q in QUICK"
              :key="q"
              :disabled="!canAct"
              class="text-xs px-2.5 py-1 bg-stone-900/90 border border-stone-700 text-stone-300 hover:border-amber-500/70 transition disabled:opacity-40"
              @click="quick(q)"
            >
              {{ q }}
            </button>
          </div>

          <form class="flex gap-2" @submit.prevent="submit">
            <label for="turn-input" class="sr-only">{{ mode === 'ask' ? 'Your yes/no question' : 'Your final guess' }}</label>
            <input
              id="turn-input"
              v-model="input"
              type="text"
              maxlength="200"
              autocomplete="off"
              :disabled="!canAct"
              :placeholder="mode === 'ask' ? 'Scratch a yes/no question into the wall…' : 'Name the hidden object…'"
              class="input-horror"
            />
            <button type="submit" :disabled="!canAct || input.trim().length < 2" class="btn-horror font-scratch px-5" :class="{ 'btn-blood': mode === 'guess' }">
              {{ mode === 'ask' ? 'Ask' : 'Guess' }}
            </button>
          </form>
        </div>

        <NuxtLink v-if="!solved" to="/map" class="text-xs text-stone-500 hover:text-stone-300 block text-center">
          View the house map
        </NuxtLink>
      </div>
    </div>

    <HintDialog
      v-if="showHint && gv.current_room === roomId"
      :busy="g.busy.value"
      @accept="whisper(true)"
      @refuse="whisper(false)"
      @later="hintDeferred[gv.room.id] = true"
    />
    <LoreModal
      v-if="inspectView"
      :label="inspectView.label"
      :text="inspectView.text"
      :clue="inspectView.clue"
      :item="inspectView.item"
      :sanity-delta="inspectView.sanityDelta"
      :points="inspectView.points"
      :locked="inspectView.locked"
      @close="inspectView = null"
    />
    <DiscoveryOverlay
      v-if="discovery && gv.status === 'active'"
      v-bind="discovery"
      :room-names="roomNames"
      :escape-ready="gv.escape_ready"
      @close="discovery = null"
      @map="goMap"
    />
  </GameShell>
</template>
