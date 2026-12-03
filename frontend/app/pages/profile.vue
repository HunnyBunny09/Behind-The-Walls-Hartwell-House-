<script setup lang="ts">
import type { Player, ProfileResponse } from '~/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Profile — Hartwell House' })

const { player } = useAuth()
const { data, refresh } = await useAsyncData('hh_profile', () => api<ProfileResponse>('/profile'))

const username = ref(player.value?.username || '')
const nameMsg = ref<{ ok: boolean; text: string } | null>(null)
const nameErr = ref<string | undefined>()
const pw = reactive({ current_password: '', new_password: '', confirm_password: '' })
const pwErrors = ref<Record<string, string>>({})
const pwMsg = ref<{ ok: boolean; text: string } | null>(null)
const busy = ref(false)

const saveName = async () => {
  nameMsg.value = null
  nameErr.value = undefined
  busy.value = true
  try {
    const res = await api<{ player: Player }>('/profile/username', { method: 'PATCH', body: { username: username.value } })
    player.value = res.player
    nameMsg.value = { ok: true, text: 'The ledger has been amended.' }
    await refresh()
  } catch (err) {
    if (err instanceof ApiError) {
      nameErr.value = err.fields.username
      nameMsg.value = { ok: false, text: err.message }
    }
  } finally {
    busy.value = false
  }
}

const savePassword = async () => {
  pwMsg.value = null
  pwErrors.value = {}
  if (pw.new_password !== pw.confirm_password) {
    pwErrors.value.confirm_password = 'Passwords do not match.'
    return
  }
  busy.value = true
  try {
    const res = await api<{ message: string }>('/profile/password', { method: 'POST', body: { ...pw } })
    pwMsg.value = { ok: true, text: res.message }
    pw.current_password = pw.new_password = pw.confirm_password = ''
  } catch (err) {
    if (err instanceof ApiError) {
      pwErrors.value = err.fields
      pwMsg.value = { ok: false, text: err.message }
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="space-y-5">
    <section class="panel-decay p-6 flex flex-wrap justify-between gap-4">
      <div>
        <div class="font-crt text-lg text-amber-500/80 tracking-widest">LODGER FILE</div>
        <h1 class="font-scratch text-3xl text-stone-100">{{ data?.player.username }}</h1>
        <p class="text-xs text-stone-500">{{ data?.player.email }} · since {{ data ? new Date(data.player.created_at).toLocaleDateString() : '' }}</p>
      </div>
      <div class="text-right">
        <div class="text-[10px] text-stone-400">GAME ID (PERMANENT)</div>
        <div class="font-crt text-3xl text-red-400 border border-red-900 px-3">{{ data?.player.game_id }}</div>
      </div>
    </section>

    <section v-if="data" class="grid grid-cols-2 md:grid-cols-5 gap-3 text-center">
      <div class="panel-decay p-3"><div class="text-[10px] text-stone-400">TOTAL SCORE</div><div class="font-crt text-3xl text-amber-300">{{ data.stats.total_score }}</div></div>
      <div class="panel-decay p-3"><div class="text-[10px] text-stone-400">BEST SCORE</div><div class="font-crt text-3xl text-stone-200">{{ data.stats.best_score }}</div></div>
      <div class="panel-decay p-3"><div class="text-[10px] text-stone-400">ROOMS SOLVED</div><div class="font-crt text-3xl text-stone-200">{{ data.stats.rooms_completed }}</div></div>
      <div class="panel-decay p-3"><div class="text-[10px] text-stone-400">STAYS FINISHED</div><div class="font-crt text-3xl text-stone-200">{{ data.stats.games_finished }}</div></div>
      <div class="panel-decay p-3"><div class="text-[10px] text-stone-400">ESCAPES</div><div class="font-crt text-3xl text-stone-200">{{ data.stats.escapes }}</div></div>
    </section>

    <div class="grid md:grid-cols-2 gap-5">
      <form class="panel-decay p-5 space-y-4" novalidate @submit.prevent="saveName">
        <h2 class="font-scratch text-xl text-amber-400/90">Change username</h2>
        <FormField id="username" v-model="username" label="Username" autocomplete="username" :maxlength="20" :error="nameErr" />
        <p v-if="nameMsg" class="text-sm" :class="nameMsg.ok ? 'text-emerald-400' : 'text-red-400'" role="status">{{ nameMsg.text }}</p>
        <button class="btn-horror w-full" :disabled="busy">Save username</button>
      </form>

      <form class="panel-decay p-5 space-y-4" novalidate @submit.prevent="savePassword">
        <h2 class="font-scratch text-xl text-amber-400/90">Change password</h2>
        <FormField id="current_password" v-model="pw.current_password" label="Current password" type="password" autocomplete="current-password" :error="pwErrors.current_password" />
        <FormField id="new_password" v-model="pw.new_password" label="New password" type="password" autocomplete="new-password" :error="pwErrors.new_password" hint="8+ characters with a letter and a number." />
        <FormField id="confirm_password" v-model="pw.confirm_password" label="Confirm new password" type="password" autocomplete="new-password" :error="pwErrors.confirm_password" />
        <p v-if="pwMsg" class="text-sm" :class="pwMsg.ok ? 'text-emerald-400' : 'text-red-400'" role="status">{{ pwMsg.text }}</p>
        <button class="btn-horror w-full" :disabled="busy">Save password</button>
      </form>
    </div>

    <section class="panel-decay p-5 space-y-2">
      <div class="flex justify-between items-center">
        <h2 class="font-scratch text-xl text-amber-400/90">Recent stays</h2>
        <NuxtLink to="/history" class="text-xs">Full history</NuxtLink>
      </div>
      <p v-if="!data?.history.length" class="text-sm text-stone-500 italic">None yet.</p>
      <ul class="text-sm divide-y divide-stone-800/70">
        <li v-for="h in data?.history" :key="h.id" class="py-1.5 flex justify-between gap-3 text-stone-300">
          <span>{{ new Date(h.started_at).toLocaleDateString() }} · {{ h.ending ? h.ending.replace('_', ' ').toUpperCase() : h.status.toUpperCase() }}</span>
          <span class="font-crt text-lg">{{ h.score }} pts · {{ h.rooms_completed }}/8</span>
        </li>
      </ul>
    </section>
  </div>
</template>
