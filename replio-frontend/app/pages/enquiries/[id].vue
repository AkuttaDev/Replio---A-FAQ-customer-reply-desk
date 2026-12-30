<script setup>
const route = useRoute()
const { api } = useApi()
const enquiry = ref(null)
const draft = ref('')
const question = ref('')
const answer = ref('')
const error = ref('')
const notice = ref('')
const busy = ref(false)

const url = `/enquiries/${route.params.id}`

function apply(data) {
  enquiry.value = data
  draft.value = data.ai_reply || ''
  if (!question.value) question.value = data.customer_message.slice(0, 500)
}

async function run(action, successMessage = '') {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const data = await action()
    if (data) apply(data)
    notice.value = data?.warning || successMessage
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

const load = () => run(() => api(url))
const save = () => run(() => api(url, { method: 'PATCH', body: { reply: draft.value } }), 'Reply saved.')
const markAnswered = () =>
  run(() => api(url, { method: 'PATCH', body: { reply: draft.value, status: 'Answered' } }), 'Marked as answered.')

function regenerate() {
  const edited = draft.value !== (enquiry.value.ai_reply || '')
  if (edited && !confirm('Regenerating will replace your edits. Continue?')) return
  run(() => api(`${url}/regenerate`, { method: 'POST' }), 'New reply drafted.')
}

function saveAnswer() {
  run(async () => {
    const data = await api(`${url}/answer`, {
      method: 'POST',
      body: { answer: answer.value, question: question.value },
    })
    answer.value = ''
    return data
  }, 'Answer saved to your FAQs. Review the new draft below.')
}

async function copy() {
  try {
    await navigator.clipboard.writeText(draft.value)
    error.value = ''
    notice.value = 'Reply copied.'
  } catch {
    error.value = 'Could not copy. Select the text and copy it manually.'
  }
}

onMounted(load)
</script>

<template>
  <div>
    <NuxtLink to="/dashboard" class="text-sm text-indigo-700 hover:underline">← Back to dashboard</NuxtLink>

    <p v-if="error" class="alert-error mt-4">{{ error }}</p>
    <p v-if="notice" class="alert-info mt-4">{{ notice }}</p>
    <p v-if="!enquiry && !error" class="mt-6 text-slate-500">Loading…</p>

    <div v-if="enquiry" class="mt-4 space-y-5">
      <div class="flex items-center gap-3">
        <h1 class="text-2xl font-bold">Enquiry #{{ enquiry.id }}</h1>
        <StatusBadge :status="enquiry.status" />
        <span class="ml-auto text-sm text-slate-500">{{ formatDate(enquiry.created_at) }}</span>
      </div>

      <section class="card p-5">
        <h2 class="label">Customer message</h2>
        <p class="whitespace-pre-wrap">{{ enquiry.customer_message }}</p>
      </section>

      <section v-if="enquiry.status === 'Flagged'" class="card border-red-200 bg-red-50 p-5">
        <h2 class="font-semibold text-red-800">Replio couldn't answer this from your business information</h2>
        <p class="mb-3 text-sm text-red-700">
          Add the answer once. It is saved to your FAQs, so similar questions are answered automatically next time.
        </p>
        <form class="space-y-3" @submit.prevent="saveAnswer">
          <div>
            <label class="label" for="question">Question to remember</label>
            <input id="question" v-model="question" class="input" maxlength="500" />
            <p class="mt-1 text-xs text-slate-500">Reword it as a general question if you like.</p>
          </div>
          <div>
            <label class="label" for="answer">Your answer</label>
            <textarea id="answer" v-model="answer" rows="3" maxlength="2000" class="input" />
          </div>
          <button class="btn btn-primary" :disabled="busy || !answer.trim()">Save answer and redraft reply</button>
        </form>
      </section>

      <section class="card p-5">
        <h2 class="label">Reply</h2>
        <textarea
          v-model="draft"
          rows="6"
          class="input"
          :readonly="enquiry.status === 'Answered'"
          placeholder="No reply yet. Write one yourself or regenerate."
        />
        <div class="mt-3 flex flex-wrap gap-2">
          <template v-if="enquiry.status !== 'Answered'">
            <button class="btn btn-secondary" :disabled="busy" @click="save">Save edits</button>
            <button class="btn btn-secondary" :disabled="busy" @click="regenerate">Regenerate</button>
            <button class="btn btn-primary" :disabled="busy" @click="markAnswered">Mark as answered</button>
          </template>
          <button class="btn btn-secondary" :disabled="!draft" @click="copy">Copy reply</button>
        </div>
        <p v-if="enquiry.resolved_at" class="mt-3 text-sm text-slate-500">
          Answered {{ formatDate(enquiry.resolved_at) }}
        </p>
      </section>
    </div>
  </div>
</template>
