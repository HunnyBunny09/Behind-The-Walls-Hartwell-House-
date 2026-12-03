<script setup lang="ts">
definePageMeta({ middleware: 'guest' })
useHead({ title: 'Log in — Hartwell House' })

const route = useRoute()
const { login } = useAuth()
const setup = useSetup()
onMounted(() => { if (!setup.status.value) setup.fetchStatus() })
const resetOff = computed(() => setup.status.value && !setup.status.value.reset_enabled)
const form = reactive({ identifier: '', password: '', remember: false })
const message = ref<string | null>(null)
const busy = ref(false)

const submit = async () => {
  message.value = null
  if (!form.identifier.trim() || !form.password) {
    message.value = 'Enter your username or e-mail and your password.'
    return
  }
  busy.value = true
  try {
    await login(form.identifier.trim(), form.password, form.remember)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/dashboard'
    await navigateTo(next)
  } catch (err) {
    message.value = err instanceof ApiError ? err.message : 'Could not log in.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="max-w-md mx-auto panel-decay p-6 md:p-8 space-y-5">
    <div>
      <div class="font-crt text-lg text-amber-500/80 tracking-widest">THE DOOR REMEMBERS YOU</div>
      <h1 class="font-scratch text-3xl text-stone-100">Log in</h1>
    </div>
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField id="identifier" v-model="form.identifier" label="Username or e-mail" autocomplete="username" required />
      <FormField id="password" v-model="form.password" label="Password" type="password" autocomplete="current-password" required />
      <label class="flex items-center gap-2 text-sm text-stone-300">
        <input v-model="form.remember" type="checkbox" class="accent-amber-600" />
        Remember me on this device for 30 days
      </label>
      <p v-if="message" class="text-sm text-red-400" role="alert">{{ message }}</p>
      <button type="submit" class="btn-horror btn-blood w-full font-scratch text-lg" :disabled="busy">
        {{ busy ? 'The lock turns…' : 'Enter' }}
      </button>
    </form>
    <p v-if="resetOff" class="text-xs text-stone-500 border border-stone-800 p-2">
      Password reset is off. Add an email in <button class="underline" @click="setup.openSettings()">Settings</button>.
    </p>
    <div class="flex justify-between text-sm text-stone-400">
      <NuxtLink v-if="!resetOff" to="/forgot-password">Forgot password?</NuxtLink>
      <span v-else />
      <NuxtLink to="/register">Create an account</NuxtLink>
    </div>
  </div>
</template>
