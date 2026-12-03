<script setup lang="ts">
useHead({ title: 'Reset password — Hartwell House' })

const route = useRoute()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const form = reactive({ password: '', confirm_password: '' })
const errors = ref<Record<string, string>>({})
const message = ref<string | null>(null)
const done = ref<string | null>(null)
const busy = ref(false)

const submit = async () => {
  message.value = null
  errors.value = {}
  if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) {
    errors.value.password = 'At least 8 characters, with a letter and a number.'
  }
  if (form.password !== form.confirm_password) errors.value.confirm_password = 'Passwords do not match.'
  if (Object.keys(errors.value).length) return
  busy.value = true
  try {
    const res = await api<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      body: { token: token.value, password: form.password, confirm_password: form.confirm_password }
    })
    done.value = res.message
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
      <div class="font-crt text-lg text-amber-500/80 tracking-widest">A NEW KEY</div>
      <h1 class="font-scratch text-3xl text-stone-100">Reset password</h1>
    </div>
    <div v-if="!token" class="text-sm text-red-400" role="alert">
      This link is missing its token. <NuxtLink to="/forgot-password">Request a new link.</NuxtLink>
    </div>
    <div v-else-if="done" class="space-y-4" role="status">
      <p class="text-sm text-amber-100">{{ done }}</p>
      <NuxtLink to="/login" class="btn-horror btn-blood w-full block text-center no-underline">Log in</NuxtLink>
    </div>
    <form v-else class="space-y-4" novalidate @submit.prevent="submit">
      <FormField id="password" v-model="form.password" label="New password" type="password" autocomplete="new-password" :error="errors.password" required />
      <FormField id="confirm_password" v-model="form.confirm_password" label="Confirm new password" type="password" autocomplete="new-password" :error="errors.confirm_password" required />
      <p v-if="message" class="text-sm text-red-400" role="alert">
        {{ message }} <NuxtLink v-if="!Object.keys(errors).length" to="/forgot-password">Request a new link.</NuxtLink>
      </p>
      <button type="submit" class="btn-horror btn-blood w-full font-scratch text-lg" :disabled="busy">
        {{ busy ? 'Cutting the key…' : 'Set new password' }}
      </button>
    </form>
  </div>
</template>
