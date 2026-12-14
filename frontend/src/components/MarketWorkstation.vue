<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { CandlestickSeries, ColorType, HistogramSeries, LineSeries, createChart } from 'lightweight-charts'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const chartHost = ref(null)
const snapshot = ref(null)
const indicators = ref([])
const trading = ref(null)
const backtest = ref(null)
const decision = ref(null)
const chatDraft = ref('What does the latest crossover mean?')
const chat = ref(null)
const vision = ref(null)
const audioStatus = ref('idle')
const error = ref('')
const busy = ref(false)
let chart, candleSeries, volumeSeries, fastSeries, slowSeries, socket, peer

const feedAge = computed(() => snapshot.value ? `${Math.round(snapshot.value.age_seconds)} sec` : '—')
const latestIndicator = computed(() => indicators.value.at(-1) || { signal: 'hold' })

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, { headers: { 'Content-Type': 'application/json' }, ...options })
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || 'Request failed') }
  return response.json()
}

function renderChart() {
  if (!chart || !snapshot.value) return
  const candles = snapshot.value.candles.map(c => ({ time: c.timestamp, open: c.open, high: c.high, low: c.low, close: c.close }))
  candleSeries.setData(candles)
  volumeSeries.setData(snapshot.value.candles.map(c => ({ time: c.timestamp, value: c.volume, color: c.close >= c.open ? '#2d7a68aa' : '#a7504daa' })))
  fastSeries.setData(indicators.value.filter(p => p.sma_fast != null).map(p => ({ time: p.timestamp, value: p.sma_fast })))
  slowSeries.setData(indicators.value.filter(p => p.sma_slow != null).map(p => ({ time: p.timestamp, value: p.sma_slow })))
  chart.timeScale().fitContent()
}

async function refresh() {
  try {
    ;[snapshot.value, indicators.value, trading.value] = await Promise.all([
      request('/api/market/snapshot'), request('/api/market/indicators'), request('/api/market/account'),
    ])
    await nextTick(); renderChart()
  } catch (reason) { error.value = reason.message }
}

function connectStream() {
  const url = new URL(API_URL)
  socket = new WebSocket(`${url.protocol === 'https:' ? 'wss:' : 'ws:'}//${url.host}/ws/market`)
  socket.onmessage = async event => { snapshot.value = JSON.parse(event.data); indicators.value = await request('/api/market/indicators'); renderChart() }
  socket.onerror = () => { error.value = 'WebSocket unavailable; REST replay remains available.' }
}

