export default defineNuxtRouteMiddleware((to) => {
  const token = useCookie('replio_token')
  const onLoginPage = to.path === '/login'
  const isPublic = onLoginPage || to.path === '/verify'
  if (!token.value && !isPublic) return navigateTo('/login')
  if (token.value && onLoginPage) return navigateTo('/')
})
