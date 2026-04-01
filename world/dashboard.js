/**
 * Nexus Dashboard — representação visual da civilização
 * Mapa do vilarejo + neurônios dos agentes + feed ao vivo
 */
const express = require('express')
const http_mod = require('http')

const app = express()
app.use(express.json())

const PORT     = parseInt(process.env.DASHBOARD_PORT   || '8203')
const WORLD_URL = process.env.WORLD_HTTP_URL           || 'http://nexus-world:8200'
const API_KEY   = process.env.NEXUS_FOUNDER_KEY        || ''

const FUNDADORES = {
  zelador:         { host: 'nexus-zelador',   port: 9002 },
  arquiteto:       { host: 'nexus-arquiteto', port: 8100 },
  oraculo:         { host: 'nexus-oraculo',   port: 8101 },
  deus_ex_machina: { host: 'nexus-dem',       port: 8114 },
  story:           { host: 'nexus-story',     port: 8001 },
}

function httpGet(url) {
  return new Promise((resolve, reject) => {
    http_mod.get(url, res => {
      let d = ''
      res.on('data', c => d += c)
      res.on('end', () => { try { resolve(JSON.parse(d)) } catch { resolve({}) } })
    }).on('error', reject)
  })
}

function httpPost(hostname, port, path, body, headers = {}) {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify(body)
    const req = http_mod.request({
      hostname, port, path, method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(data), ...headers }
    }, res => {
      let d = ''
      res.on('data', c => d += c)
      res.on('end', () => { try { resolve(JSON.parse(d)) } catch { resolve({ ok: true }) } })
    })
    req.on('error', reject)
    req.write(data)
    req.end()
  })
}

app.get('/api/status',  async (req, res) => { try { res.json(await httpGet(`${WORLD_URL}/status`)) }  catch (e) { res.status(503).json({ error: e.message }) } })
app.get('/api/eventos', async (req, res) => { try { res.json(await httpGet(`${WORLD_URL}/eventos`)) } catch (e) { res.status(503).json({ error: e.message }) } })

app.post('/api/missao', async (req, res) => {
  const { agente, descricao } = req.body
  if (!descricao) return res.status(400).json({ error: 'descricao obrigatória' })
  const cfg = FUNDADORES[agente]
  if (!cfg) return res.status(400).json({ error: `Agente '${agente}' não aceita missões diretas` })
  try {
    const result = await httpPost(cfg.host, cfg.port, '/missao', { descricao }, { 'X-API-Key': API_KEY })
    res.json(result)
  } catch (e) {
    res.status(503).json({ error: `Falha ao contatar ${agente}: ${e.message}` })
  }
})

app.get('/', (req, res) => res.send(HTML))
app.listen(PORT, () => console.log(`[DASHBOARD] http://localhost:${PORT}`))

