<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import MarketWorkstation from './components/MarketWorkstation.vue'
import HotelIntelligence from './components/HotelIntelligence.vue'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const screen = ref('landing')
const supportOpen = ref(false)
const session = ref(null)
const history = ref([])
const personalization = ref(null)
const profile = ref(null)
const error = ref('')
const busy = ref(false)
const paused = ref(false)
const activeSeconds = ref(0)
const feedback = ref(null)
const reflection = ref(null)
const chatMessages = ref([])
const chatDraft = ref('')
const profileName = ref('')
let timer
let lastTick

const TOTAL_SECONDS = 70
const cycle = computed(() => Math.min(7, Math.floor(activeSeconds.value / 10) + 1))
const withinCycle = computed(() => activeSeconds.value % 10)
const phase = computed(() => withinCycle.value < 4 ? 'inhale' : 'exhale')
const phaseDuration = computed(() => phase.value === 'inhale' ? 4 : 6)
const phaseElapsed = computed(() => phase.value === 'inhale' ? withinCycle.value : withinCycle.value - 4)
const phaseRemaining = computed(() => Math.max(1, Math.ceil(phaseDuration.value - phaseElapsed.value)))
const progress = computed(() => Math.min(100, activeSeconds.value / TOTAL_SECONDS * 100))
const completedCycles = computed(() => Math.min(7, Math.floor(activeSeconds.value / 10)))
const recommendation = computed(() => {
  if (profile.value?.current_state === 'review_only') return 'Review your saved history first. You can still start the exercise.'
  if (profile.value?.current_state === 'low_stimulation') return 'Use the reduced-motion cue with the same 4-in / 6-out pace.'
  return personalization.value?.completed_sessions
    ? 'Your usual paced-breathing skill is available again.'
    : 'Paced breathing is available when you choose to begin.'
})
const calendarDays = computed(() => {
  const now = new Date()
  const first = new Date(now.getFullYear(), now.getMonth(), 1)
  const count = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate()
  const sessionsByDay = new Map(history.value.map(item => [new Date(item.started_at).getDate(), item.status]))
  return [
    ...Array.from({ length: first.getDay() }, () => null),
    ...Array.from({ length: count }, (_, index) => ({ day: index + 1, status: sessionsByDay.get(index + 1) || null })),
  ]
})
const calendarLabel = computed(() => new Intl.DateTimeFormat('en-US', { month: 'long', year: 'numeric' }).format(new Date()))

const support = {
  immediate: 'If there is immediate danger, contact local emergency services now.',
  scope: 'This coursework prototype is not monitored and cannot provide emergency help. These resources are for the United States.',
}

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, { headers: { 'Content-Type': 'application/json' }, ...options })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || 'The request could not be completed.')
  }
  return response.status === 204 ? null : response.json()
}

async function loadOverview() {
  try {
    ;[history.value, personalization.value, profile.value, chatMessages.value] = await Promise.all([request('/api/skill-sessions'), request('/api/personalization'), request('/api/profile'), request('/api/chat/messages')])
    profileName.value = profile.value.display_name
  } catch (reason) { error.value = `Saved history is unavailable. ${reason.message}` }
}

async function updateProfile(changes) {
  if (!profile.value) return
  const next = { display_name: profile.value.display_name, current_state: profile.value.current_state, prefers_reduced_motion: profile.value.prefers_reduced_motion, ...changes }
  try {
    profile.value = await request('/api/profile', { method: 'PATCH', body: JSON.stringify(next) })
  } catch (reason) { error.value = `Your check-in could not be saved. ${reason.message}` }
}

async function saveProfileName() {
  const name = profileName.value.trim()
  if (!name) return
  await updateProfile({ display_name: name })
}

async function sendChat() {
  const content = chatDraft.value.trim()
  if (!content || busy.value) return
  chatMessages.value.push({ role: 'user', content, created_at: new Date().toISOString() })
  chatDraft.value = ''
  busy.value = true
  try {
    const result = await request('/api/chat/messages', { method: 'POST', body: JSON.stringify({ content }) })
    chatMessages.value.push(result.reply)
    if (result.should_open_support) openSupport()
  } catch (reason) { error.value = `Chat is unavailable. ${reason.message}` }
  finally { busy.value = false }
}

function openSection(name) { clearInterval(timer); screen.value = name; error.value = '' }

