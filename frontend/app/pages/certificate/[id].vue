<!-- Stand-alone exit certificate (shareable from the game history). -->
<script setup lang="ts">
import type { Certificate } from '~/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Exit certificate — Hartwell House' })

const route = useRoute()
const { data, error } = await useAsyncData(`hh_cert_${route.params.id}`, () =>
  api<{ certificate: Certificate }>(`/games/${route.params.id}/certificate`)
)
const print = () => window.print()
</script>

<template>
  <div class="space-y-4">
    <p v-if="error" class="panel-decay p-6 text-red-400" role="alert">
      {{ error.message || 'No certificate for this stay.' }} <NuxtLink to="/history">Back to history</NuxtLink>
    </p>
    <template v-else-if="data">
      <ExitCertificate :cert="data.certificate" />
      <div class="flex justify-center gap-3 print:hidden">
        <button class="btn-horror" @click="print">Print</button>
        <NuxtLink to="/history" class="btn-horror no-underline">Back to history</NuxtLink>
      </div>
    </template>
  </div>
</template>
