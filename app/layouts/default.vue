<!-- Layout for account and menu pages. -->
<template>
  <div class="house-atmosphere p-3 md:p-5">
    <div class="max-w-5xl mx-auto space-y-5 relative z-[45]">
      <SiteNav />
      <main>
        <slot />
      </main>
      <footer class="text-center text-[11px] text-stone-600 font-crt tracking-widest pb-4">
        HARTWELL HOUSE · CODE OWNS FATE · THE LANDLADY OWNS THE VOICE
      </footer>
    </div>
  </div>
</template>
