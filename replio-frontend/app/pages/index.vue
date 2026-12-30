<script setup>
definePageMeta({ layout: false })
useSeoMeta({
  title: 'Replio: fast, accurate replies to your customers',
  description: 'Replio drafts replies to customer messages from your own prices, hours and FAQs, and asks you when it does not know.',
})

const token = useCookie('replio_token')
const year = new Date().getFullYear()

const steps = [
  { title: 'Tell Replio about your business', text: 'Add your opening hours, prices and the questions customers ask most. You do this once.' },
  { title: 'Paste a customer message', text: 'Replio drafts a reply using only what you added. It never invents prices, stock or promises.' },
  { title: 'Review, then send', text: 'Edit the draft if you like and copy it back into the chat. If Replio could not answer, add the answer once and it is saved for next time.' },
]

const features = [
  { title: 'Answers from your information only', text: 'Replies come from your hours, prices and FAQs, so customers get facts instead of guesses.' },
  { title: 'Flags what it does not know', text: 'Unanswered questions wait in your dashboard instead of getting a made-up reply.' },
  { title: 'Learns from every answer you add', text: 'Each answer becomes an FAQ, so similar questions are handled automatically.' },
  { title: 'You approve every reply', text: 'Nothing is sent for you. Review and edit each draft before it reaches a customer.' },
  { title: 'Sounds like your business', text: 'Choose a friendly or formal tone for all your replies.' },
  { title: 'Your data stays yours', text: 'Each business sees only its own messages and FAQs, and accounts need a verified email.' },
]
</script>

<template>
  <div class="min-h-screen bg-paper text-indigo-950">
    <header class="sticky top-0 z-10 border-b border-indigo-100 bg-paper/90 backdrop-blur">
      <nav class="mx-auto flex max-w-5xl items-center gap-6 px-4 py-3">
        <NuxtLink to="/" class="font-serif text-xl font-bold text-indigo-700">Replio</NuxtLink>
        <a href="#how" class="hidden text-sm text-slate-600 hover:text-indigo-700 sm:block">How it works</a>
        <a href="#features" class="hidden text-sm text-slate-600 hover:text-indigo-700 sm:block">Features</a>
        <div class="ml-auto flex items-center gap-4">
          <ThemeToggle />
          <NuxtLink v-if="token" to="/dashboard" class="btn btn-primary">Go to dashboard</NuxtLink>
          <template v-else>
            <NuxtLink to="/login" class="text-sm font-medium text-slate-700 hover:text-indigo-700">Log in</NuxtLink>
            <NuxtLink to="/login?mode=register" class="btn btn-primary">Get started</NuxtLink>
          </template>
        </div>
      </nav>
    </header>

    <section class="bg-linear-to-b from-indigo-50 to-paper">
      <div class="mx-auto grid max-w-5xl items-center gap-10 px-4 py-14 md:grid-cols-2 md:py-20">
        <div>
          <h1 class="font-serif text-4xl font-bold leading-tight sm:text-5xl">
            Fast, accurate replies to your customers' messages
          </h1>
          <p class="mt-5 max-w-md text-lg text-slate-600">
            Replio drafts replies from your own prices, hours and FAQs. When it does not know the answer, it asks you,
            remembers it, and gets it right next time.
          </p>
          <div class="mt-7 flex flex-wrap gap-3">
            <NuxtLink :to="token ? '/dashboard' : '/login?mode=register'" class="btn btn-primary px-5 py-3">
              {{ token ? 'Go to dashboard' : 'Create your account' }}
            </NuxtLink>
            <a href="#how" class="btn btn-secondary px-5 py-3">See how it works</a>
          </div>
        </div>

        <div class="rounded-2xl border border-indigo-100 bg-paper p-4 shadow-xl shadow-indigo-100" aria-label="Example of Replio drafting replies">
          <p class="mb-3 text-xs text-slate-500">Drafting for Ama's Bakery</p>
          <div class="space-y-3 text-sm">
            <div class="max-w-[85%] rounded-2xl rounded-bl-sm bg-slate-100 px-3 py-2">Do you offer delivery to my area?</div>
            <div class="ml-auto max-w-[90%] rounded-2xl rounded-br-sm bg-indigo-600 px-3 py-2 text-white">
              Hi there! Yes, delivery within town costs 15.
            </div>
            <p class="ml-auto max-w-[90%] text-right text-xs text-slate-500">Drafted from your FAQ "Do you offer delivery?"</p>

            <div class="reveal space-y-3 border-t border-slate-100 pt-3">
              <div class="max-w-[85%] rounded-2xl rounded-bl-sm bg-slate-100 px-3 py-2">Can I pay by installments?</div>
              <div class="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-amber-900">
                <p class="font-medium">Flagged for you</p>
                <p class="mt-0.5 text-xs">This is not in your FAQs yet. Add the answer once and Replio remembers it.</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="how" class="mx-auto max-w-5xl scroll-mt-16 px-4 py-16">
      <h2 class="font-serif text-3xl font-bold">How it works</h2>
      <ol class="mt-8 max-w-2xl space-y-7">
        <li v-for="(step, i) in steps" :key="step.title" class="flex gap-4">
          <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-sm font-semibold text-white">{{ i + 1 }}</span>
          <div>
            <h3 class="font-semibold">{{ step.title }}</h3>
            <p class="mt-1 text-slate-600">{{ step.text }}</p>
          </div>
        </li>
      </ol>
    </section>

    <section id="features" class="scroll-mt-16 bg-slate-50">
      <div class="mx-auto max-w-5xl px-4 py-16">
        <h2 class="font-serif text-3xl font-bold">Built so you stay in charge</h2>
        <dl class="mt-8 grid gap-x-10 gap-y-7 sm:grid-cols-2">
          <div v-for="feature in features" :key="feature.title" class="border-l-2 border-indigo-300 pl-4">
            <dt class="font-semibold">{{ feature.title }}</dt>
            <dd class="mt-1 text-sm text-slate-600">{{ feature.text }}</dd>
          </div>
        </dl>
      </div>
    </section>

    <section class="bg-indigo-600 text-white">
      <div class="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-4 py-12">
        <div>
          <h2 class="font-serif text-2xl font-bold">Stop retyping the same answers</h2>
          <p class="mt-1 text-white/80">Add your first FAQs and draft a reply today.</p>
        </div>
        <NuxtLink :to="token ? '/dashboard' : '/login?mode=register'" class="btn bg-white px-5 py-3 text-indigo-700 hover:bg-white/90">
          {{ token ? 'Go to dashboard' : 'Create your account' }}
        </NuxtLink>
      </div>
    </section>

    <footer class="mx-auto flex max-w-5xl items-center justify-between px-4 py-6 text-sm text-slate-500">
      <span>&copy; {{ year }} Replio</span>
      <NuxtLink v-if="!token" to="/login" class="hover:text-indigo-700">Log in</NuxtLink>
    </footer>
  </div>
</template>

<style scoped>
.reveal {
  animation: reveal 0.6s ease-out 1.8s both;
}
@keyframes reveal {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: none; }
}
@media (prefers-reduced-motion: reduce) {
  .reveal { animation: none; }
}
</style>
