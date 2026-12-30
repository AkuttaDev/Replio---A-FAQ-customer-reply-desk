<script setup>
definePageMeta({ layout: false })

const route = useRoute()
const { api, token } = useApi()
const state = ref('loading') // loading | ok | error
const message = ref('')

onMounted(async () => {
  const value = route.query.token
  if (typeof value !== 'string' || !value) {
    state.value = 'error'
    message.value = 'This verification link is incomplete.'
    return
  }
  try {
    await api('/auth/verify-email', { method: 'POST', body: { token: value } })
    state.value = 'ok'
  } catch (e) {
    state.value = 'error'
    message.value = e.message
  }
})
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-slate-50 px-4">
    <div class="card w-full max-w-sm p-6 text-center">
      <h1 class="mb-3 text-2xl font-bold text-indigo-700">Replio</h1>
      <p v-if="state === 'loading'" class="text-slate-500">Verifying your email…</p>
      <template v-else-if="state === 'ok'">
        <p class="alert-info mb-4">Your email is verified. You can now draft replies.</p>
        <NuxtLink :to="token ? '/dashboard' : '/login'" class="btn btn-primary w-full">
          {{ token ? 'Go to dashboard' : 'Log in' }}
        </NuxtLink>
      </template>
      <template v-else>
        <p class="alert-error mb-4">{{ message }}</p>
        <NuxtLink to="/login" class="btn btn-secondary w-full">Back to log in</NuxtLink>
      </template>
    </div>
  </div>
</template>
