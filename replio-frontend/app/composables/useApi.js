// One place for talking to the Flask API: base URL, login token, error messages.
export function useApi() {
  const config = useRuntimeConfig()
  const token = useCookie('replio_token', { maxAge: 60 * 60 * 12, sameSite: 'lax' })

  async function api(path, options = {}) {
    try {
      return await $fetch(path, {
        baseURL: config.public.apiBase,
        ...options,
        headers: {
          ...(options.headers || {}),
          ...(token.value ? { Authorization: `Bearer ${token.value}` } : {}),
        },
      })
    } catch (err) {
      const status = err?.response?.status ?? err?.status
      if (status === 401 && token.value) {
        // Session expired: send the owner back to log in.
        token.value = null
        await navigateTo('/login')
      }
      throw new Error(
        err?.data?.error || err?.data?.msg || 'Could not reach the server. Check your connection and try again.'
      )
    }
  }

  return { api, token }
}
