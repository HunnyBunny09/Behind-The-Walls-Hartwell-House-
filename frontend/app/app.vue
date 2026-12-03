<script setup lang="ts">
// The settings pop-up opens before anything else when no OpenAI key is saved yet.
const setup = useSetup()
onMounted(() => setup.ensureConfigured())
</script>

<template>
  <NuxtRouteAnnouncer />
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
  <SetupDialog v-if="setup.open.value" />
</template>
