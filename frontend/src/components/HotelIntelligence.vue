<script setup>
import { ref } from 'vue'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const question = ref('What is the cheapest available saved hotel night?')
const trace = ref(null)
const busy = ref(false)
const error = ref('')

async function ask() {
  busy.value = true
  error.value = ''
  try {
    const response = await fetch(`${API_URL}/api/hotels/ask`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question.value }),
    })
    const body = await response.json()
    if (!response.ok) throw new Error(body.detail || 'The question could not be answered.')
    trace.value = body
  } catch (reason) { error.value = reason.message }
  finally { busy.value = false }
}
</script>

<template>
  <section class="hotel-bi view">
    <header><span class="eyebrow">Assignment 2 · saved hotel intelligence</span><h1>Ask your local hotels.</h1><p>The assistant queries only saved SQLite hotel records. Nightly rates and availability are simulated classroom data.</p></header>
    <form @submit.prevent="ask"><label for="hotel-question">Hotel question</label><div><input id="hotel-question" v-model="question" required maxlength="300"><button class="primary" type="submit" :disabled="busy">{{ busy ? 'Checking…' : 'Ask' }}</button></div></form>
    <p v-if="error" class="rag-error" role="alert">{{ error }}</p>
    <article v-if="trace" class="rag-answer" aria-live="polite"><span>{{ trace.source }} answer</span><h2>Grounded answer</h2><p>{{ trace.answer }}</p></article>
    <section v-if="trace" class="rag-trace"><h2>Complete retrieval trace</h2><dl><div><dt>1. User question</dt><dd>{{ trace.question }}</dd></div><div><dt>2. LLM-proposed SQL</dt><dd><code>{{ trace.proposed_sql }}</code></dd></div><div><dt>3. Validated SQL executed</dt><dd><code>{{ trace.executed_sql }}</code></dd></div><div><dt>4. Retrieved records</dt><dd><pre>{{ JSON.stringify(trace.records, null, 2) }}</pre></dd></div></dl></section>
  </section>
</template>
