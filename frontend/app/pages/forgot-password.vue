<script setup lang="ts">
useHead({ title: 'Forgot password — Hartwell House' })

const setup = useSetup()
onMounted(() => setup.fetchStatus())
const resetOff = computed(() => setup.status.value && !setup.status.value.reset_enabled)
const email = ref('')
const sent = ref<string | null>(null)
const error = ref<string | null>(null)
const busy = ref(false)

const submit = async () => {
  error.value = null
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email.value)) {
    error.value = 'Enter a valid e-mail address.'
    return
  }
  busy.value = true
  try {
    const res = await api<{ message: string }>('/auth/forgot-password', { method: 'POST', body: { email: email.value } })
    sent.value = res.message
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : 'Could not send the letter.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="max-w-md mx-auto panel-decay p-6 md:p-8 space-y-5">
    <div>
      <div class="font-crt text-lg text-amber-500/80 tracking-widest">A LETTER FROM THE HOUSE</div>
      <h1 class="font-scratch text-3xl text-stone-100">Forgot password</h1>
      <p class="text-xs text-stone-500 mt-1">Enter the e-mail you registered with. We'll send a link that works once and expires soon.</p>
    </div>
    <div v-if="resetOff" class="border border-stone-700 bg-black/40 p-4 text-sm text-stone-300" role="status">
      Password reset is off. Add an email in <button class="underline text-amber-300" @click="setup.openSettings()">Settings</button>.
      Without it, a forgotten password cannot be recovered.
    </div>
    <div v-else-if="sent" class="border border-amber-800/60 bg-amber-950/20 p-4 text-sm text-amber-100" role="status">{{ sent }}</div>
    <form v-else class="space-y-4" novalidate @submit.prevent="submit">
      <FormField id="email" v-model="email" label="E-mail" type="email" autocomplete="email" :error="error || undefined" required />
      <button type="submit" class="btn-horror btn-blood w-full font-scratch text-lg" :disabled="busy">
        {{ busy ? 'Sealing the envelope…' : 'Send reset link' }}
      </button>
    </form>
    <p class="text-sm text-stone-400 text-center"><NuxtLink to="/login">Back to log in</NuxtLink></p>
  </div>
</template>
