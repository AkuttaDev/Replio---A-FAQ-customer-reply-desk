<script setup>
const { api } = useApi()
const message = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  try {
    const res = await api('/enquiries', { method: 'POST', body: { customer_message: message.value } })
    await navigateTo(`/enquiries/${res.id}`)
  } catch (e) {
    error.value = e.message
    busy.value = false
  }
}
</script>

<template>
  <div>
    <h1 class="mb-1 text-2xl font-bold">New enquiry</h1>
    <p class="mb-5 text-sm text-slate-500">Paste a customer's message. Replio drafts a reply from your business information.</p>

    <form class="card space-y-3 p-5" @submit.prevent="submit">
      <label class="label" for="message">Customer message</label>
      <textarea id="message" v-model="message" rows="6" maxlength="2000" class="input" placeholder="e.g. Hi, do you deliver on Sundays?" />
      <div class="flex items-center justify-between">
        <span class="text-xs text-slate-500">{{ message.length }} / 2000</span>
        <button class="btn btn-primary" :disabled="busy || !message.trim()">
          {{ busy ? 'Drafting reply…' : 'Draft reply' }}
        </button>
      </div>
      <p v-if="error" class="alert-error">{{ error }}</p>
    </form>
  </div>
</template>
