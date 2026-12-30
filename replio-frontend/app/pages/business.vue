<script setup>
const { api } = useApi()
const profile = reactive({ name: '', type: '', hours: '', contact: '', tone: 'friendly' })
const faqs = ref([])
const newFaq = reactive({ question: '', answer: '' })
const editingId = ref(null)
const edit = reactive({ question: '', answer: '' })
const error = ref('')
const notice = ref('')
const busy = ref(false)

async function run(action, message = '') {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    await action()
    notice.value = message
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

onMounted(() =>
  run(async () => {
    Object.assign(profile, await api('/business'))
    faqs.value = await api('/faqs')
  })
)

const saveProfile = () =>
  run(async () => {
    const { name, type, hours, contact, tone } = profile
    Object.assign(profile, await api('/business', { method: 'PUT', body: { name, type, hours, contact, tone } }))
  }, 'Business details saved.')

const addFaq = () =>
  run(async () => {
    faqs.value.push(await api('/faqs', { method: 'POST', body: { ...newFaq } }))
    newFaq.question = ''
    newFaq.answer = ''
  }, 'FAQ added.')

function startEdit(faq) {
  editingId.value = faq.id
  edit.question = faq.question
  edit.answer = faq.answer
}

const saveEdit = (faq) =>
  run(async () => {
    const updated = await api(`/faqs/${faq.id}`, { method: 'PUT', body: { ...edit } })
    faqs.value = faqs.value.map((f) => (f.id === faq.id ? updated : f))
    editingId.value = null
  }, 'FAQ updated.')

function removeFaq(faq) {
  if (!confirm('Delete this FAQ?')) return
  run(async () => {
    await api(`/faqs/${faq.id}`, { method: 'DELETE' })
    faqs.value = faqs.value.filter((f) => f.id !== faq.id)
  }, 'FAQ deleted.')
}
</script>

<template>
  <div class="space-y-8">
    <h1 class="text-2xl font-bold">My business</h1>
    <p v-if="error" class="alert-error">{{ error }}</p>
    <p v-if="notice" class="alert-info">{{ notice }}</p>

    <section>
      <h2 class="mb-3 text-lg font-semibold">Business details</h2>
      <form class="card grid gap-3 p-5 sm:grid-cols-2" @submit.prevent="saveProfile">
        <div>
          <label class="label" for="name">Business name</label>
          <input id="name" v-model="profile.name" class="input" required maxlength="150" />
        </div>
        <div>
          <label class="label" for="type">Type of business</label>
          <input id="type" v-model="profile.type" class="input" maxlength="100" placeholder="e.g. Bakery" />
        </div>
        <div>
          <label class="label" for="hours">Opening hours</label>
          <input id="hours" v-model="profile.hours" class="input" maxlength="255" placeholder="e.g. Mon-Sat 8am-5pm" />
        </div>
        <div>
          <label class="label" for="contact">Contact</label>
          <input id="contact" v-model="profile.contact" class="input" maxlength="255" placeholder="Phone or email" />
        </div>
        <div>
          <label class="label" for="tone">Reply tone</label>
          <select id="tone" v-model="profile.tone" class="input">
            <option value="friendly">Friendly</option>
            <option value="formal">Formal</option>
          </select>
        </div>
        <div class="flex items-end">
          <button class="btn btn-primary" :disabled="busy">Save details</button>
        </div>
      </form>
    </section>

    <section>
      <h2 class="mb-1 text-lg font-semibold">FAQs and prices</h2>
      <p class="mb-3 text-sm text-slate-500">
        Replio answers only from these and your business details, so add prices, availability, delivery and policies here.
      </p>

      <form class="card mb-4 space-y-3 p-5" @submit.prevent="addFaq">
        <div>
          <label class="label" for="new-q">Question</label>
          <input id="new-q" v-model="newFaq.question" class="input" required maxlength="500" placeholder="e.g. Do you offer delivery?" />
        </div>
        <div>
          <label class="label" for="new-a">Answer</label>
          <textarea id="new-a" v-model="newFaq.answer" rows="2" class="input" required maxlength="2000" />
        </div>
        <button class="btn btn-primary" :disabled="busy">Add FAQ</button>
      </form>

      <p v-if="!faqs.length" class="text-sm text-slate-500">No FAQs yet.</p>
      <ul v-else class="space-y-3">
        <li v-for="faq in faqs" :key="faq.id" class="card p-4">
          <template v-if="editingId === faq.id">
            <div class="space-y-2">
              <input v-model="edit.question" class="input" maxlength="500" />
              <textarea v-model="edit.answer" rows="2" class="input" maxlength="2000" />
              <div class="flex gap-2">
                <button class="btn btn-primary" :disabled="busy" @click="saveEdit(faq)">Save</button>
                <button class="btn btn-secondary" @click="editingId = null">Cancel</button>
              </div>
            </div>
          </template>
          <template v-else>
            <p class="font-medium">{{ faq.question }}</p>
            <p class="mt-1 whitespace-pre-wrap text-sm text-slate-600">{{ faq.answer }}</p>
            <div class="mt-3 flex items-center gap-2">
              <button class="btn btn-secondary" @click="startEdit(faq)">Edit</button>
              <button class="btn btn-danger" :disabled="busy" @click="removeFaq(faq)">Delete</button>
              <span v-if="faq.source === 'flagged'" class="ml-auto text-xs text-slate-500">Added from an enquiry</span>
            </div>
          </template>
        </li>
      </ul>
    </section>
  </div>
</template>
