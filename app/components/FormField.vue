<script setup lang="ts">
const model = defineModel<string>({ default: '' })
const props = defineProps<{
  id: string
  label: string
  type?: string
  error?: string
  autocomplete?: string
  hint?: string
  maxlength?: number
  required?: boolean
}>()

const reveal = ref(false)
const isPassword = computed(() => props.type === 'password')
const inputType = computed(() => (isPassword.value && reveal.value ? 'text' : props.type || 'text'))
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block text-xs uppercase tracking-wider text-stone-400">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        v-model="model"
        :type="inputType"
        :autocomplete="autocomplete"
        :maxlength="maxlength"
        :required="required"
        :aria-invalid="!!error"
        :aria-describedby="error ? `${id}-err` : hint ? `${id}-hint` : undefined"
        class="input-horror"
        :class="{ 'pr-16': isPassword, 'border-red-700': error }"
      />
      <button
        v-if="isPassword"
        type="button"
        class="absolute right-2 top-1/2 -translate-y-1/2 text-xs font-crt text-stone-400 hover:text-amber-300"
        :aria-label="reveal ? 'Hide password' : 'Show password'"
        @click="reveal = !reveal"
      >
        {{ reveal ? 'HIDE' : 'SHOW' }}
      </button>
    </div>
    <p v-if="error" :id="`${id}-err`" class="text-xs text-red-400">{{ error }}</p>
    <p v-else-if="hint" :id="`${id}-hint`" class="text-xs text-stone-500">{{ hint }}</p>
  </div>
</template>
