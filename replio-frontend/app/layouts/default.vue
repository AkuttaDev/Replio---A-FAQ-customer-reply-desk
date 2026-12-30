<script setup>
const { api, token } = useApi()
const me = useState('me', () => null)
const resendBusy = ref(false)
const resendMessage = ref('')

onMounted(async () => {
  try {
    me.value = await api('/auth/me')
  } catch {
    // The banner is optional; api() already redirects if the session expired.
  }
})

async function resend() {
  resendBusy.value = true
  resendMessage.value = ''
  try {
    resendMessage.value = (await api('/auth/resend-verification', { method: 'POST' })).message
  } catch (e) {
    resendMessage.value = e.message
  } finally {
    resendBusy.value = false
  }
}

const links = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/new', label: 'New enquiry' },
  { to: '/business', label: 'My business' },
  { to: '/settings', label: 'Settings' },
]

async function logout() {
  token.value = null
  me.value = null
  await navigateTo('/login')
}
</script>

<template>
  <div class="min-h-screen bg-slate-50 text-slate-800">
    <header class="border-b border-slate-200 bg-paper">
      <nav class="mx-auto flex max-w-4xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <span class="text-lg font-bold text-indigo-700">Replio</span>
        <NuxtLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="text-sm text-slate-600 hover:text-indigo-700"
          exact-active-class="font-semibold text-indigo-700!"
        >
          {{ link.label }}
        </NuxtLink>
        <div class="ml-auto flex items-center gap-3">
          <ThemeToggle />
          <button class="text-sm text-slate-500 hover:text-slate-800" @click="logout">Log out</button>
        </div>
      </nav>
    </header>
    <div v-if="me && !me.email_verified" class="border-b border-amber-200 bg-amber-50">
      <div class="mx-auto flex max-w-4xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 text-sm text-amber-900">
        <span>Verify your email ({{ me.email }}) to start drafting replies.</span>
        <button class="font-medium underline disabled:opacity-50" :disabled="resendBusy" @click="resend">Resend email</button>
        <span v-if="resendMessage">{{ resendMessage }}</span>
      </div>
    </div>
    <main class="mx-auto max-w-4xl px-4 py-6">
      <slot />
    </main>
  </div>
</template>
