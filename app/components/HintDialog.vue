<!-- app/components/HintDialog.vue — the Landlady's whisper (offered after question 10) -->
<script setup lang="ts">
defineProps<{ busy?: boolean }>()
const emit = defineEmits<{
  accept: []
  refuse: []
  later: []
}>()
</script>

<template>
  <div class="fixed inset-0 z-[60] bg-black/85 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="The Landlady's whisper">
    <div class="panel-decay max-w-md w-full p-6 border-amber-700/70 space-y-4 modal-in">
      <div class="font-crt text-lg text-amber-500">A WHISPER IN THE DARK</div>
      <h3 class="font-scratch text-2xl text-stone-100">The Landlady leans close to your ear.</h3>
      <p class="text-sm text-stone-300 leading-relaxed">
        "Ten questions already, dear. Shall I tell you a little something? Every favour in Hartwell House has a price."
      </p>
      <div class="bg-red-950/30 border border-red-900/60 p-3 text-xs text-red-200 space-y-1.5">
        <div>• <strong>Listen:</strong> you hear a clue about this room's object. You lose this room's <strong>+5 no-whisper bonus</strong>, and the best ending you can reach becomes <strong>The Agreement</strong>.</div>
        <div>• <strong>Refuse:</strong> <strong>+2 score</strong> now. She will not offer again in this room.</div>
      </div>
      <div class="flex flex-col sm:flex-row gap-3 pt-2">
        <button class="btn-horror btn-blood flex-1" :disabled="busy" @click="emit('accept')">Listen to her</button>
        <button class="btn-horror flex-1" :disabled="busy" @click="emit('refuse')">Refuse (+2)</button>
      </div>
      <button class="text-xs text-stone-500 hover:text-stone-300 w-full" @click="emit('later')">Decide later</button>
    </div>
  </div>
</template>
