// Protects every page that needs an account. The API enforces this too —
// this middleware only gives a friendly redirect.
export default defineNuxtRouteMiddleware(async (to) => {
  const { fetchMe } = useAuth()
  const player = await fetchMe()
  if (!player) {
    return navigateTo({ path: '/login', query: { next: to.fullPath } })
  }
})
