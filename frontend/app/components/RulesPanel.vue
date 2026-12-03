<!-- Scoring and sanity rules, served by the API so the text always matches the code. -->
<script setup lang="ts">
const { data, error } = await useAsyncData('hh_rules', () =>
  api<{ scoring: string[]; sanity: string[]; questions: { max: number; hint_after: number; timer_after: number; timer_seconds: number } }>('/rules')
)
</script>

<template>
  <div class="panel-decay p-4 space-y-3 text-sm">
    <h3 class="font-scratch text-lg text-amber-400/90">The Rules of the House</h3>
    <p v-if="error" class="text-red-400 text-xs">The rules could not be read. Is the API running?</p>
    <template v-else-if="data">
      <p class="text-stone-300 text-xs leading-relaxed">
        Each room hides one object. Ask up to {{ data.questions.max }} yes/no questions; the house answers YES, NO,
        SOMETIMES or UNSURE (questions it can't understand are not counted). After question {{ data.questions.hint_after }}
        the Landlady offers a whisper. After question {{ data.questions.timer_after }} a candle burns for
        {{ Math.floor(data.questions.timer_seconds / 60) }} minutes — when it goes out you must make one final guess.
        Name the object with <em>Final guess</em> to solve the room and unlock new doors.
      </p>
      <div class="grid sm:grid-cols-2 gap-4">
        <div>
          <div class="font-crt text-base text-amber-300 tracking-widest">SCORE</div>
          <ul class="list-disc pl-4 space-y-0.5 text-xs text-stone-400">
            <li v-for="r in data.scoring" :key="r">{{ r }}</li>
          </ul>
        </div>
        <div>
          <div class="font-crt text-base text-red-400 tracking-widest">SANITY</div>
          <ul class="list-disc pl-4 space-y-0.5 text-xs text-stone-400">
            <li v-for="r in data.sanity" :key="r">{{ r }}</li>
          </ul>
        </div>
      </div>
    </template>
  </div>
</template>
