<script setup lang="ts">
definePageMeta({ middleware: 'guest' })
useHead({ title: 'Register — Hartwell House' })

const { register } = useAuth()
const form = reactive({ username: '', email: '', password: '', confirm_password: '' })
const errors = ref<Record<string, string>>({})
const message = ref<string | null>(null)
const busy = ref(false)

// Client-side checks are only for convenience — the server validates everything again.
const validate = () => {
  const e: Record<string, string> = {}
  if (!/^[A-Za-z0-9_]{3,20}$/.test(form.username)) e.username = '3–20 characters: letters, numbers and underscores only.'
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(form.email)) e.email = 'Enter a valid e-mail address.'
  if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password))
    e.password = 'At least 8 characters, with a letter and a number.'
  if (form.password !== form.confirm_password) e.confirm_password = 'Passwords do not match.'
  errors.value = e
  return !Object.keys(e).length
}

const submit = async () => {
  message.value = null
  if (!validate()) return
  busy.value = true
  try {
    await register({ ...form })
    await navigateTo('/story')
  } catch (err) {
    if (err instanceof ApiError) {
      errors.value = err.fields
      message.value = err.message
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="max-w-md mx-auto panel-decay p-6 md:p-8 space-y-5">
    <div>
      <div class="font-crt text-lg text-amber-500/80 tracking-widest">SIGN THE GUEST LEDGER</div>
      <h1 class="font-scratch text-3xl text-stone-100">Register</h1>
      <p class="text-xs text-stone-500 mt-1">You will be given a lodger number. It is yours forever.</p>
    </div>
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField id="username" v-model="form.username" label="Username" autocomplete="username" :maxlength="20" :error="errors.username" hint="Letters, numbers, underscores (3–20)." required />
      <FormField id="email" v-model="form.email" label="E-mail" type="email" autocomplete="email" :error="errors.email" required />
      <FormField id="password" v-model="form.password" label="Password" type="password" autocomplete="new-password" :error="errors.password" hint="8+ characters with a letter and a number." required />
      <FormField id="confirm_password" v-model="form.confirm_password" label="Confirm password" type="password" autocomplete="new-password" :error="errors.confirm_password" required />
      <p v-if="message" class="text-sm text-red-400" role="alert">{{ message }}</p>
      <button type="submit" class="btn-horror btn-blood w-full font-scratch text-lg" :disabled="busy">
        {{ busy ? 'Writing your name…' : 'Sign and enter' }}
      </button>
    </form>
    <p class="text-sm text-stone-400 text-center">Already a lodger? <NuxtLink to="/login">Log in</NuxtLink></p>
  </div>
</template>
