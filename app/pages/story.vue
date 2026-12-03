<!-- Game introduction / story. Entering creates the run on the server. -->
<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useHead({ title: 'The Invitation — Hartwell House' })

const route = useRoute()
const { player } = useAuth()
const g = useHartwellGame()
const audio = useHorrorAudio()
const confirmOpen = ref(false)

// A run created a moment ago from the dashboard ("abandon & start over").
const freshRun = computed(() => route.query.fresh === '1' && g.game.value?.status === 'active' && g.game.value.total_questions === 0)

const begin = async () => {
  audio.initAudio()
  audio.play('door')
  if (freshRun.value && g.game.value) {
    await navigateTo('/room/foyer')
    return
  }
  const res = await g.startNew(false)
  if (res === 'conflict') {
    confirmOpen.value = true
  } else if (res) {
    await navigateTo('/room/foyer')
  }
}

const resume = async () => {
  confirmOpen.value = false
  await g.loadCurrent()
  if (g.game.value?.status === 'paused') await g.resume()
  if (g.game.value) await navigateTo(`/room/${g.game.value.current_room}`)
}

const abandon = async () => {
  const res = await g.startNew(true)
  confirmOpen.value = false
  if (res && res !== 'conflict') await navigateTo('/room/foyer')
}
</script>

<template>
  <div class="space-y-5">
    <EntryGate :username="player?.username || 'Guest'" :game-id="player?.game_id || 'SOUL-?????'" :busy="g.busy.value" @begin="begin" />
    <p v-if="g.error.value && !confirmOpen" class="text-center text-sm text-red-400" role="alert">{{ g.error.value }}</p>
    <RulesPanel />
    <ConfirmRunDialog v-if="confirmOpen" :busy="g.busy.value" @resume="resume" @abandon="abandon" @cancel="confirmOpen = false" />
  </div>
</template>