async function runBacktest() { backtest.value = await request('/api/market/backtest', { method: 'POST' }) }
async function askDecision(execute = false) {
  busy.value = true
  try { decision.value = await request('/api/market/decision', { method: 'POST', body: JSON.stringify({ execute }) }); trading.value = await request('/api/market/account') }
  catch (reason) { error.value = reason.message } finally { busy.value = false }
}
async function askChat() {
  try { chat.value = await request('/api/market/chat', { method: 'POST', body: JSON.stringify({ message: chatDraft.value }) }) }
  catch (reason) { error.value = reason.message }
}
async function inspectChart() {
  if (!chart) return
  try { vision.value = await request('/api/market/vision', { method: 'POST', body: JSON.stringify({ image_data_url: chart.takeScreenshot().toDataURL('image/png') }) }) }
  catch (reason) { error.value = reason.message }
}
async function toggleAudio() {
  if (peer) { peer.close(); peer = null; audioStatus.value = 'stopped'; return }
  audioStatus.value = 'connecting'
  try {
    const token = await request('/api/market/audio/session', { method: 'POST' })
    const secret = token.value || token.client_secret?.value
    if (!secret) throw new Error('Audio session did not provide a client secret')
    peer = new RTCPeerConnection()
    const audio = new Audio(); audio.autoplay = true; peer.ontrack = event => { audio.srcObject = event.streams[0] }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    stream.getTracks().forEach(track => peer.addTrack(track, stream))
    const channel = peer.createDataChannel('oai-events')
    channel.onopen = () => channel.send(JSON.stringify({ type: 'response.create', response: { instructions: 'Briefly introduce the simulated AAPL workstation.' } }))
    const offer = await peer.createOffer(); await peer.setLocalDescription(offer)
    const response = await fetch('https://api.openai.com/v1/realtime/calls', { method: 'POST', body: offer.sdp,
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/sdp' } })
    if (!response.ok) throw new Error('Realtime SDP exchange failed')
    await peer.setRemoteDescription({ type: 'answer', sdp: await response.text() }); audioStatus.value = 'live'
  } catch (reason) { peer?.close(); peer = null; audioStatus.value = `unavailable: ${reason.message}` }
}

onMounted(async () => {
  chart = createChart(chartHost.value, { height: 420, layout: { background: { type: ColorType.Solid, color: '#101922' }, textColor: '#dbe7ec' }, grid: { vertLines: { color: '#243542' }, horzLines: { color: '#243542' } } })
  candleSeries = chart.addSeries(CandlestickSeries, { upColor: '#45b69c', downColor: '#e06b65', borderVisible: false, wickUpColor: '#45b69c', wickDownColor: '#e06b65' })
  volumeSeries = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: 'volume' }); volumeSeries.priceScale().applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } })
  fastSeries = chart.addSeries(LineSeries, { color: '#f4c95d', lineWidth: 2, title: 'SMA 5' }); slowSeries = chart.addSeries(LineSeries, { color: '#72a7ff', lineWidth: 2, title: 'SMA 12' })
  await refresh(); connectStream()
})
onBeforeUnmount(() => { socket?.close(); peer?.close(); chart?.remove() })
</script>

<template>
  <section class="market-workstation">
    <header class="market-title"><div><span>Assignment 4 · simulated only</span><h1>Live Market Workstation</h1><p>AAPL one-minute observations, checked decisions, and simulated accounting.</p></div><div class="feed-chip" :class="snapshot?.feed_status"><b>{{ snapshot?.feed_status || 'loading' }}</b><span>{{ snapshot?.source || 'Waiting' }} · age {{ feedAge }}</span></div></header>
    <p v-if="error" class="market-error" role="alert">{{ error }}</p>
    <div class="market-grid">
      <section class="chart-card"><div class="chart-toolbar"><div><b>AAPL / 1m</b><span>SMA 5 / SMA 12 · {{ latestIndicator.signal }}</span></div><button type="button" @click="inspectChart">Ask vision model</button></div><div ref="chartHost" aria-label="AAPL candlestick and volume chart"></div><p v-if="vision" class="ai-result"><b>{{ vision.source }} vision:</b> {{ vision.interpretation }}</p></section>
      <aside class="account-card"><span>Simulated account</span><template v-if="trading"><strong>${{ trading.account.equity.toFixed(2) }}</strong><dl><div><dt>Cash</dt><dd>${{ trading.account.cash.toFixed(2) }}</dd></div><div><dt>Shares</dt><dd>{{ trading.account.shares }}</dd></div><div><dt>Unrealized P/L</dt><dd>${{ trading.account.unrealized_pnl.toFixed(2) }}</dd></div><div><dt>Realized P/L</dt><dd>${{ trading.account.realized_pnl.toFixed(2) }}</dd></div></dl></template><p>Orders fill at the observed simulated price. No broker connection exists.</p></aside>
    </div>
    <div class="market-panels">
      <section><span>Strategy + AI</span><h2>Checked decision</h2><p>The application acts only when a valid AI buy/sell agrees with the completed-candle SMA crossover and account constraints.</p><div class="button-row"><button type="button" :disabled="busy" @click="askDecision(false)">Preview decision</button><button type="button" :disabled="busy" @click="askDecision(true)">Run simulated bot</button></div><div v-if="decision" class="decision"><b>{{ decision.action }} · {{ decision.source }}</b><p>{{ decision.explanation }}</p><small>{{ decision.application_action }} · confidence {{ Math.round(decision.confidence * 100) }}%</small></div></section>
      <section><span>Historical replay</span><h2>Backtest</h2><p>Signals use completed candles; fills use the next candle open to avoid look-ahead.</p><button type="button" @click="runBacktest">Run backtest</button><dl v-if="backtest"><div><dt>Final equity</dt><dd>${{ backtest.final_equity.toFixed(2) }}</dd></div><div><dt>Return</dt><dd>{{ backtest.return_percent }}%</dd></div><div><dt>Trades</dt><dd>{{ backtest.trade_count }}</dd></div><div><dt>Max drawdown</dt><dd>{{ backtest.max_drawdown_percent }}%</dd></div></dl></section>
      <section><span>Grounded interaction</span><h2>Ask the workstation</h2><textarea v-model="chatDraft" rows="3" maxlength="500"></textarea><div class="button-row"><button type="button" @click="askChat">Ask chat</button><button type="button" @click="toggleAudio">{{ audioStatus === 'live' ? 'Stop audio' : 'Start live audio' }}</button></div><p v-if="chat" class="ai-result"><b>{{ chat.source }} chat:</b> {{ chat.reply }}</p><small>Audio: {{ audioStatus }}</small></section>
    </div>
    <section class="trade-history"><h2>Simulated fills</h2><table><thead><tr><th>Side</th><th>Quantity</th><th>Price</th><th>Source</th></tr></thead><tbody><tr v-for="trade in trading?.trades || []" :key="trade.id"><td>{{ trade.side }}</td><td>{{ trade.quantity }}</td><td>${{ trade.price.toFixed(2) }}</td><td>{{ trade.source }}</td></tr><tr v-if="!trading?.trades.length"><td colspan="4">No simulated fills yet.</td></tr></tbody></table></section>
  </section>
