// Login / register pages: already signed-in players go to their dashboard.
export default defineNuxtRouteMiddleware(async () => {
  const { fetchMe } = useAuth()
  if (await fetchMe()) {
    return navigateTo('/dashboard')
  }
})
