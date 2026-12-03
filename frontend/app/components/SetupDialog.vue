<!-- First-run settings pop-up: the player's own OpenAI key (required) and an
     optional e-mail + app password for "Forgot password". Also opened later from
     Settings, and automatically when OpenAI rejects the saved key. -->
<script setup lang="ts">
import type { SetupStatus } from '~/types/game'

const setup = useSetup()
const status = computed(() => setup.status.value)

const apiKey = ref('')
const model = ref(status.value?.model || 'gpt-4o-mini')
const keyTest = ref<{ ok: boolean; message: string } | null>(null)
const testedFor = ref<string | null>(null)

const email = ref(status.value?.email || '')
const appPassword = ref('')
const otherProvider = ref(false)
const smtpHost = ref('')
const smtpPort = ref<number | null>(null)
const emailTest = ref<{ ok: boolean; message: string } | null>(null)

const busy = ref<'' | 'key' | 'email' | 'save'>('')
const error = ref<string | null>(null)
const fieldErrors = ref<Record<string, string>>({})

const PROVIDERS: Record<string, string> = {
  'gmail.com': 'Gmail', 'googlemail.com': 'Gmail', 'outlook.com': 'Outlook', 'hotmail.com': 'Outlook',
  'live.com': 'Outlook', 'msn.com': 'Outlook', 'yahoo.com': 'Yahoo', 'ymail.com': 'Yahoo'
}
const provider = computed(() => PROVIDERS[email.value.split('@')[1]?.toLowerCase() || ''] || null)
const keyFromEnv = computed(() => status.value?.key_source === 'environment')

// "Save and play" stays disabled until the key has passed "Test key" — unless the
// player is only changing e-mail and keeps the key that is already saved.
const keyReady = computed(() => {
  if (apiKey.value.trim()) return keyTest.value?.ok === true && testedFor.value === `${apiKey.value.trim()}|${model.value.trim()}`
  return !!status.value?.configured && (model.value.trim() === status.value.model || keyTest.value?.ok === true)
})
const emailFilled = computed(() => !!email.value.trim())

watch([apiKey, model], () => { if (testedFor.value !== `${apiKey.value.trim()}|${model.value.trim()}`) keyTest.value = null })
watch(() => status.value?.model, (m) => { if (m && !apiKey.value) model.value = m })

const testKey = async () => {
  busy.value = 'key'
  error.value = null
  try {
    keyTest.value = await api<{ ok: boolean; message: string }>('/setup/test-key', {
      method: 'POST', body: { api_key: apiKey.value.trim(), model: model.value.trim() }
    })
    if (keyTest.value.ok) testedFor.value = `${apiKey.value.trim()}|${model.value.trim()}`
  } catch (err) {
    keyTest.value = { ok: false, message: err instanceof ApiError ? err.message : 'The test failed.' }
  } finally {
    busy.value = ''
  }
}

const emailBody = () => ({
  email: email.value.trim(),
  app_password: appPassword.value,
  smtp_host: otherProvider.value ? smtpHost.value.trim() : '',
  smtp_port: otherProvider.value && smtpPort.value ? Number(smtpPort.value) : null
})

const testEmail = async () => {
  busy.value = 'email'
  fieldErrors.value = {}
  try {
    emailTest.value = await api<{ ok: boolean; message: string }>('/setup/test-email', { method: 'POST', body: emailBody() })
  } catch (err) {
    if (err instanceof ApiError) fieldErrors.value = err.fields
    emailTest.value = { ok: false, message: err instanceof ApiError ? err.message : 'The test failed.' }
  } finally {
    busy.value = ''
  }
}

