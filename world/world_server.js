/**
 * World Server — Nexus Construct
 * Recebe eventos dos agentes Python via WebSocket e anima bots mineflayer.
 *
 * Porta HTTP: 8200 (status/API)
 * Porta WS:   8201 (eventos dos agentes)
 * Porta VIEW: 8202 (Prismarine-Viewer — browser 3D)
 */

const express = require('express')
const { WebSocketServer } = require('ws')
const AgentBot = require('./agent_bot')
const { mineflayer: mineflayerViewer } = require('prismarine-viewer')

// ─── CONFIG ───────────────────────────────────────────────────────────
const MC_HOST   = process.env.MC_HOST  || 'minecraft-server'
const MC_PORT   = parseInt(process.env.MC_PORT  || '25565')
const HTTP_PORT = parseInt(process.env.WORLD_HTTP_PORT || '8200')
const WS_PORT   = parseInt(process.env.WORLD_WS_PORT   || '8201')
const VIEW_PORT = parseInt(process.env.WORLD_VIEW_PORT || '8202')

let viewerIniciado = false

// ─── REGISTRO DE AGENTES ──────────────────────────────────────────────────────
// Todos os agentes ativos da civilização (nome → {casa})
const AGENTES = {
  // Fundadores
  zelador:        { casa: 'cosmologia' },
  arquiteto:      { casa: 'cosmologia' },
  oraculo:        { casa: 'cosmologia' },
  deus_ex_machina:{ casa: 'cosmologia' },
  // Programas de Sistema (mesma casa cosmologia, posições diferentes)
  contador:       { casa: 'cosmologia' },
  cronista:       { casa: 'cosmologia' },
  arbitro:        { casa: 'cosmologia' },
  tradutor:       { casa: 'cosmologia' },
  pesquisador:    { casa: 'cosmologia' },
  // Pessoas Agentes (casas de Hogwarts)
  story:          { casa: 'gryffindor' },
}

// ─── ESTADO ───────────────────────────────────────────────────────────────────
const bots = {}           // nome → AgentBot
const eventos = []        // histórico dos últimos 200 eventos
const clientes_ws = new Set()

// ─── EXPRESS (HTTP status) ───────────────────────────────────────────────────
const app = express()
app.use(express.json())

app.get('/health', (req, res) => {
  res.json({
    status: 'vivo',
    mc_host: MC_HOST,
    mc_port: MC_PORT,
    bots_conectados: Object.values(bots).filter(b => b.conectado).length,
    bots_total: Object.keys(bots).length,
    eventos_registrados: eventos.length,
  })
})

app.get('/status', (req, res) => {
  res.json({
    bots: Object.fromEntries(
      Object.entries(bots).map(([nome, bot]) => [nome, bot.status])
    ),
    ultimos_eventos: eventos.slice(-20),
  })
})

app.post('/evento', (req, res) => {
  // Aceita eventos via HTTP também (não só WebSocket)
  const { agente, evento, dados } = req.body
  processar_evento(agente, evento, dados || {})
  res.json({ recebido: true })
})

app.get('/eventos', (req, res) => {
  res.json({ eventos: eventos.slice(-100) })
})

// ─── WEBSOCKET SERVER ─────────────────────────────────────────────────────
const wss = new WebSocketServer({ port: WS_PORT })

wss.on('connection', (ws) => {
  clientes_ws.add(ws)
  console.log(`[WS] cliente conectado — total: ${clientes_ws.size}`)

  ws.on('message', (data) => {
    try {
      const msg = JSON.parse(data.toString())
      const { agente, evento, dados } = msg
      processar_evento(agente, evento, dados || {})
      ws.send(JSON.stringify({ recebido: true, evento }))
    } catch (e) {
      ws.send(JSON.stringify({ erro: 'JSON inválido' }))
    }
  })

  ws.on('close', () => {
    clientes_ws.delete(ws)
  })

  // Envia estado atual ao conectar
  ws.send(JSON.stringify({ tipo: 'estado_atual', bots: Object.fromEntries(
    Object.entries(bots).map(([nome, bot]) => [nome, bot.status])
  )}))
})

function processar_evento(agente, evento, dados) {
  const ts = new Date().toISOString()
  const registro = { ts, agente, evento, dados }
  eventos.push(registro)
  if (eventos.length > 200) eventos.shift()

  console.log(`[EVENTO] ${agente} → ${evento}`, dados)

  // Executa ação no bot correspondente
  const bot = bots[agente]
  if (bot) {
    bot.executarAcao(evento, dados).catch(e =>
      console.error(`[${agente}] erro ao executar ${evento}: ${e.message}`)
    )
  }

  // Broadcast para todos os clientes WS (para monitoramento externo)
  const payload = JSON.stringify(registro)
  for (const cliente of clientes_ws) {
    if (cliente.readyState === 1) cliente.send(payload)
  }
}

// ─── BOOTSTRAP DOS BOTS ─────────────────────────────────────────────────────
function iniciar_viewer(bot) {
  if (viewerIniciado) return
  viewerIniciado = true
  try {
    mineflayerViewer(bot, {
      port: VIEW_PORT,
      firstPerson: false,  // visão aérea — melhor para ver o vilarejo
    })
    console.log(`[VIEWER] Prismarine-Viewer em http://localhost:${VIEW_PORT}`)
  } catch (e) {
    console.error('[VIEWER] Erro ao iniciar viewer:', e.message)
  }
}

async function iniciar_bots() {
  console.log(`[WORLD] Conectando ${Object.keys(AGENTES).length} bots ao Minecraft ${MC_HOST}:${MC_PORT}...`)

  // Conecta bots com delay entre eles (evita flood no servidor)
  const nomes = Object.keys(AGENTES)
  for (let i = 0; i < nomes.length; i++) {
    const nome = nomes[i]
    const { casa } = AGENTES[nome]
    const bot = new AgentBot(nome, casa, MC_HOST, MC_PORT)
    bots[nome] = bot

    setTimeout(async () => {
      try {
        await bot.conectar()
        processar_evento(nome, 'bot_conectado', { casa })
        // Ativa o viewer no primeiro bot que conectar
        iniciar_viewer(bot.bot)
      } catch (e) {
        console.error(`[${nome}] falhou ao conectar: ${e.message}`)
      }
    }, i * 8000) // 8s entre cada bot (evita rate-limit do Paper)
  }
}

// ─── START ────────────────────────────────────────────────────────────────────
app.listen(HTTP_PORT, () => {
  console.log(`[WORLD] HTTP status em :${HTTP_PORT}`)
  console.log(`[WORLD] WebSocket em :${WS_PORT}`)
})

// Aguarda o servidor Minecraft ficar pronto antes de conectar bots
const DELAY_BOOT = parseInt(process.env.MC_BOOT_DELAY || '30000') // 30s padrão
console.log(`[WORLD] Aguardando ${DELAY_BOOT/1000}s para o servidor Minecraft inicializar...`)
setTimeout(iniciar_bots, DELAY_BOOT)

process.on('SIGINT', () => {
  console.log('[WORLD] Encerrando...')
  process.exit(0)
})
