<script setup>
const { api } = useApi()
const stats = ref(null)
const enquiries = ref([])
const filter = ref('')
const error = ref('')
const loading = ref(true)

const cards = computed(() => {
  if (!stats.value) return []
  const s = stats.value.by_status
  return [
    { label: 'All enquiries', value: '', count: stats.value.total },
    { label: 'Pending', value: 'Pending', count: s.Pending },
    { label: 'Flagged', value: 'Flagged', count: s.Flagged },
    { label: 'Answered', value: 'Answered', count: s.Answered },
  ]
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [summary, list] = await Promise.all([
      api('/dashboard'),
      api('/enquiries', { query: filter.value ? { status: filter.value } : {} }),
    ])
    stats.value = summary
    enquiries.value = list
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(filter, load)
</script>

<template>
  <div>
    <div class="mb-6 flex items-center justify-between">
      <h1 class="text-2xl font-bold">Dashboard</h1>
      <NuxtLink to="/new" class="btn btn-primary">New enquiry</NuxtLink>
    </div>

    <p v-if="error" class="alert-error mb-4">{{ error }}</p>

    <div v-if="stats" class="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
      <button
        v-for="card in cards"
        :key="card.label"
        class="card p-4 text-left"
        :class="filter === card.value ? 'ring-2 ring-indigo-400' : ''"
        @click="filter = card.value"
      >
        <p class="text-sm text-slate-500">{{ card.label }}</p>
        <p class="text-3xl font-bold">{{ card.count }}</p>
        <p v-if="card.value === 'Flagged' && card.count" class="mt-1 text-xs text-red-600">Needs your answer</p>
      </button>
    </div>

    <p v-if="loading && !stats" class="text-slate-500">Loading…</p>

    <div v-else-if="enquiries.length" class="card divide-y divide-slate-100">
      <NuxtLink
        v-for="enquiry in enquiries"
        :key="enquiry.id"
        :to="`/enquiries/${enquiry.id}`"
        class="block p-4 hover:bg-slate-50"
      >
        <div class="mb-1 flex items-center gap-3">
          <StatusBadge :status="enquiry.status" />
          <span class="text-xs text-slate-500">{{ formatDate(enquiry.created_at) }}</span>
        </div>
        <p class="truncate text-sm">{{ enquiry.customer_message }}</p>
      </NuxtLink>
    </div>

    <div v-else-if="!loading" class="card p-8 text-center text-slate-500">
      <p v-if="filter">No {{ filter.toLowerCase() }} enquiries.</p>
      <p v-else>
        No enquiries yet.
        <NuxtLink to="/new" class="text-indigo-700 hover:underline">Paste in your first customer message.</NuxtLink>
      </p>
    </div>
  </div>
</template>