const save = async (skipEmail: boolean) => {
  busy.value = 'save'
  error.value = null
  fieldErrors.value = {}
  try {
    const body = { api_key: apiKey.value.trim(), model: model.value.trim(), skip_email: skipEmail, ...(skipEmail ? {} : emailBody()) }
    setup.status.value = await api<SetupStatus>('/setup/save', { method: 'POST', body })
    apiKey.value = ''          // the page forgets the key as soon as it is saved
    appPassword.value = ''
    setup.reason.value = null
    setup.open.value = false
  } catch (err) {
    if (err instanceof ApiError) {
      error.value = err.message
      fieldErrors.value = err.fields
    }
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <div class="fixed inset-0 z-[100] bg-black/90 flex items-center justify-center p-4 overflow-y-auto" role="dialog" aria-modal="true" aria-label="Game settings">
    <div class="panel-decay max-w-lg w-full p-6 space-y-5 my-8 modal-in">
      <div class="flex items-start justify-between gap-3">
        <div>
          <div class="font-crt text-lg text-amber-500/80 tracking-widest">{{ setup.required.value ? 'BEFORE YOU ENTER' : 'SETTINGS' }}</div>
          <h2 class="font-scratch text-2xl text-stone-100">The house needs a voice</h2>
        </div>
        <button v-if="!setup.required.value" class="text-xs text-stone-500 hover:text-stone-200" @click="setup.open.value = false">close ✕</button>
      </div>

      <p v-if="setup.reason.value" class="border border-red-900 bg-red-950/40 p-3 text-sm text-red-200" role="alert">
        {{ setup.reason.value }}
      </p>

      <!-- OpenAI key (required) -->
      <section class="space-y-3">
        <p class="text-xs text-stone-400 leading-relaxed">
          The Landlady speaks through OpenAI using <strong>your own API key</strong>. OpenAI charges your account
          (about $0.0005 per room). The key is saved only on this computer and is never shown again.
        </p>
        <p v-if="keyFromEnv" class="text-xs text-amber-300">The key is set in the developer's .env file ({{ status?.key_hint }}). Edit .env to change it.</p>
        <p v-else-if="status?.key_hint" class="text-xs text-stone-300">Saved key: <span class="font-crt text-base">{{ status.key_hint }}</span> — paste a new one only to replace it.</p>

        <FormField
          v-if="!keyFromEnv"
          id="setup-key"
          v-model="apiKey"
          label="OpenAI API key"
          type="password"
          autocomplete="off"
          :error="fieldErrors.api_key"
        />
        <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener" class="text-xs">Where do I get a key?</a>

        <details class="text-xs text-stone-400">
          <summary class="cursor-pointer">Advanced</summary>
          <div class="pt-2">
            <FormField id="setup-model" v-model="model" label="Model" autocomplete="off" hint="For example gpt-4o-mini." />
          </div>
        </details>

        <div class="flex items-center gap-3">
          <button class="btn-horror text-xs" :disabled="!!busy || (!apiKey.trim() && !status?.configured)" @click="testKey">
            {{ busy === 'key' ? 'Testing…' : 'Test key' }}
          </button>
          <span v-if="keyTest" class="text-xs" :class="keyTest.ok ? 'text-emerald-400' : 'text-red-400'" role="status">{{ keyTest.message }}</span>
        </div>
      </section>

      <!-- E-mail (optional) -->
      <section class="space-y-3 border-t border-stone-800 pt-4">
        <div class="font-crt text-base text-stone-300 tracking-widest">E-MAIL (OPTIONAL)</div>
        <p class="text-xs text-stone-400 leading-relaxed">
          Only needed if you want <strong>Forgot password</strong> to work. The game sends reset letters from this address.
          Use an <strong>app password</strong>, not your normal e-mail password (Gmail: Google Account → Security →
          2-Step Verification → App passwords).
        </p>
        <FormField id="setup-email" v-model="email" label="Email address" type="email" autocomplete="email" :error="fieldErrors.email"
                   :hint="provider ? `Mail server: ${provider}` : (email.includes('@') ? 'Unknown provider — use Other provider below.' : undefined)" />
        <FormField id="setup-app-password" v-model="appPassword" label="Email app password" type="password" autocomplete="off" :error="fieldErrors.app_password"
                   :hint="status?.email ? 'Leave empty to keep the saved app password.' : undefined" />
        <button type="button" class="text-xs underline text-stone-400" @click="otherProvider = !otherProvider">Other provider</button>
        <div v-if="otherProvider" class="grid grid-cols-3 gap-2">
          <div class="col-span-2"><FormField id="setup-host" v-model="smtpHost" label="Mail server (SMTP)" :error="fieldErrors.smtp_host" /></div>
          <div>
            <label for="setup-port" class="block text-xs uppercase tracking-wider text-stone-400 mb-1.5">Port</label>
            <input id="setup-port" v-model.number="smtpPort" type="number" min="1" max="65535" class="input-horror" placeholder="587" />
          </div>
        </div>
        <div class="flex items-center gap-3">
          <button class="btn-horror text-xs" :disabled="!!busy || !emailFilled" @click="testEmail">{{ busy === 'email' ? 'Sending…' : 'Test email' }}</button>
          <span v-if="emailTest" class="text-xs" :class="emailTest.ok ? 'text-emerald-400' : 'text-red-400'" role="status">{{ emailTest.message }}</span>
        </div>
        <p class="text-xs text-stone-500">Without an email, a forgotten password cannot be recovered.</p>
      </section>

      <p v-if="error" class="text-sm text-red-400" role="alert">{{ error }}</p>

      <div class="flex flex-col sm:flex-row gap-3">
        <button class="btn-horror btn-blood flex-1 font-scratch text-lg" :disabled="!!busy || !keyReady" @click="save(!emailFilled)">
          {{ busy === 'save' ? 'Saving…' : 'Save and play' }}
        </button>
        <button class="btn-horror flex-1" :disabled="!!busy || !keyReady" @click="save(true)">Skip email</button>
      </div>
      <p v-if="!keyReady" class="text-xs text-stone-500 text-center">Press <strong>Test key</strong> first — Save and play unlocks when the key works.</p>
      <p v-if="status?.settings_file" class="text-[11px] text-stone-600 break-all">Saved in {{ status.settings_file }}</p>
    </div>
  </div>
</template>
