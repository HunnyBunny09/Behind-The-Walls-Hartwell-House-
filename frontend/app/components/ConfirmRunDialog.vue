<!-- Asked whenever a new game would replace an unfinished run. -->
<script setup lang="ts">
defineProps<{ busy?: boolean }>()
const emit = defineEmits<{ resume: []; abandon: []; cancel: [] }>()
</script>

<template>
  <div class="fixed inset-0 z-[70] bg-black/85 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Unfinished run">
    <div class="panel-decay max-w-md w-full p-6 space-y-4 modal-in">
      <div class="font-crt text-lg text-red-400 tracking-widest">YOU NEVER LEFT</div>
      <p class="font-scratch text-stone-200">
        "You already have a room here, dear. Will you go back to it — or shall I forget you ever came?"
      </p>
      <p class="text-xs text-stone-400">Abandoning ends that run permanently. It will not count on the leaderboard.</p>
      <div class="flex flex-col sm:flex-row gap-3">
        <button class="btn-horror btn-blood flex-1" :disabled="busy" autofocus @click="emit('resume')">Resume my run</button>
        <button class="btn-horror flex-1" :disabled="busy" @click="emit('abandon')">Abandon &amp; start over</button>
      </div>
      <button class="text-xs text-stone-500 hover:text-stone-300 w-full" @click="emit('cancel')">Cancel</button>
    </div>
  </div>
</template>
