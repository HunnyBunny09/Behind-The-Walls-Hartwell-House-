<!-- Landing page -->
<script setup lang="ts">
const { player, fetchMe } = useAuth()
onMounted(() => fetchMe())
</script>

<template>
  <div class="space-y-6">
    <section class="panel-decay p-8 md:p-12 text-center space-y-6 relative overflow-hidden">
      <div class="absolute inset-0 pointer-events-none bg-[radial-gradient(ellipse_at_50%_20%,rgba(212,140,56,0.12),transparent_60%)]" />
      <div class="font-crt text-lg tracking-[0.4em] text-amber-500/80">EST. 1889 · NO VACANCIES · NO DEPARTURES</div>
      <h1 class="font-scratch text-5xl md:text-7xl text-stone-100 tracking-wide">HARTWELL HOUSE</h1>
      <p class="font-scratch text-xl text-red-300/90">The Twenty Questions</p>
      <p class="max-w-xl mx-auto text-stone-300 leading-relaxed">
        An invitation. A boarding house that should be empty. A landlady who died decades ago and still wants to play.
        Eight rooms, each hiding something. Twenty questions each. Lose your mind, and you stay for supper — forever.
      </p>
      <div class="flex flex-wrap justify-center gap-3 pt-2">
        <template v-if="player">
          <NuxtLink to="/dashboard" class="btn-horror btn-blood font-scratch text-lg no-underline">Return to the house →</NuxtLink>
        </template>
        <template v-else>
          <NuxtLink to="/register" class="btn-horror btn-blood font-scratch text-lg no-underline">Accept the invitation</NuxtLink>
          <NuxtLink to="/login" class="btn-horror font-scratch text-lg no-underline">I have been here before</NuxtLink>
        </template>
        <NuxtLink to="/leaderboard" class="btn-horror font-scratch text-lg no-underline">Ledger of lodgers</NuxtLink>
      </div>
    </section>

    <section class="grid md:grid-cols-3 gap-4">
      <div class="panel-decay p-5 space-y-2">
        <div class="font-crt text-xl text-amber-400">EXPLORE</div>
        <p class="text-sm text-stone-400">Walk a decaying Victorian house room by room. Inspect what you find. Some things want to be found.</p>
      </div>
      <div class="panel-decay p-5 space-y-2">
        <div class="font-crt text-xl text-amber-400">ASK</div>
        <p class="text-sm text-stone-400">Twenty questions per room. The house answers honestly. That is the worst part.</p>
      </div>
      <div class="panel-decay p-5 space-y-2">
        <div class="font-crt text-xl text-red-400">SURVIVE</div>
        <p class="text-sm text-stone-400">Your sanity carries from room to room. The lower it falls, the less you can trust what you see.</p>
      </div>
    </section>
    <p class="text-center text-xs text-stone-600">Contains flickering lights, sudden sounds and disturbing imagery. A reduced-effects option is in the pause menu.</p>
  </div>
</template>
