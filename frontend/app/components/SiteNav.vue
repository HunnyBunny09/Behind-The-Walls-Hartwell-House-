<script setup lang="ts">
const { player, logout } = useAuth()
const setup = useSetup()
const route = useRoute()
const open = ref(false)

const links = computed(() =>
  player.value
    ? [
        { to: '/dashboard', label: 'Dashboard' },
        { to: '/map', label: 'The House' },
        { to: '/leaderboard', label: 'Leaderboard' },
        { to: '/history', label: 'History' },
        { to: '/profile', label: 'Profile' }
      ]
    : [
        { to: '/', label: 'Home' },
        { to: '/leaderboard', label: 'Leaderboard' },
        { to: '/login', label: 'Log in' },
        { to: '/register', label: 'Register' }
      ]
)
watch(() => route.fullPath, () => { open.value = false })
</script>

<template>
  <nav class="panel-decay px-4 py-3 flex flex-wrap items-center justify-between gap-3" aria-label="Main">
    <NuxtLink to="/" class="font-scratch text-xl text-stone-100 no-underline tracking-wide">HARTWELL HOUSE</NuxtLink>
    <button class="btn-horror text-xs md:hidden" :aria-expanded="open" @click="open = !open">Menu</button>
    <div class="w-full md:w-auto flex-col md:flex-row gap-1 md:gap-4 items-start md:items-center" :class="open ? 'flex' : 'hidden md:flex'">
      <NuxtLink
        v-for="l in links"
        :key="l.to"
        :to="l.to"
        class="font-crt text-lg no-underline px-1"
        :class="route.path === l.to ? 'text-amber-300' : 'text-stone-400 hover:text-stone-100'"
      >
        {{ l.label }}
      </NuxtLink>
      <button class="font-crt text-lg text-stone-400 hover:text-stone-100 px-1" @click="setup.openSettings()">Settings</button>
      <template v-if="player">
        <span class="font-crt text-base text-amber-500/80 border border-stone-700 px-2">{{ player.game_id }}</span>
        <button class="btn-horror text-xs" @click="logout">Log out</button>
      </template>
    </div>
  </nav>
</template>
