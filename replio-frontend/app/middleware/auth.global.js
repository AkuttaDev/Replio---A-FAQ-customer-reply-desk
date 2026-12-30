const PUBLIC_PAGES = ['/', '/login', '/verify']

export default defineNuxtRouteMiddleware((to) => {
  const token = useCookie('replio_token')
  if (!token.value && !PUBLIC_PAGES.includes(to.path)) return navigateTo('/login')
  if (token.value && to.path === '/login') return navigateTo('/dashboard')
})
