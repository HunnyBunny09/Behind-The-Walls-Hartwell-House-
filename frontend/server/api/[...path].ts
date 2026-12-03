// Development proxy with an allow-list: only these API paths are forwarded to
// the FastAPI backend; anything else gets 404 here and never reaches it.
// (In the installed game there is no Nuxt server: FastAPI serves the page and
// /api itself, and its own route table + host/origin checks play this role.)
const GAME = '[0-9a-f]{32}'
const ALLOW: [string, RegExp][] = [
  ['GET', /^\/api\/auth\/me$/],
  ['POST', /^\/api\/auth\/(register|login|logout|forgot-password|reset-password)$/],
  ['GET', /^\/api\/profile$/],
  ['PATCH', /^\/api\/profile\/username$/],
  ['POST', /^\/api\/profile\/password$/],
  ['GET', /^\/api\/games(\/current)?$/],
  ['POST', /^\/api\/games$/],
  ['GET', new RegExp(`^/api/games/${GAME}(/certificate)?$`)],
  ['POST', new RegExp(`^/api/games/${GAME}/(ask|guess|hint|inspect|event|pause|resume|abandon|escape)$`)],
  ['POST', new RegExp(`^/api/games/${GAME}/rooms/[a-z_]+/enter$`)],
  ['GET', /^\/api\/(leaderboard|rules|health)$/],
  ['GET', /^\/api\/setup\/status$/],
  ['POST', /^\/api\/setup\/(test-key|test-email|save)$/]
]

export default defineEventHandler((event) => {
  const url = getRequestURL(event)
  const allowed = ALLOW.some(([method, pattern]) => method === event.method && pattern.test(url.pathname))
  if (!allowed) {
    throw createError({ statusCode: 404, statusMessage: 'Not found' })
  }
  const target = useRuntimeConfig(event).apiTarget.replace(/\/$/, '')
  return proxyRequest(event, `${target}${url.pathname}${url.search}`)
})
