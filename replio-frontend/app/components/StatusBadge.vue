<script setup>
defineProps({ status: { type: String, required: true } })

const styles = {
  Pending: 'bg-amber-100 text-amber-800',
  Flagged: 'bg-red-100 text-red-700',
  Answered: 'bg-green-100 text-green-700',
}
</script>

<template>
  <span class="rounded-full px-2.5 py-0.5 text-xs font-medium" :class="styles[status] || 'bg-slate-100 text-slate-700'">
    {{ status }}
  </span>
</template>