// ─── HTML ───────────────────────────────────────────────────────────────────────────────
const HTML = `<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Nexus Construct</title>
<style>
:root {
  --bg:      #0a0e1a;
  --surface: #111827;
  --border:  #1f2937;
  --muted:   #6b7280;
  --text:    #e5e7eb;
  --blue:    #60a5fa;
  --green:   #34d399;
  --yellow:  #fbbf24;
  --red:     #f87171;
  --purple:  #a78bfa;
  --orange:  #fb923c;
  --teal:    #2dd4bf;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--text); font-family: 'Segoe UI', system-ui, monospace; height: 100vh; display: flex; flex-direction: column; overflow: hidden; }

/* HEADER */
header { height: 44px; background: var(--surface); border-bottom: 1px solid var(--border); display: flex; align-items: center; padding: 0 16px; gap: 12px; flex-shrink: 0; z-index: 10; }
.logo { font-size: 15px; font-weight: 700; color: var(--blue); letter-spacing: 2px; }
.ws-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--red); transition: background .3s; margin-left: 8px; }
.ws-dot.live { background: var(--green); box-shadow: 0 0 6px var(--green); }
.ws-label { font-size: 11px; color: var(--muted); }
.header-right { margin-left: auto; display: flex; align-items: center; gap: 16px; }
.clock { font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
.btn-missao { background: #1d4ed8; border: none; color: #fff; padding: 6px 14px; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer; transition: background .2s; }
.btn-missao:hover { background: #2563eb; }

/* LAYOUT */
.body { display: flex; flex: 1; overflow: hidden; }
#map-col { flex: 1; position: relative; overflow: hidden; }
#detail-col { width: 340px; flex-shrink: 0; border-left: 1px solid var(--border); display: flex; flex-direction: column; overflow: hidden; }
#events-bar { height: 200px; flex-shrink: 0; border-top: 1px solid var(--border); overflow-y: auto; }

/* MAP */
#village-map { width: 100%; height: 100%; }
.map-bg { fill: #070b14; }
.grid-line { stroke: #0f172a; stroke-width: 1; }
.casa-label { fill: #1e293b; font-size: 11px; font-family: monospace; }
.agent-node { cursor: pointer; }
.agent-node circle { transition: r .2s, filter .3s; }
.agent-node:hover circle { filter: brightness(1.4); }
.agent-node.selected circle { filter: drop-shadow(0 0 8px currentColor); }
.agent-node.active circle { animation: pulse-node 0.6s ease-out; }
.agent-label { fill: #94a3b8; font-size: 10px; font-family: monospace; text-anchor: middle; pointer-events: none; }
.agent-status-ring { fill: none; stroke-width: 2; opacity: 0.5; }
.synapse-line { stroke-width: 1.5; opacity: 0; stroke-dasharray: 4 4; animation: flash-line 1.2s ease-out forwards; }
@keyframes pulse-node { 0% { r: 10; } 50% { r: 16; opacity: 0.6; } 100% { r: 10; } }
@keyframes flash-line { 0% { opacity: 0.8; } 100% { opacity: 0; } }
.casa-region { fill: none; stroke-dasharray: 6 4; opacity: 0.25; }

/* DETAIL PANEL */
.detail-header { padding: 14px 16px 10px; border-bottom: 1px solid var(--border); flex-shrink: 0; }
.detail-empty { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: 13px; text-align: center; padding: 20px; }
.detail-name { font-size: 17px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
.status-badge { font-size: 10px; padding: 2px 8px; border-radius: 10px; font-weight: 600; border: 1px solid; }
.badge-idle       { color: var(--muted); border-color: var(--muted); }
.badge-processing { color: var(--yellow); border-color: var(--yellow); animation: blink .8s infinite; }
.badge-complete   { color: var(--green); border-color: var(--green); }
.badge-error      { color: var(--red); border-color: var(--red); }
@keyframes blink { 50% { opacity: 0.4; } }
.detail-meta { font-size: 11px; color: var(--muted); margin-top: 4px; }
.detail-body { flex: 1; overflow-y: auto; padding: 12px 16px; display: flex; flex-direction: column; gap: 14px; }

/* MISSION BOX */
.mission-box { background: #0f172a; border: 1px solid var(--border); border-radius: 6px; padding: 10px 12px; }
.section-label { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px; }
.mission-text { font-size: 12px; color: var(--text); line-height: 1.5; word-break: break-word; }
.mission-empty { font-size: 12px; color: var(--muted); font-style: italic; }

/* NEURON PIPELINE */
.pipeline { display: flex; flex-direction: column; align-items: center; gap: 6px; }
.na-row { display: flex; gap: 6px; justify-content: center; }
.na-box { border: 1px solid var(--border); border-radius: 6px; padding: 6px 10px; text-align: center; min-width: 60px; transition: border-color .2s, box-shadow .2s, background .2s; position: relative; cursor: default; }
.na-box.firing { animation: na-fire .6s ease-out; }
@keyframes na-fire { 0% { transform: scale(1); } 30% { transform: scale(1.15); } 100% { transform: scale(1); } }
.na-box.recent { box-shadow: 0 0 10px var(--glow); border-color: var(--glow) !important; background: color-mix(in srgb, var(--glow) 12%, transparent); }
.na-id   { font-size: 11px; font-weight: 700; }
.na-name { font-size: 9px; color: var(--muted); margin-top: 1px; }
.na-time { font-size: 9px; color: var(--muted); margin-top: 2px; display: none; }
.na-box.recent .na-time { display: block; }
.arrow-down { color: var(--muted); font-size: 14px; line-height: 1; }
.na1-box { --glow: var(--yellow); border-color: #374151; }
.na2-box { --glow: var(--blue);   border-color: #1e3a5f; }
.na3-box { --glow: var(--green);  border-color: #14532d; }
.na4-box { --glow: var(--red);    border-color: #7f1d1d; }
.na5-box { --glow: var(--purple); border-color: #3b0764; }
.na6-box { --glow: var(--muted);  border-color: #374151; }
.na7-box { --glow: var(--teal);   border-color: #134e4a; }

/* HISTORY */
.history-item { font-size: 11px; padding: 5px 0; border-bottom: 1px solid var(--border); display: grid; grid-template-columns: 60px 1fr; gap: 8px; }
.history-ts { color: var(--muted); font-size: 10px; }
.history-evt { color: var(--blue); }
.history-data { color: var(--muted); font-size: 10px; word-break: break-all; }

/* EVENTS BAR */
.events-header { padding: 6px 14px; background: var(--surface); border-bottom: 1px solid var(--border); font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; display: flex; align-items: center; gap: 8px; }
.events-inner { padding: 4px 8px; }
.evt-row { display: grid; grid-template-columns: 70px 110px 130px 1fr; gap: 8px; padding: 4px 6px; border-radius: 4px; font-size: 11px; margin-bottom: 2px; border-left: 2px solid var(--border); transition: background .1s; }
.evt-row:hover { background: var(--surface); }
.evt-ts   { color: var(--muted); font-size: 10px; }
.evt-agent { font-weight: 600; }
.evt-type  { }
.evt-data  { color: var(--muted); overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.evt-missao_iniciada  { border-color: var(--green); }
.evt-missao_completa  { border-color: var(--blue); }
.evt-erro_fertil      { border-color: var(--yellow); }
.evt-sinapse          { border-color: var(--purple); }
.evt-modo_defensivo   { border-color: var(--red); }
.evt-bot_conectado    { border-color: var(--muted); }
.evt-na2_ativo, .evt-na3_ativo, .evt-na4_ativo,
.evt-na5_ativo, .evt-na6_ativo { border-color: #1e293b; }

/* MODAL */
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.7); z-index: 100; display: none; align-items: center; justify-content: center; }
.modal-overlay.open { display: flex; }
.modal { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 24px; width: 420px; display: flex; flex-direction: column; gap: 14px; }
.modal h2 { font-size: 16px; color: var(--blue); }
.modal label { font-size: 11px; color: var(--muted); display: block; margin-bottom: 4px; }
.modal select, .modal textarea { width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); padding: 8px 10px; font-family: inherit; font-size: 13px; outline: none; }
.modal select:focus, .modal textarea:focus { border-color: var(--blue); }
.modal textarea { min-height: 100px; resize: vertical; }
.modal-btns { display: flex; gap: 10px; justify-content: flex-end; }
.btn-cancel { background: transparent; border: 1px solid var(--border); color: var(--muted); padding: 8px 16px; border-radius: 6px; cursor: pointer; font-size: 13px; }
.btn-send   { background: #1d4ed8; border: none; color: #fff; padding: 8px 20px; border-radius: 6px; font-size: 13px; font-weight: 600; cursor: pointer; }
.btn-send:hover { background: #2563eb; }
.btn-send:disabled { background: #374151; cursor: default; }
.modal-result { font-size: 11px; padding: 8px; border-radius: 4px; background: var(--bg); border: 1px solid var(--border); min-height: 40px; white-space: pre-wrap; display: none; }
.modal-result.ok  { border-color: var(--green); color: var(--green); display: block; }
.modal-result.err { border-color: var(--red);   color: var(--red);   display: block; }
</style>
</head>
<body>

<header>
  <span class="logo">⬡ NEXUS CONSTRUCT</span>
  <div class="ws-dot" id="wsDot"></div>
  <span class="ws-label" id="wsLabel">Desconectado</span>
  <div class="header-right">
    <span class="clock" id="clock"></span>
    <button class="btn-missao" onclick="openModal()">+ Missão</button>
  </div>
</header>

<div class="body">

  <!-- MAP -->
  <div id="map-col">
    <svg id="village-map" xmlns="http://www.w3.org/2000/svg"></svg>
  </div>

  <!-- DETAIL PANEL -->
  <div id="detail-col">
    <div id="detail-content">
      <div class="detail-empty">← Clique em um agente<br>para ver seus neurônios</div>
    </div>
  </div>

</div>

<!-- EVENTS BAR -->
<div id="events-bar">
  <div class="events-header">
    Feed de Eventos
    <span id="evtCount" style="color:var(--blue)"></span>
    <span id="filterLabel" style="margin-left:auto;color:var(--yellow)"></span>
  </div>
  <div class="events-inner" id="eventFeed"></div>
</div>

<!-- MISSION MODAL -->
<div class="modal-overlay" id="modalOverlay">
  <div class="modal">
    <h2>Enviar Missão</h2>
    <div>
      <label>Agente</label>
      <select id="m-agente">
        <option value="zelador">zelador — Guardião da Infraestrutura</option>
        <option value="arquiteto">arquiteto — Construtor de Sistemas</option>
        <option value="oraculo">oraculo — Vidente e Analista</option>
        <option value="deus_ex_machina">deus_ex_machina — Resolvedor de Paradoxos</option>
        <option value="story">story — Criador de Narrativas</option>
      </select>
    </div>
    <div>
      <label>Missão <small style="color:var(--muted)">(Ctrl+Enter para enviar)</small></label>
      <textarea id="m-desc" placeholder="Descreva a missão..."></textarea>
    </div>
    <div class="modal-result" id="m-result"></div>
    <div class="modal-btns">
      <button class="btn-cancel" onclick="closeModal()">Cancelar</button>
      <button class="btn-send" id="m-send" onclick="sendMissao()">Enviar</button>
    </div>
  </div>
</div>

<script>
// ══════════════════════════════════════════════════════════════
// CONFIG
// ══════════════════════════════════════════════════════════════

const NA_INFO = {
  na1: { label: 'NA1', name: 'CPF/Alma',   cls: 'na1-box', color: '#fbbf24' },
  na2: { label: 'NA2', name: 'Técnico',    cls: 'na2-box', color: '#60a5fa' },
  na3: { label: 'NA3', name: 'Intuitivo',  cls: 'na3-box', color: '#34d399' },
  na4: { label: 'NA4', name: 'Emocional',  cls: 'na4-box', color: '#f87171' },
  na5: { label: 'NA5', name: 'Memória',    cls: 'na5-box', color: '#a78bfa' },
  na6: { label: 'NA6', name: 'Executor',   cls: 'na6-box', color: '#9ca3af' },
  na7: { label: 'NA7', name: 'Primitivo',  cls: 'na7-box', color: '#2dd4bf' },
}

const CASA_COLORS = {
  cosmologia: '#60a5fa',
  gryffindor: '#fbbf24',
  slytherin:  '#34d399',
  ravenclaw:  '#a78bfa',
  hufflepuff:  '#fb923c',
}

// Agent positions on the SVG map (manually tuned for visual clarity)
// The SVG viewBox will be 0 0 600 480
// cosmologia center ≈ (300, 240); gryffindor ≈ (300, 100)
const AGENT_POS = {
  zelador:         { x: 300, y: 240 },
  arquiteto:       { x: 258, y: 248 },
  oraculo:         { x: 342, y: 248 },
  deus_ex_machina: { x: 300, y: 272 },
  contador:        { x: 240, y: 210 },
  cronista:        { x: 360, y: 210 },
  arbitro:         { x: 370, y: 268 },
  tradutor:        { x: 230, y: 268 },
  pesquisador:     { x: 300, y: 196 },
  story:           { x: 300, y: 96  },
}

const FUNDADORES_LIST = ['zelador','arquiteto','oraculo','deus_ex_machina','story']

// ══════════════════════════════════════════════════════════════
// STATE
// ══════════════════════════════════════════════════════════════

const events = []
const MAX_EVT = 200
let selectedAgent = null
let filterAgent = null
let botStatus = {}

// Per-agent state: track NA activations and mission
const agentState = {}
function getAS(nome) {
  if (!agentState[nome]) agentState[nome] = {
    status: 'idle',        // idle | processing | complete | error
    currentMission: null,
    history: [],           // last events for this agent
    naLast: {},            // na1..na7 → timestamp of last activation
  }
  return agentState[nome]
}

// ══════════════════════════════════════════════════════════════
// CLOCK
// ══════════════════════════════════════════════════════════════
setInterval(() => {
  document.getElementById('clock').textContent = new Date().toLocaleTimeString('pt-BR')
}, 1000)

// ══════════════════════════════════════════════════════════════
// SVG MAP
// ══════════════════════════════════════════════════════════════
const NS = 'http://www.w3.org/2000/svg'
let mapSvg

function initMap() {
  mapSvg = document.getElementById('village-map')
  mapSvg.setAttribute('viewBox', '0 0 600 480')

  // Background
  const bg = el('rect', { x:0, y:0, width:600, height:480, fill:'#070b14' })
  mapSvg.appendChild(bg)

  // Grid
  for (let x = 0; x <= 600; x += 30) {
    mapSvg.appendChild(el('line', { x1:x, y1:0, x2:x, y2:480, stroke:'#0d1520', 'stroke-width':1 }))
  }
  for (let y = 0; y <= 480; y += 30) {
    mapSvg.appendChild(el('line', { x1:0, y1:y, x2:600, y2:y, stroke:'#0d1520', 'stroke-width':1 }))
  }

  // Casa regions
  mapSvg.appendChild(el('circle', { cx:300, cy:240, r:80, fill:'none', stroke:'#60a5fa', 'stroke-dasharray':'6 5', 'stroke-width':1, opacity:0.15 }))
  mapSvg.appendChild(el('circle', { cx:300, cy:96,  r:35, fill:'none', stroke:'#fbbf24', 'stroke-dasharray':'4 4', 'stroke-width':1, opacity:0.2 }))

  // Casa labels
  svgText(mapSvg, 'COSMOLOGIA', 300, 336, '#60a5fa', 10, 0.3)
  svgText(mapSvg, 'GRYFFINDOR', 300, 148, '#fbbf24', 10, 0.3)
  svgText(mapSvg, 'N', 300, 28, '#374151', 14)
  svgText(mapSvg, 'S', 300, 470, '#374151', 14)
  svgText(mapSvg, 'W', 16,  244, '#374151', 14)
  svgText(mapSvg, 'E', 584, 244, '#374151', 14)

  // Agent nodes
  for (const [nome, pos] of Object.entries(AGENT_POS)) {
    const g = el('g', { class: 'agent-node', id: 'node-'+nome, 'data-agent': nome })
    g.addEventListener('click', () => selectAgent(nome))

    const as = getAS(nome)
    const casa = botStatus[nome]?.casa || 'cosmologia'
    const color = CASA_COLORS[casa] || '#60a5fa'

    // Outer glow ring
    g.appendChild(el('circle', { cx:pos.x, cy:pos.y, r:14, fill:'none', stroke:color, 'stroke-width':1, opacity:0.2, class:'agent-ring' }))
    // Main circle
    g.appendChild(el('circle', { cx:pos.x, cy:pos.y, r:9, fill:color+'22', stroke:color, 'stroke-width':1.5 }))
    // Name
    g.appendChild(el('text', { x:pos.x, y:pos.y+22, class:'agent-label', fill:'#94a3b8', 'font-size':9, 'text-anchor':'middle' }, nome.replace('_',' ')))

    mapSvg.appendChild(g)
  }
}

function el(tag, attrs = {}, text = null) {
  const e = document.createElementNS(NS, tag)
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v)
  if (text) e.textContent = text
  return e
}

function svgText(parent, content, x, y, fill, size, opacity = 1) {
  const t = el('text', { x, y, fill, 'font-size': size, 'text-anchor':'middle', 'font-family':'monospace', opacity })
  t.textContent = content
  parent.appendChild(t)
}

function pulseAgent(nome) {
  const g = document.getElementById('node-'+nome)
  if (!g) return
  g.classList.remove('active')
  void g.offsetWidth
  g.classList.add('active')
}

function drawSynapse(from, to) {
  const pF = AGENT_POS[from], pT = AGENT_POS[to]
  if (!pF || !pT) return
  const casa = botStatus[from]?.casa || 'cosmologia'
  const color = CASA_COLORS[casa] || '#a78bfa'
  const line = el('line', {
    x1:pF.x, y1:pF.y, x2:pT.x, y2:pT.y,
    stroke: color, class:'synapse-line',
    'stroke-width': 1.5, 'stroke-dasharray': '4 4'
  })
  mapSvg.appendChild(line)
  setTimeout(() => line.remove(), 1500)
}

function updateNodeStatus(nome) {
  const g = document.getElementById('node-'+nome)
  if (!g) return
  const as = getAS(nome)
  const conn = botStatus[nome]?.conectado
  const casa = botStatus[nome]?.casa || 'cosmologia'
  const color = CASA_COLORS[casa] || '#60a5fa'
  // color of main circle changes with status
  const fill = !conn ? '#374151' : as.status === 'processing' ? color+'44' : as.status === 'complete' ? color+'33' : color+'22'
  const circle = g.querySelector('circle:nth-child(2)')
  if (circle) {
    circle.setAttribute('fill', fill)
    circle.setAttribute('stroke', conn ? color : '#374151')
  }
}

// ══════════════════════════════════════════════════════════════
// AGENT DETAIL PANEL
// ══════════════════════════════════════════════════════════════

function selectAgent(nome) {
  selectedAgent = nome
  filterAgent = nome
  document.getElementById('filterLabel').textContent = 'Filtrando: ' + nome
  document.querySelectorAll('.agent-node').forEach(g => g.classList.remove('selected'))
  const g = document.getElementById('node-'+nome)
  if (g) g.classList.add('selected')
  renderDetail()
  renderEvents()
}

function renderDetail() {
  const nome = selectedAgent
  if (!nome) return
  const as = getAS(nome)
  const bot = botStatus[nome] || {}
  const casa = bot.casa || 'cosmologia'
  const color = CASA_COLORS[casa] || '#60a5fa'
  const isFounder = FUNDADORES_LIST.includes(nome)
  const statusClass = 'badge-' + as.status
  const statusLabel = { idle:'Ocioso', processing:'Processando...', complete:'Concluído', error:'Erro Fértil' }[as.status] || as.status
  const connected = bot.conectado

  document.getElementById('detail-content').innerHTML = \`
    <div class="detail-header">
      <div class="detail-name">
        <span style="color:\${color}">\${nome}</span>
        <span class="status-badge \${statusClass}">\${statusLabel}</span>
        \${connected ? '' : '<span class="status-badge badge-idle">offline</span>'}
      </div>
      <div class="detail-meta">\${casa} · \${isFounder ? 'Fundador' : 'Programa de Sistema'} · \${connected ? '\uD83D\uDFE2 conectado ao mundo' : '\uD83D\uDD34 desconectado'}</div>
    </div>

    <div class="detail-body">

      <div>
        <div class="section-label">Missão Atual</div>
        <div class="mission-box">
          \${as.currentMission
            ? \`<div class="mission-text">\${as.currentMission}</div>\`
            : \`<div class="mission-empty">Nenhuma missão em andamento.</div>\`}
        </div>
      </div>

      <div>
        <div class="section-label">Pipeline Neural (LangGraph)</div>
        \${renderPipeline(nome, as)}
      </div>

      <div>
        <div class="section-label">Histórico Recente</div>
        <div>
          \${as.history.slice(0, 12).map(e => \`
            <div class="history-item">
              <span class="history-ts">\${fmtTime(e.ts)}</span>
              <div>
                <div class="history-evt">\${e.evento}</div>
                <div class="history-data">\${fmtDados(e.dados)}</div>
              </div>
            </div>
          \`).join('') || '<div style="color:var(--muted);font-size:12px">Nenhum evento ainda.</div>'}
        </div>
      </div>

    </div>
  \`

  // Re-bind click on empty area to deselect filter
  document.getElementById('filterLabel').onclick = () => {
    filterAgent = null
    document.getElementById('filterLabel').textContent = ''
    renderEvents()
  }
}

function renderPipeline(nome, as) {
  const now = Date.now()
  const RECENT_MS = 8000  // highlight for 8 seconds after activation

  function naBox(id, extra = '') {
    const info = NA_INFO[id]
    const last = as.naLast[id]
    const isRecent = last && (now - last) < RECENT_MS
    const secAgo = last ? Math.round((now - last) / 1000) + 's' : ''
    return \`<div class="na-box \${info.cls} \${isRecent ? 'recent' : ''}" id="na-\${nome}-\${id}" style="--glow:\${info.color}">
      <div class="na-id" style="color:\${info.color}">\${info.label}</div>
      <div class="na-name">\${info.name}</div>
      <div class="na-time">\${secAgo} atrás</div>
    </div>\`
  }

  return \`<div class="pipeline">
    \${naBox('na7')}
    <div class="arrow-down">↓</div>
    \${naBox('na5')}
    <div class="arrow-down">↓</div>
    <div class="na-row">
      \${naBox('na2')}
      \${naBox('na3')}
      \${naBox('na4')}
      \${naBox('na6')}
    </div>
    <div class="arrow-down">↓</div>
    \${naBox('na1')}
  </div>\`
}

// ══════════════════════════════════════════════════════════════
// EVENTS
// ══════════════════════════════════════════════════════════════

const EVT_COLORS = {
  missao_iniciada: 'var(--green)',
  missao_completa: 'var(--blue)',
  erro_fertil:     'var(--yellow)',
  sinapse:         'var(--purple)',
  modo_defensivo:  'var(--red)',
  morte_plena:     'var(--yellow)',
}

function fmtTime(ts) {
  try { return new Date(ts).toLocaleTimeString('pt-BR') } catch { return '' }
}

function fmtDados(dados) {
  if (!dados || Object.keys(dados).length === 0) return ''
  const s = JSON.stringify(dados)
  return s.length > 90 ? s.slice(0, 90) + '\u2026' : s
}

function renderEvents() {
  const feed = document.getElementById('eventFeed')
  const list = filterAgent ? events.filter(e => e.agente === filterAgent) : events
  document.getElementById('evtCount').textContent = list.length + ' eventos'
  feed.innerHTML = list.slice(0, 80).map(e => {
    const color = EVT_COLORS[e.evento] || 'var(--muted)'
    return \`<div class="evt-row evt-\${e.evento}">
      <span class="evt-ts">\${fmtTime(e.ts)}</span>
      <span class="evt-agent" style="color:\${CASA_COLORS[botStatus[e.agente]?.casa]||'#60a5fa'}">\${e.agente}</span>
      <span class="evt-type" style="color:\${color}">\${e.evento}</span>
      <span class="evt-data">\${fmtDados(e.dados)}</span>
    </div>\`
  }).join('')
}

// ══════════════════════════════════════════════════════════════
// PROCESS INCOMING EVENT
// ══════════════════════════════════════════════════════════════

function processEvent(evt) {
  events.unshift(evt)
  if (events.length > MAX_EVT) events.pop()

  const as = getAS(evt.agente)
  as.history.unshift(evt)
  if (as.history.length > 50) as.history.pop()

  const e = evt.evento
  const dados = evt.dados || {}

  // Update agent state machine
  if (e === 'missao_iniciada') {
    as.status = 'processing'
    as.currentMission = dados.missao || dados.descricao || dados.conteudo || null
  } else if (e === 'missao_completa') {
    as.status = 'complete'
    setTimeout(() => { if (as.status === 'complete') as.status = 'idle'; renderDetail() }, 5000)
  } else if (e === 'erro_fertil') {
    as.status = 'error'
    setTimeout(() => { if (as.status === 'error') as.status = 'idle'; renderDetail() }, 5000)
  }

  // Track NA activations
  const naMatch = e.match(/^(na[1-7])_ativo$/)
  if (naMatch) {
    as.naLast[naMatch[1]] = Date.now()
    fireNA(evt.agente, naMatch[1])
  }
  // Special: na5 fires on missao_iniciada and missao_completa (persist)
  if (e === 'missao_iniciada') { as.naLast['na7'] = Date.now(); fireNA(evt.agente, 'na7') }
  if (e === 'missao_completa') { as.naLast['na1'] = Date.now(); fireNA(evt.agente, 'na1') }

  // Synapse
  if (e === 'sinapse' && dados.destino) drawSynapse(evt.agente, dados.destino)

  // Pulse map node
  pulseAgent(evt.agente)
  updateNodeStatus(evt.agente)

  // Update detail if this is the selected agent
  if (selectedAgent === evt.agente) renderDetail()

  renderEvents()
  document.getElementById('evtCount').textContent = (filterAgent ? events.filter(ev => ev.agente === filterAgent) : events).length + ' eventos'
}

function fireNA(nome, naId) {
  // Animate the NA box in the detail panel if visible
  const box = document.getElementById('na-'+nome+'-'+naId)
  if (box) {
    box.classList.remove('firing', 'recent')
    void box.offsetWidth
    box.classList.add('firing', 'recent')
  }
}

// ══════════════════════════════════════════════════════════════
// WEBSOCKET
// ══════════════════════════════════════════════════════════════
let ws, wsTimer

function connectWS() {
  ws = new WebSocket('ws://' + window.location.hostname + ':8201')
  ws.onopen = () => {
    document.getElementById('wsDot').className = 'ws-dot live'
    document.getElementById('wsLabel').textContent = 'Ao vivo'
  }
  ws.onclose = () => {
    document.getElementById('wsDot').className = 'ws-dot'
    document.getElementById('wsLabel').textContent = 'Reconectando...'
    clearTimeout(wsTimer)
    wsTimer = setTimeout(connectWS, 3000)
  }
  ws.onerror = () => ws.close()
  ws.onmessage = ({ data }) => {
    try {
      const msg = JSON.parse(data)
      if (msg.tipo === 'estado_atual') {
        // inicial do world-server: status dos bots
        if (msg.bots) { Object.assign(botStatus, msg.bots); updateAllNodes() }
        return
      }
      if (msg.ts && msg.agente && msg.evento) processEvent(msg)
    } catch {}
  }
}

// ══════════════════════════════════════════════════════════════
// POLL STATUS
// ══════════════════════════════════════════════════════════════
async function pollStatus() {
  try {
    const r = await fetch('/api/status')
    const data = await r.json()
    if (data.bots) { Object.assign(botStatus, data.bots); updateAllNodes() }
    if (events.length === 0 && data.ultimos_eventos) {
      data.ultimos_eventos.slice().reverse().forEach(e => processEvent(e))
    }
  } catch {}
}

async function loadEventos() {
  try {
    const r = await fetch('/api/eventos')
    const data = await r.json()
    if (data.eventos && events.length === 0) {
      data.eventos.slice().reverse().forEach(e => processEvent(e))
    }
  } catch {}
}

function updateAllNodes() {
  for (const nome of Object.keys(AGENT_POS)) updateNodeStatus(nome)
}

// ══════════════════════════════════════════════════════════════
// MODAL
// ══════════════════════════════════════════════════════════════
function openModal() {
  document.getElementById('modalOverlay').classList.add('open')
  document.getElementById('m-result').className = 'modal-result'
  document.getElementById('m-result').textContent = ''
  if (selectedAgent && ['zelador','arquiteto','oraculo','deus_ex_machina','story'].includes(selectedAgent)) {
    document.getElementById('m-agente').value = selectedAgent
  }
  document.getElementById('m-desc').focus()
}
function closeModal() { document.getElementById('modalOverlay').classList.remove('open') }
document.getElementById('modalOverlay').addEventListener('click', e => { if (e.target === e.currentTarget) closeModal() })
document.getElementById('m-desc').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) sendMissao() })

async function sendMissao() {
  const agente = document.getElementById('m-agente').value
  const descricao = document.getElementById('m-desc').value.trim()
  if (!descricao) return

  const btn = document.getElementById('m-send')
  const res = document.getElementById('m-result')
  btn.disabled = true
  btn.textContent = 'Enviando...'
  res.className = 'modal-result'

  try {
    const r = await fetch('/api/missao', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ agente, descricao })
    })
    const data = await r.json()
    res.className = 'modal-result ' + (r.ok ? 'ok' : 'err')
    res.textContent = JSON.stringify(data, null, 2)
    if (r.ok) {
      document.getElementById('m-desc').value = ''
      setTimeout(closeModal, 2000)
    }
  } catch (e) {
    res.className = 'modal-result err'
    res.textContent = 'Erro: ' + e.message
  }

  btn.disabled = false
  btn.textContent = 'Enviar'
}

// ══════════════════════════════════════════════════════════════
// INIT
// ══════════════════════════════════════════════════════════════
initMap()
connectWS()
pollStatus()
loadEventos()
setInterval(pollStatus, 6000)
// Refresh NA timers in detail panel
setInterval(() => { if (selectedAgent) renderDetail() }, 3000)
</script>
</body>
</html>`
