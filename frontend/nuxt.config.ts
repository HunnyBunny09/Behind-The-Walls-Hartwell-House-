import tailwindcss from '@tailwindcss/vite'
import { defineNuxtConfig } from 'nuxt/config'

// Source layout:   browser -> Nuxt dev server (localhost:3010) -> server/api/[...path].ts -> FastAPI (127.0.0.1:8401)
// Installed game:  `nuxt generate` builds static files that FastAPI serves itself on one local address.
export default defineNuxtConfig({
  compatibilityDate: '2025-05-01',
  devtools: { enabled: false },
  ssr: false,
  devServer: { port: 3010 },
  // Fonts are bundled (no Google Fonts request), so the installed game works offline.
  css: [
    '@fontsource/courier-prime/400.css',
    '@fontsource/courier-prime/700.css',
    '@fontsource/courier-prime/400-italic.css',
    '@fontsource/special-elite/400.css',
    '@fontsource/vt323/400.css',
    '~/assets/css/hartwell.css'
  ],
  vite: {
    plugins: [tailwindcss()]
  },
  runtimeConfig: {
    // Server-only: where the dev proxy forwards allowed /api paths (NUXT_API_TARGET overrides it).
    apiTarget: 'http://127.0.0.1:8401'
  },
  app: {
    pageTransition: { name: 'room', mode: 'out-in' },
    head: {
      title: 'Hartwell House — The Twenty Questions',
      htmlAttrs: { lang: 'en' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'A psychological horror investigation game. Eight rooms. Twenty questions each. One way out.' },
        { name: 'theme-color', content: '#080706' }
      ]
    }
  }
})