function openSupport() {
  if (screen.value === 'exercise' && !paused.value) paused.value = true
  supportOpen.value = true
}

function tick(now) {
  if (!lastTick) lastTick = now
  if (!paused.value) activeSeconds.value += (now - lastTick) / 1000
  lastTick = now
  if (activeSeconds.value >= TOTAL_SECONDS) { activeSeconds.value = TOTAL_SECONDS; completeSession() }
}

function startTimer() {
  clearInterval(timer)
  lastTick = performance.now()
  timer = window.setInterval(() => tick(performance.now()), 100)
}

async function beginExercise() {
  busy.value = true
  error.value = ''
  try {
    const created = await request('/api/skills/paced-breathing/sessions', { method: 'POST', body: JSON.stringify({ skill: 'paced_breathing' }) })
    session.value = created.session
    activeSeconds.value = 0
    feedback.value = null
    reflection.value = null
    paused.value = false
    screen.value = 'exercise'
    startTimer()
  } catch (reason) { error.value = `The exercise could not start because a session record could not be created. ${reason.message}` }
  finally { busy.value = false }
}

async function saveOutcome(status) {
  clearInterval(timer)
  if (!session.value) return
  try {
    session.value = await request(`/api/skill-sessions/${session.value.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status, active_seconds: Number(activeSeconds.value.toFixed(2)), completed_cycles: status === 'completed' ? 7 : completedCycles.value, feedback: feedback.value }),
    })
  } catch (reason) { error.value = `This attempt may not have been saved. ${reason.message}` }
}

async function completeSession() {
  if (screen.value !== 'exercise') return
  screen.value = 'complete'
  await saveOutcome('completed')
  await loadOverview()
}

async function stopSession() { screen.value = 'complete'; await saveOutcome('stopped'); await loadOverview() }
function togglePause() { paused.value = !paused.value; lastTick = performance.now() }

async function requestReflection() {
  if (!session.value) return
  busy.value = true
  error.value = ''
  try {
    session.value = await request(`/api/skill-sessions/${session.value.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: session.value.status, active_seconds: session.value.active_seconds, completed_cycles: session.value.completed_cycles, feedback: feedback.value }),
    })
    reflection.value = await request(`/api/skill-sessions/${session.value.id}/reflection`, { method: 'POST', body: JSON.stringify({ feedback: feedback.value }) })
    await loadOverview()
  } catch (reason) {
    reflection.value = { reflection: 'Thanks for checking in. You can finish here or choose what happens next.', source: 'fallback' }
    error.value = `The optional reflection service was unavailable. Your session is still available. ${reason.message}`
  } finally { busy.value = false }
}

async function deleteSession(id) {
  try { await request(`/api/skill-sessions/${id}`, { method: 'DELETE' }); await loadOverview() }
  catch (reason) { error.value = reason.message }
}

function resetToLanding() {
  clearInterval(timer)
  screen.value = 'landing'
  session.value = null
  reflection.value = null
  feedback.value = null
  error.value = ''
}

