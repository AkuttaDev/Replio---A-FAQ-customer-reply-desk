// The API sends UTC times without a timezone marker, so add one before parsing.
export function formatDate(iso) {
  if (!iso) return ''
  const hasZone = /[zZ]$|[+-]\d\d:?\d\d$/.test(iso)
  return new Date(hasZone ? iso : iso + 'Z').toLocaleString([], {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}
