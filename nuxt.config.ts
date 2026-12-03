import tailwindcss from '@tailwindcss/vite'
import { defineNuxtConfig } from 'nuxt/config'

// Where the FastAPI server runs. The browser only ever talks to the Nuxt origin;
// /api/** is proxied, so the HttpOnly session cookie is first-party.
const apiTarget = (process.env.NUXT_API_TARGET || 'http://127.0.0.1:8000').replace(/\/$/, '')

export default defineNuxtConfig({
  compatibilityDate: '2025-05-01',
  devtools: { enabled: false },
  // The game is a client-side app backed by the authoritative API.
  ssr: false,
  css: ['~/assets/css/hartwell.css'],
  vite: {
    plugins: [tailwindcss()]
  },
  routeRules: {
    '/api/**': { proxy: `${apiTarget}/api/**` }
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
      ],
      link: [
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Courier+Prime:ital,wght@0,400;0,700;1,400&family=Special+Elite&family=VT323&display=swap'
        }
      ]
    }
  }
})