function formatDate(value) { return new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) }
onMounted(loadOverview)
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="app-shell" :class="{ contracted: screen === 'exercise', 'reduce-motion': profile?.prefers_reduced_motion }">
    <header class="steady-header">
      <button class="wordmark" type="button" @click="resetToLanding">Steady<span>·</span></button>
      <nav aria-label="Main navigation"><button type="button" :class="{ active: screen === 'landing' }" @click="openSection('landing')">Home</button><button type="button" :class="{ active: screen === 'hotels' }" @click="openSection('hotels')">Hotels</button><button type="button" :class="{ active: screen === 'market' }" @click="openSection('market')">Market</button><button type="button" :class="{ active: screen === 'activities' }" @click="openSection('activities')">Activities</button><button type="button" :class="{ active: screen === 'history' }" @click="openSection('history')">History</button><button type="button" :class="{ active: screen === 'chat' }" @click="openSection('chat')">Chat</button><button type="button" :class="{ active: screen === 'profile' }" @click="openSection('profile')">Profile</button></nav>
      <button class="support-button" type="button" @click="openSupport">Crisis support</button>
    </header>
    <main>
      <p v-if="error" class="app-error" role="alert">{{ error }}</p>
      <HotelIntelligence v-if="screen === 'hotels'" />
      <MarketWorkstation v-else-if="screen === 'market'" />
      <section v-else-if="screen === 'landing'" class="landing view">
        <div class="intro-copy">
          <span class="eyebrow">One skill. Your choice.</span>
          <h1>A quieter minute,<br><em>at your pace.</em></h1>
          <p>Steady guides a fixed paced-breathing exercise: breathe in for four seconds and out for six. It takes about 70 seconds.</p>
          <div class="boundary"><strong>This is a coursework prototype.</strong> It is not therapy, diagnosis, monitoring, or emergency support. Use only with fictional scenarios for evaluation.</div>
          <div class="actions"><button class="primary" type="button" @click="screen = 'permission'">Start paced breathing</button><button class="quiet" type="button" @click="screen = 'history'">View saved history</button></div>
        </div>
        <aside class="usual-card">
          <span>Jordan's local profile</span>
          <h2>What fits right now?</h2>
          <fieldset class="state-checkin"><legend>Current state</legend><label><input type="radio" name="state" value="ready" :checked="profile?.current_state === 'ready'" @change="updateProfile({ current_state: 'ready' })"> Ready to practice</label><label><input type="radio" name="state" value="low_stimulation" :checked="profile?.current_state === 'low_stimulation'" @change="updateProfile({ current_state: 'low_stimulation' })"> Keep it simple</label><label><input type="radio" name="state" value="review_only" :checked="profile?.current_state === 'review_only'" @change="updateProfile({ current_state: 'review_only' })"> Just reviewing</label></fieldset>
          <label class="motion-choice"><input type="checkbox" :checked="profile?.prefers_reduced_motion" @change="updateProfile({ prefers_reduced_motion: $event.target.checked })"> Reduce motion</label>
          <p class="recommendation"><strong>Suggestion:</strong> {{ recommendation }}</p>
          <dl><div><dt>Pattern</dt><dd>4 in / 6 out</dd></div><div><dt>Cycles</dt><dd>7</dd></div><div><dt>Planned time</dt><dd>70 sec</dd></div></dl>
        </aside>
      </section>
      <section v-else-if="screen === 'activities'" class="dashboard view">
        <div class="page-heading"><span class="eyebrow">Skills library</span><h1>Choose an activity.</h1><p>Each activity is optional. Start, pause, or stop whenever you want.</p></div>
        <div class="activity-grid"><article class="activity-card featured"><span>Available now · about 70 sec</span><h2>Paced breathing</h2><p>A visual 4-second inhale and 6-second exhale, repeated for seven cycles.</p><button class="primary" type="button" @click="screen = 'permission'">Open activity</button></article><article class="activity-card"><span>Self-guided · about 1 min</span><h2>Five senses</h2><p>Notice details around you at your own pace. This prototype provides a simple prompt card.</p><button class="quiet" type="button" @click="screen = 'senses'">View prompts</button></article><article class="activity-card muted"><span>Coursework scope</span><h2>More skills later</h2><p>Only bounded, research-grounded skills are included. Steady does not recommend treatment.</p></article></div>
      </section>
      <section v-else-if="screen === 'senses'" class="permission view narrow"><span class="step-label">Five senses</span><h1>Notice what is here.</h1><p>Look around and privately notice five things you can see, four you can feel, three you can hear, two you can smell, and one you can taste. Nothing is saved.</p><div class="sense-row"><span>5 see</span><span>4 feel</span><span>3 hear</span><span>2 smell</span><span>1 taste</span></div><div class="actions center"><button class="quiet" type="button" @click="openSection('activities')">Back to activities</button><button class="primary" type="button" @click="openSection('landing')">Done</button></div></section>
      <section v-else-if="screen === 'chat'" class="chat-view view">
        <div class="chat-info"><span class="eyebrow">Bounded support chat</span><h1>Talk with Steady.</h1><p>Ask where to find an activity, review your saved use, or talk through your next choice.</p><div class="boundary"><strong>Steady is a coursework chatbot, not a person or therapist.</strong> It cannot diagnose, provide treatment, or monitor safety.</div><button class="quiet" type="button" @click="openSupport">Open crisis support</button></div>
        <div class="chat-panel"><div class="chat-messages" aria-live="polite"><div v-if="!chatMessages.length" class="chat-empty"><strong>Hello, {{ profile?.display_name || 'there' }}.</strong><span>I can help you navigate this prototype. What would you like to do?</span></div><div v-for="(message, index) in chatMessages" :key="`${message.created_at}-${index}`" class="chat-bubble" :class="message.role"><span>{{ message.role === 'assistant' ? 'Steady' : 'You' }}</span><p>{{ message.content }}</p></div></div><form class="chat-compose" @submit.prevent="sendChat"><label for="chat-message">Message Steady</label><div><input id="chat-message" v-model="chatDraft" maxlength="500" autocomplete="off" placeholder="Ask about an activity or your history…"><button class="primary" type="submit" :disabled="busy || !chatDraft.trim()">Send</button></div></form></div>
      </section>
      <section v-else-if="screen === 'profile'" class="dashboard view">
        <div class="page-heading"><span class="eyebrow">Saved locally</span><h1>Your profile.</h1><p>Review what Steady remembers and change it whenever you choose.</p></div><div class="profile-layout"><section class="profile-card"><label for="profile-name">Display name</label><div class="name-edit"><input id="profile-name" v-model="profileName" maxlength="30"><button class="quiet" type="button" @click="saveProfileName">Save name</button></div><fieldset class="state-checkin"><legend>Default check-in</legend><label><input type="radio" name="profile-state" value="ready" :checked="profile?.current_state === 'ready'" @change="updateProfile({ current_state: 'ready' })"> Ready to practice</label><label><input type="radio" name="profile-state" value="low_stimulation" :checked="profile?.current_state === 'low_stimulation'" @change="updateProfile({ current_state: 'low_stimulation' })"> Keep it simple</label><label><input type="radio" name="profile-state" value="review_only" :checked="profile?.current_state === 'review_only'" @change="updateProfile({ current_state: 'review_only' })"> Just reviewing</label></fieldset><label class="motion-choice"><input type="checkbox" :checked="profile?.prefers_reduced_motion" @change="updateProfile({ prefers_reduced_motion: $event.target.checked })"> Reduce interface motion</label></section><aside class="data-card"><h2>What is saved</h2><ul><li>Display name and current check-in</li><li>Reduced-motion preference</li><li>Activity dates, duration, status, and optional feedback</li><li>Messages typed into the prototype chat</li></ul><p>No diagnosis, sensor data, or clinical distress score is created.</p></aside></div>
      </section>
      <section v-else-if="screen === 'permission'" class="permission view narrow">
        <span class="step-label">Before you begin</span><h1>You are allowed to stop.</h1>
        <p>One instruction appears at a time. You can pause, finish early, or open crisis-support information whenever you choose. Stopping has no penalty.</p>
        <div class="rhythm-preview"><div><b>4</b><span>seconds in</span></div><i></i><div><b>6</b><span>seconds out</span></div></div>
        <div class="actions center"><button class="primary" type="button" :disabled="busy" @click="beginExercise">{{ busy ? 'Starting…' : 'Begin' }}</button><button class="quiet" type="button" @click="resetToLanding">Choose another time</button></div>
      </section>
      <section v-else-if="screen === 'exercise'" class="exercise view" aria-live="polite">
        <div class="exercise-meta"><span>Cycle {{ cycle }} of 7</span><span>{{ Math.ceil(TOTAL_SECONDS - activeSeconds) }} sec planned</span></div>
        <div class="breath-stage" :class="[phase, { paused }]"><div class="breath-orb" aria-hidden="true"></div><div class="breath-copy"><span>{{ paused ? 'Paused' : phase === 'inhale' ? 'Breathe in' : 'Breathe out' }}</span><strong>{{ paused ? '—' : phaseRemaining }}</strong></div></div>
        <div class="progress-track" aria-label="Exercise progress"><span :style="{ width: `${progress}%` }"></span></div>
        <div class="exercise-actions"><button class="quiet" type="button" @click="togglePause">{{ paused ? 'Continue' : 'Pause' }}</button><button class="stop" type="button" @click="stopSession">Finish now</button></div>
      </section>
      <section v-else-if="screen === 'complete'" class="completion view narrow">
        <span class="step-label">{{ session?.status === 'completed' ? 'Exercise complete' : 'You chose to finish' }}</span><h1>That is enough for now.</h1>
        <p>Your session was recorded as <strong>{{ session?.status }}</strong>. Sharing feedback is optional.</p>
        <fieldset class="feedback"><legend>How did that feel?</legend><label><input v-model="feedback" type="radio" value="steadier"> A little steadier</label><label><input v-model="feedback" type="radio" value="same"> About the same</label><label><input v-model="feedback" type="radio" value="less_comfortable"> Less comfortable</label><label><input v-model="feedback" type="radio" :value="null"> Skip</label></fieldset>
        <button v-if="!reflection" class="primary" type="button" :disabled="busy" @click="requestReflection">{{ busy ? 'Preparing…' : 'Get a brief reflection' }}</button>
        <div v-else class="reflection" aria-live="polite"><span>{{ reflection.source }} response</span><p>{{ reflection.reflection }}</p></div>
        <div class="actions center"><button class="quiet" type="button" @click="screen = 'permission'">Do this again</button><button class="quiet" type="button" @click="screen = 'history'">View history</button><button class="quiet" type="button" @click="resetToLanding">Finish</button></div>
      </section>
      <section v-else-if="screen === 'history'" class="history view">
        <div class="history-heading"><div><span class="eyebrow">Saved locally</span><h1>Session history</h1><p>Only exercise facts and optional feedback are shown. Delete any record whenever you choose.</p></div><button class="quiet" type="button" @click="resetToLanding">Back</button></div>
        <div class="history-tools"><section class="calendar-card"><div><h2>{{ calendarLabel }}</h2><span><i class="completed-dot"></i> completed <i class="stopped-dot"></i> stopped</span></div><div class="weekdays"><b v-for="day in ['S','M','T','W','T','F','S']" :key="day">{{ day }}</b></div><div class="calendar-grid"><span v-for="(entry, index) in calendarDays" :key="index" :class="entry?.status || ''">{{ entry?.day || '' }}</span></div></section><aside class="checkin-card"><span class="eyebrow">Check in</span><h2>What fits right now?</h2><button type="button" :class="{ selected: profile?.current_state === 'ready' }" @click="updateProfile({ current_state: 'ready' })">Ready to practice</button><button type="button" :class="{ selected: profile?.current_state === 'low_stimulation' }" @click="updateProfile({ current_state: 'low_stimulation' })">Keep it simple</button><button type="button" :class="{ selected: profile?.current_state === 'review_only' }" @click="updateProfile({ current_state: 'review_only' })">Just reviewing</button><p>{{ recommendation }}</p></aside></div>
        <div v-if="history.length" class="history-grid"><article v-for="item in history" :key="item.id"><div><span class="status" :class="item.status">{{ item.status }}</span><span>{{ formatDate(item.started_at) }}</span></div><h2>Paced breathing</h2><dl><div><dt>Active time</dt><dd>{{ Math.round(item.active_seconds) }} sec</dd></div><div><dt>Cycles</dt><dd>{{ item.completed_cycles }} / 7</dd></div><div><dt>Feedback</dt><dd>{{ item.feedback?.replace('_', ' ') || 'Skipped' }}</dd></div><div><dt>Reflection</dt><dd>{{ item.model_status || 'Not requested' }}</dd></div></dl><button class="delete" type="button" @click="deleteSession(item.id)">Delete record</button></article></div>
        <div v-else class="empty-history"><h2>No saved sessions</h2><p>A completed or stopped exercise will appear here.</p></div>
      </section>
    </main>
    <div v-if="supportOpen" class="modal-backdrop" @click.self="supportOpen = false">
      <section class="support-modal" role="dialog" aria-modal="true" aria-labelledby="support-title">
        <button class="modal-close" type="button" aria-label="Close crisis support" @click="supportOpen = false">×</button>
        <span class="step-label">Available throughout</span><h2 id="support-title">Crisis support</h2><p class="immediate">{{ support.immediate }}</p><p>{{ support.scope }}</p>
        <a class="support-link" href="tel:988"><strong>Call or text 988</strong><span>Connect with the 988 Suicide &amp; Crisis Lifeline in the United States.</span></a>
        <a class="support-link" href="https://988lifeline.org/" target="_blank" rel="noreferrer"><strong>Open 988 Lifeline chat</strong><span>Official website; opens in a new tab.</span></a>
        <button class="quiet full" type="button" @click="supportOpen = false">Return to the prototype</button>
      </section>
    </div>
  </div>
</template>
