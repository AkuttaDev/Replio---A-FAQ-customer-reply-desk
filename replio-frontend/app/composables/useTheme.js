// Theme preference: 'light', 'dark' or 'system'. Saved in localStorage; the
// matching class on <html> switches the colour palette (see main.css).
export function useTheme() {
  const preference = useState('theme-preference', () => 'system')
  const isDark = useState('theme-is-dark', () => false)

  function apply() {
    const dark =
      preference.value === 'dark' ||
      (preference.value === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
    isDark.value = dark
    document.documentElement.classList.toggle('dark', dark)
  }

  function setTheme(value) {
    preference.value = value
    try {
      localStorage.setItem('replio_theme', value)
    } catch {
      // Storage blocked: the choice still applies until the page is closed.
    }
    apply()
  }

  function toggle() {
    setTheme(isDark.value ? 'light' : 'dark')
  }

  function init() {
    try {
      preference.value = localStorage.getItem('replio_theme') || 'system'
    } catch {
      preference.value = 'system'
    }
    apply()
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      if (preference.value === 'system') apply()
    })
  }

  return { preference, isDark, setTheme, toggle, init }
}
