<script setup>
const { api } = useApi()
const { preference, setTheme } = useTheme()
const me = useState('me', () => null)
const form = reactive({ current: '', next: '', confirm: '' })
const error = ref('')
const notice = ref('')
const busy = ref(false)
const resendMessage = ref('')

const themes = [
  { value: 'light', label: 'Light' },
  { value: 'dark', label: 'Dark' },
  { value: 'system', label: 'Match my device' },
]

onMounted(async () => {
  try {
    me.value = await api('/auth/me')
  } catch (e) {
    error.value = e.message
  }
})

async function changePassword() {
  error.value = ''
  notice.value = ''
  if (form.next !== form.confirm) {
    error.value = 'New passwords do not match.'
    return
  }
  busy.value = true
  try {
    const res = await api('/auth/change-password', {
      method: 'POST',
      body: { current_password: form.current, new_password: form.next },
    })
    notice.value = res.message
    form.current = form.next = form.confirm = ''
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function resend() {
  resendMessage.value = ''
  try {
    resendMessage.value = (await api('/auth/resend-verification', { method: 'POST' })).message
  } catch (e) {
    resendMessage.value = e.message
  }
}
</script>

<template>
  <div class="space-y-8">
    <h1 class="text-2xl font-bold">Settings</h1>

    <section>
      <h2 class="mb-3 text-lg font-semibold">Appearance</h2>
      <div class="card flex flex-wrap gap-2 p-5" role="group" aria-label="Theme">
        <button
          v-for="theme in themes"
          :key="theme.value"
          type="button"
          class="btn btn-secondary"
          :class="preference === theme.value ? 'ring-2 ring-indigo-400' : ''"
          :aria-pressed="preference === theme.value"
          @click="setTheme(theme.value)"
        >
          {{ theme.label }}
        </button>
      </div>
    </section>

    <section>
      <h2 class="mb-3 text-lg font-semibold">Account</h2>
      <div class="card space-y-2 p-5">
        <p class="text-sm text-slate-500">Email</p>
        <p v-if="me" class="flex flex-wrap items-center gap-3">
          <span class="font-medium">{{ me.email }}</span>
          <span
            class="rounded-full px-2.5 py-0.5 text-xs font-medium"
            :class="me.email_verified ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-800'"
          >
            {{ me.email_verified ? 'Verified' : 'Not verified' }}
          </span>
          <button v-if="!me.email_verified" class="text-sm text-indigo-700 underline" @click="resend">Resend email</button>
        </p>
        <p v-if="resendMessage" class="text-sm text-slate-600">{{ resendMessage }}</p>
        <p class="pt-2 text-sm text-slate-500">
          Business name, opening hours, tone and FAQs are in
          <NuxtLink to="/business" class="text-indigo-700 underline">My business</NuxtLink>.
        </p>
      </div>
    </section>

    <section>
      <h2 class="mb-3 text-lg font-semibold">Change password</h2>
      <form class="card max-w-md space-y-3 p-5" @submit.prevent="changePassword">
        <PasswordInput id="current" v-model="form.current" label="Current password" autocomplete="current-password" />
        <PasswordInput id="next" v-model="form.next" label="New password" autocomplete="new-password" :minlength="8" />
        <PasswordInput id="confirm" v-model="form.confirm" label="Confirm new password" autocomplete="new-password" />
        <p v-if="error" class="alert-error">{{ error }}</p>
        <p v-if="notice" class="alert-info">{{ notice }}</p>
        <button class="btn btn-primary" :disabled="busy">Update password</button>
      </form>
    </section>
  </div>
</template>
