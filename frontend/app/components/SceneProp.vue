<!-- Hand-drawn SVG silhouettes for the objects in each room (original artwork). -->
<script setup lang="ts">
import type { PropKind } from '~/composables/useHartwellGame'

defineProps<{ kind: PropKind; dim?: boolean }>()
</script>

<template>
  <svg viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet" class="w-full h-full" aria-hidden="true">
    <g :opacity="dim ? 0.55 : 1" stroke="#0b0806" stroke-width="1.5">
      <!-- Foyer -->
      <g v-if="kind === 'telephone'">
        <rect x="20" y="62" width="60" height="34" fill="#2a1d15" />
        <path d="M28 60 Q50 30 72 60 Z" fill="#141010" />
        <path d="M22 40 Q50 22 78 40 L74 48 Q50 34 26 48 Z" fill="#1c1816" />
        <circle cx="50" cy="52" r="7" fill="#b08d57" />
        <path d="M78 46 Q96 70 80 96" fill="none" stroke="#3a2b20" stroke-width="2" />
      </g>
      <g v-else-if="kind === 'coatrack'">
        <rect x="47" y="8" width="6" height="88" fill="#3a2718" />
        <path d="M30 96 L50 84 L70 96" fill="none" stroke="#3a2718" stroke-width="5" />
        <path d="M30 16 Q24 50 34 70 L46 70 Q42 40 48 16 Z" fill="#1d1a1f" />
        <path d="M52 14 Q66 30 64 66 L74 66 Q78 34 60 12 Z" fill="#2a1c1c" />
        <path d="M38 20 Q30 60 44 86 L52 86 Q46 50 46 20 Z" fill="#141216" />
      </g>
      <g v-else-if="kind === 'letter'">
        <rect x="10" y="25" width="80" height="50" fill="#d9cbb0" />
        <path d="M10 25 L50 55 L90 25" fill="none" stroke="#8a7656" />
        <circle cx="50" cy="55" r="7" fill="#7f1d1d" />
      </g>
      <g v-else-if="kind === 'door'">
        <rect x="14" y="4" width="72" height="94" fill="#2a1a10" />
        <rect x="22" y="12" width="25" height="35" fill="#22150d" />
        <rect x="53" y="12" width="25" height="35" fill="#22150d" />
        <rect x="22" y="54" width="25" height="36" fill="#22150d" />
        <rect x="53" y="54" width="25" height="36" fill="#22150d" />
        <rect x="47" y="96" width="6" height="2" fill="#d48c38" opacity="0.9" />
        <circle cx="76" cy="52" r="3" fill="#6b5a3a" />
      </g>
      <!-- Hallway -->
      <g v-else-if="kind === 'clock'">
        <rect x="28" y="4" width="44" height="92" fill="#2b1a10" />
        <circle cx="50" cy="24" r="15" fill="#d8ccb2" />
        <path d="M50 24 L50 14 M50 24 L57 28" stroke="#111" stroke-width="2" />
        <rect x="38" y="44" width="24" height="44" fill="#140c07" />
        <g class="pendulum"><line x1="50" y1="44" x2="50" y2="74" stroke="#b08d57" stroke-width="1.5" /><circle cx="50" cy="76" r="5" fill="#b08d57" /></g>
      </g>
      <g v-else-if="kind === 'mirror'">
        <ellipse cx="50" cy="50" rx="34" ry="46" fill="#5a4020" />
        <ellipse cx="50" cy="50" rx="27" ry="39" fill="#3d4a52" />
        <path d="M36 26 Q44 20 50 22" stroke="#9fb2bd" stroke-width="2" fill="none" opacity="0.6" />
        <ellipse cx="54" cy="56" rx="9" ry="16" fill="#0c0f11" opacity="0.75" />
      </g>
      <g v-else-if="kind === 'ear'">
        <path d="M10 96 L10 70 L30 70 L30 50 L50 50 L50 30 L70 30 L70 10 L90 10" fill="none" stroke="#3a2b20" stroke-width="6" />
        <ellipse cx="62" cy="22" rx="6" ry="3" fill="#000" opacity="0.8" />
      </g>
      <g v-else-if="kind === 'crack'">
        <path d="M50 2 L44 24 L56 40 L42 60 L54 78 L46 98" fill="none" stroke="#0a0705" stroke-width="3" />
        <path d="M30 40 v20 M36 38 v24 M42 42 v18 M60 46 v18 M66 44 v22" stroke="#120c09" stroke-width="1.5" />
      </g>
      <!-- Dining room -->
      <g v-else-if="kind === 'portrait'">
        <rect x="8" y="4" width="84" height="92" fill="#8a6a2a" />
        <rect x="16" y="12" width="68" height="76" fill="#2b1f1a" />
        <ellipse cx="50" cy="42" rx="14" ry="18" fill="#c9b08f" />
        <circle cx="44" cy="40" r="2.2" fill="#140c08" /><circle cx="56" cy="40" r="2.2" fill="#140c08" />
        <path d="M44 52 Q50 56 56 52" stroke="#5a1a1a" fill="none" />
        <path d="M26 88 Q50 60 74 88 Z" fill="#1a1416" />
      </g>
      <g v-else-if="kind === 'table'">
        <rect x="2" y="30" width="96" height="14" fill="#3a2414" />
        <rect x="6" y="28" width="88" height="6" fill="#e0d6c2" opacity="0.85" />
        <rect x="8" y="44" width="6" height="52" fill="#2b1a0e" /><rect x="86" y="44" width="6" height="52" fill="#2b1a0e" />
        <ellipse cx="24" cy="29" rx="7" ry="2.5" fill="#f1ece0" /><ellipse cx="50" cy="29" rx="7" ry="2.5" fill="#f1ece0" /><ellipse cx="76" cy="29" rx="7" ry="2.5" fill="#f1ece0" />
        <rect x="48" y="10" width="4" height="18" fill="#e9dcc0" /><circle class="flame" cx="50" cy="8" r="2.5" fill="#ffb347" />
      </g>
      <g v-else-if="kind === 'chair'">
        <rect x="28" y="4" width="44" height="50" fill="#3a1d16" rx="6" />
        <rect x="24" y="54" width="52" height="10" fill="#4a261c" />
        <rect x="28" y="64" width="6" height="32" fill="#2b150f" /><rect x="66" y="64" width="6" height="32" fill="#2b150f" />
      </g>
      <g v-else-if="kind === 'silver'">
        <path d="M30 90 L34 30 Q34 14 40 14 Q46 14 46 30 L50 90 Z" fill="#8f8a80" />
        <path d="M60 90 L62 20 M66 90 L70 20" stroke="#8f8a80" stroke-width="4" />
      </g>
      <!-- East room -->
      <g v-else-if="kind === 'shelf'">
        <rect x="4" y="20" width="92" height="6" fill="#3a2718" /><rect x="4" y="60" width="92" height="6" fill="#3a2718" />
        <rect x="14" y="4" width="16" height="16" fill="#26201b" /><rect x="60" y="8" width="10" height="12" fill="#2f2620" />
        <rect x="40" y="44" width="22" height="16" fill="#2a1d15" /><rect x="40" y="40" width="22" height="5" fill="#3d2b1e" />
      </g>
      <g v-else-if="kind === 'window'">
        <rect x="10" y="4" width="80" height="92" fill="#1a1f26" />
        <rect x="16" y="10" width="68" height="80" fill="#3c4a5a" opacity="0.6" />
        <path d="M50 10 V90 M16 50 H84" stroke="#1a1f26" stroke-width="4" />
        <text x="22" y="40" font-size="12" fill="#cfd8e3" opacity="0.5" font-family="serif">HUM</text>
      </g>
      <g v-else-if="kind === 'sheet'">
        <path d="M10 96 Q8 40 40 20 Q52 6 64 20 Q92 40 90 96 Z" fill="#cfc6b6" opacity="0.85" />
        <path d="M30 96 Q34 60 46 44 M62 96 Q62 64 70 50" stroke="#9c9384" fill="none" />
      </g>
      <g v-else-if="kind === 'scratches'">
        <path d="M10 20 l12 60 M22 18 l10 64 M34 22 l8 56 M46 18 l12 64 M8 50 h56 M70 20 l6 60 M82 22 l6 56" stroke="#0a0604" stroke-width="2" />
      </g>
      <!-- Study -->
      <g v-else-if="kind === 'radio'">
        <path d="M8 96 L8 30 Q50 0 92 30 L92 96 Z" fill="#4a2c16" />
        <path d="M18 88 L18 36 Q50 14 82 36 L82 60 L18 60" fill="#2a2017" />
        <path d="M24 56 V40 M32 56 V34 M40 56 V30 M48 56 V28 M56 56 V28 M64 56 V30 M72 56 V34" stroke="#1a130d" />
        <rect x="22" y="66" width="56" height="8" fill="#d8b56a" opacity="0.7" />
        <circle cx="30" cy="84" r="5" fill="#2b1a10" /><circle cx="70" cy="84" r="5" fill="#2b1a10" />
      </g>
      <g v-else-if="kind === 'books'">
        <rect x="2" y="2" width="96" height="96" fill="#20160f" />
        <g v-for="row in 3" :key="row">
          <rect v-for="b in 10" :key="b" :x="4 + (b - 1) * 9.4" :y="4 + (row - 1) * 32" width="8" :height="24 + ((b * row) % 4)" :fill="['#4a1d1d', '#2c3a24', '#3a2c18', '#1f2a3a'][(b + row) % 4]" />
          <rect x="2" :y="30 + (row - 1) * 32" width="96" height="3" fill="#3a2718" />
        </g>
      </g>
      <g v-else-if="kind === 'lamp'">
        <path d="M22 40 L50 6 L78 40 Z" fill="#1f4a2a" />
        <rect x="47" y="40" width="6" height="40" fill="#8a6a2a" />
        <rect x="30" y="80" width="40" height="10" fill="#8a6a2a" />
        <ellipse cx="50" cy="44" rx="24" ry="5" fill="#f3e7a0" opacity="0.5" class="flame" />
      </g>
      <g v-else-if="kind === 'drawer'">
        <rect x="2" y="10" width="96" height="84" fill="#2b1a10" />
        <rect x="10" y="20" width="80" height="26" fill="#22150d" /><rect x="10" y="56" width="80" height="26" fill="#22150d" />
        <circle cx="50" cy="33" r="3" fill="#b08d57" /><circle cx="50" cy="69" r="3" fill="#b08d57" />
      </g>
      <!-- Drawing room -->
      <g v-else-if="kind === 'candelabra'">
        <rect x="46" y="40" width="8" height="54" fill="#8a6a2a" /><rect x="30" y="92" width="40" height="6" fill="#8a6a2a" />
        <path d="M20 40 Q50 64 80 40" fill="none" stroke="#8a6a2a" stroke-width="5" />
        <rect x="16" y="20" width="8" height="20" fill="#efe3c8" /><rect x="46" y="16" width="8" height="24" fill="#efe3c8" /><rect x="76" y="20" width="8" height="20" fill="#efe3c8" />
        <ellipse class="flame" cx="20" cy="14" rx="3" ry="6" fill="#ffb347" /><ellipse class="flame" cx="50" cy="10" rx="3" ry="6" fill="#ffb347" /><ellipse class="flame" cx="80" cy="14" rx="3" ry="6" fill="#ffb347" />
      </g>
      <g v-else-if="kind === 'hearth'">
        <rect x="2" y="4" width="96" height="14" fill="#3a2a22" />
        <rect x="8" y="18" width="84" height="80" fill="#2a1f1a" />
        <path d="M22 98 V44 Q50 22 78 44 V98 Z" fill="#070504" />
        <path d="M34 96 Q50 80 66 96" fill="#3a3030" />
      </g>
      <g v-else-if="kind === 'sofa'">
        <rect x="6" y="20" width="88" height="40" rx="10" fill="#4a1a2e" />
        <rect x="2" y="44" width="96" height="30" rx="6" fill="#5a2038" />
        <rect x="8" y="74" width="6" height="18" fill="#2b1a10" /><rect x="86" y="74" width="6" height="18" fill="#2b1a10" />
      </g>
      <g v-else-if="kind === 'seance'">
        <ellipse cx="50" cy="40" rx="46" ry="22" fill="#2b1f1a" />
        <ellipse cx="50" cy="36" rx="40" ry="16" fill="#3a2a40" />
        <text x="34" y="42" font-size="12" fill="#efe3c8" opacity="0.6" font-family="serif">STAY</text>
      </g>
      <!-- Attic -->
      <g v-else-if="kind === 'trunks'">
        <rect x="4" y="40" width="54" height="56" fill="#3a2a1c" /><rect x="4" y="36" width="54" height="8" fill="#4a3624" />
        <rect x="52" y="56" width="44" height="40" fill="#2b2016" /><rect x="70" y="20" width="24" height="36" fill="#3d2f26" />
      </g>
      <g v-else-if="kind === 'chest'">
        <rect x="6" y="40" width="88" height="56" fill="#3a2414" />
        <path d="M6 40 Q50 4 94 40 Z" fill="#4a2e18" />
        <rect x="6" y="56" width="88" height="5" fill="#5a5048" /><rect x="44" y="52" width="12" height="16" fill="#8a7a5a" />
        <circle cx="50" cy="60" r="2" fill="#000" />
      </g>
      <g v-else-if="kind === 'journal'">
        <rect x="12" y="20" width="76" height="62" fill="#4a2a14" />
        <rect x="18" y="24" width="64" height="54" fill="#d9cbb0" />
        <path d="M24 34 H76 M24 42 H76 M24 50 H60 M24 58 H70" stroke="#5a4a3a" stroke-width="1" />
        <rect x="48" y="20" width="4" height="62" fill="#2b1a0e" />
      </g>
      <g v-else-if="kind === 'moon'">
        <path d="M30 2 L70 2 L60 98 L40 98 Z" fill="#9fb3d1" opacity="0.18" />
        <circle cx="50" cy="16" r="12" fill="#dfe6f0" opacity="0.6" />
      </g>
      <!-- Bedroom -->
      <g v-else-if="kind === 'wardrobe'">
        <rect x="8" y="2" width="84" height="96" fill="#2e1d14" />
        <rect x="14" y="10" width="34" height="84" fill="#26170f" /><rect x="52" y="10" width="34" height="84" fill="#26170f" />
        <circle cx="46" cy="52" r="2.5" fill="#b08d57" /><circle cx="54" cy="52" r="2.5" fill="#b08d57" />
        <rect x="48" y="10" width="4" height="84" fill="#000" opacity="0.8" />
      </g>
      <g v-else-if="kind === 'bed'">
        <rect x="2" y="10" width="14" height="70" fill="#3a2414" />
        <rect x="14" y="40" width="84" height="30" fill="#d9d0c0" />
        <rect x="14" y="52" width="84" height="18" fill="#7a2e3a" />
        <rect x="14" y="70" width="84" height="8" fill="#2b1a0e" />
        <rect x="18" y="78" width="80" height="16" fill="#050303" />
      </g>
      <g v-else-if="kind === 'vanity'">
        <ellipse cx="50" cy="26" rx="26" ry="22" fill="#5a4020" /><ellipse cx="50" cy="26" rx="20" ry="17" fill="#3d4a52" />
        <rect x="8" y="50" width="84" height="16" fill="#3a2414" /><rect x="12" y="66" width="10" height="30" fill="#2b1a0e" /><rect x="78" y="66" width="10" height="30" fill="#2b1a0e" />
        <rect x="56" y="44" width="18" height="6" fill="#8a7a5a" />
      </g>
      <g v-else-if="kind === 'pillow'">
        <ellipse cx="50" cy="50" rx="46" ry="30" fill="#efe7da" />
        <ellipse cx="50" cy="52" rx="16" ry="10" fill="#d4c9b8" />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.pendulum {
  transform-origin: 50px 44px;
  animation: swing 2s ease-in-out infinite alternate;
}
@keyframes swing {
  from { transform: rotate(-9deg); }
  to { transform: rotate(9deg); }
}
</style>
