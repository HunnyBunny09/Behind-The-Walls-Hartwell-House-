<!-- Old entry point of the first version — kept so existing links still work. -->
<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
await navigateTo('/map', { replace: true })
</script>

<template>
  <div />
</template>