</template>

<style scoped>
.market-workstation{max-width:1440px;margin:auto;padding:3rem 2rem 5rem;color:#dbe7ec;background:#0b131b;min-height:100vh}.market-title,.market-grid,.market-panels,.chart-toolbar,.button-row{display:flex;gap:1rem}.market-title{justify-content:space-between;align-items:end;margin-bottom:2rem}.market-title span,.market-panels>section>span{color:#79d2bd;text-transform:uppercase;letter-spacing:.12em;font-size:.75rem}.market-title h1{font:600 clamp(2rem,5vw,4.5rem)/1 system-ui;margin:.4rem 0}.market-title p{color:#9db0ba}.feed-chip{padding:1rem 1.3rem;border:1px solid #365062;display:grid;text-align:right}.feed-chip.live{border-color:#45b69c}.feed-chip.replay{border-color:#f4c95d}.feed-chip span{color:#9db0ba}.market-grid{align-items:stretch}.chart-card{background:#101922;border:1px solid #243542;flex:1;padding:1rem}.chart-toolbar{justify-content:space-between}.chart-toolbar div{display:grid}.account-card,.market-panels>section,.trade-history{background:#14212c;border:1px solid #2a3d4b;padding:1.4rem}.account-card{width:280px}.account-card>strong{display:block;font-size:2rem;margin:1rem 0}.account-card dl div,.market-panels dl div{display:flex;justify-content:space-between;border-top:1px solid #2a3d4b;padding:.6rem 0}.market-panels{margin-top:1rem}.market-panels>section{flex:1}.market-panels h2{margin:.4rem 0}.market-panels p,.account-card p{color:#a9bac3;line-height:1.5}button{background:#245c50;color:white;border:1px solid #4a8c7d;padding:.7rem 1rem;font-weight:700;cursor:pointer}button:disabled{opacity:.5}textarea{width:100%;box-sizing:border-box;background:#0b131b;color:#dbe7ec;border:1px solid #365062;padding:.8rem}.ai-result,.decision{border-left:3px solid #79d2bd;padding:.7rem 1rem;background:#0d1821}.trade-history{margin-top:1rem}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:.7rem;border-bottom:1px solid #2a3d4b}.market-error{background:#522f35;padding:1rem}@media(max-width:900px){.market-grid,.market-panels,.market-title{display:grid}.account-card{width:auto}}
</style>
