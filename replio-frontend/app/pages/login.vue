<script setup>
definePageMeta({ layout: false })

const { api, token } = useApi()
const route = useRoute()
const mode = ref(route.query.mode === 'register' ? 'register' : 'login')
const form = reactive({ email: '', password: '', confirm: '', business_name: '' })
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  try {
    const isLogin = mode.value === 'login'
    if (!isLogin && form.password !== form.confirm) {
      error.value = 'Passwords do not match.'
      return
    }
    const res = await api(isLogin ? '/auth/login' : '/auth/register', {
      method: 'POST',
      body: isLogin
        ? { email: form.email, password: form.password }
        : { email: form.email, password: form.password, business_name: form.business_name },
    })
    token.value = res.token
    await navigateTo('/dashboard')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-slate-50 px-4">
    <div class="card w-full max-w-sm p-6">
      <h1 class="text-2xl font-bold text-indigo-700">Replio</h1>
      <p class="mb-5 text-sm text-slate-500">AI-drafted replies to your customers' messages.</p>

      <form class="space-y-3" @submit.prevent="submit">
        <div v-if="mode === 'register'">
          <label class="label" for="business">Business name</label>
          <input id="business" v-model="form.business_name" class="input" required maxlength="150" />
        </div>
        <div>
          <label class="label" for="email">Email</label>
          <input id="email" v-model="form.email" type="email" class="input" required autocomplete="email" />
        </div>
        <div>
          <PasswordInput
            id="password"
            v-model="form.password"
            label="Password"
            :minlength="mode === 'register' ? 8 : undefined"
            :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
          />
          <p v-if="mode === 'register'" class="mt-1 text-xs text-slate-500">At least 8 characters.</p>
        </div>
        <div v-if="mode === 'register'">
          <PasswordInput id="confirm" v-model="form.confirm" label="Confirm password" autocomplete="new-password" />
          <p v-if="form.confirm && form.confirm !== form.password" class="mt-1 text-xs text-red-600">
            Passwords do not match.
          </p>
        </div>

        <p v-if="error" class="alert-error">{{ error }}</p>

        <button class="btn btn-primary w-full" :disabled="busy">
          {{ busy ? 'Please wait…' : mode === 'login' ? 'Log in' : 'Create account' }}
        </button>
      </form>

      <button class="mt-4 w-full text-center text-sm text-indigo-700 hover:underline" @click="mode = mode === 'login' ? 'register' : 'login'; error = ''; form.confirm = ''">
        {{ mode === 'login' ? 'New here? Create an account' : 'Already registered? Log in' }}
      </button>
    </div>
  </div>
</template>
