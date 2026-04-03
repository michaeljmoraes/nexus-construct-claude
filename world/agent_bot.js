/**
 * AgentBot — representa um agente da civilização no mundo Minecraft.
 * Cada agente Python tem um bot correspondente aqui.
 */
const mineflayer = require('mineflayer')
const { pathfinder, Movements, goals } = require('mineflayer-pathfinder')
const { GoalNear, GoalBlock } = goals

// Mapa de casas → posições base no vilarejo
// y=-59 = 1 acima da superfície do mundo flat 1.18+ (grass em y=-60)
const CASAS = {
  gryffindor:  { x: 0,   y: -59, z: -40 },  // Norte: Torre da Grifinória
  slytherin:   { x: 0,   y: -59, z:  40 },  // Sul: Salão da Sonserina
  ravenclaw:   { x: 40,  y: -59, z:   0 },  // Leste: Torre da Corvinal
  hufflepuff:  { x: -40, y: -59, z:   0 },  // Oeste: Vila da Lufa-Lufa
  cosmologia:  { x: 0,   y: -59, z:   0 },  // Centro: Praça dos Fundadores
}

// Mapa de NAs → cor de partícula (nome Minecraft)
const PARTICULAS_NA = {
  na1: 'flame',           // CPF: laranja/dourado
  na2: 'dripping_water',  // Técnico: azul
  na3: 'witch',           // Intuitivo: verde
  na4: 'heart',           // Emocional: dourado/coração
  na5: 'enchanted_hit',   // Memória: roxo
  na6: 'crit',            // Executor: cinza
  na7: 'smoke',           // Primitivo: smoke
}

class AgentBot {
  constructor(nome, casa, hostMC, portaMC) {
    this.nome = nome
    this.casa = casa
    this.hostMC = hostMC
    this.portaMC = portaMC
    this.bot = null
    this.conectado = false
    this.posBase = CASAS[casa] || CASAS['cosmologia']
  }

  async conectar() {
    return new Promise((resolve, reject) => {
      this.bot = mineflayer.createBot({
        host: this.hostMC,
        port: this.portaMC,
        username: this.nome,
        version: '1.20.1',
        auth: 'offline',
      })

      this.bot.loadPlugin(pathfinder)

      this.bot.once('spawn', () => {
        this.conectado = true
        console.log(`[${this.nome}] conectado ao mundo`)
        // Vai para a posição base da sua casa
        setTimeout(() => this._irParaCasa(), 2000)
        resolve()
      })

      this.bot.on('error', (err) => {
        console.error(`[${this.nome}] erro: ${err.message}`)
        this.conectado = false
      })

      this.bot.on('end', () => {
        this.conectado = false
        console.log(`[${this.nome}] desconectado — reconectando em 10s`)
        setTimeout(() => this.conectar().catch(e =>
          console.error(`[${this.nome}] reconexão falhou: ${e.message}`)
        ), 10000)
      })

      setTimeout(() => reject(new Error(`Timeout conectando ${this.nome}`)), 120000)
    })
  }

  async executarAcao(evento, dados) {
    if (!this.bot || !this.conectado) return

    switch (evento) {
      case 'missao_iniciada':
        await this._irParaAreaTrabalho()
        this.bot.chat(`*${this.nome} inicia missão: ${(dados.missao || '').slice(0, 40)}*`)
        break

      case 'na2_ativo':
        this._partículas('dripping_water', 10)
        break
      case 'na3_ativo':
        this._partículas('witch', 10)
        break
      case 'na4_ativo':
        this._partículas('heart', 8)
        break
      case 'na5_ativo':
        this._partículas('enchanted_hit', 10)
        break
      case 'na6_ativo':
        this._partículas('crit', 8)
        break

      case 'missao_completa':
        await this._celebrar()
        break

      case 'erro_fertil':
        await this._plantarArvoreFloresta()
        this.bot.chat(`*${this.nome} documenta erro fértil*`)
        break

      case 'modo_defensivo':
        this.bot.chat(`*${this.nome} entra em modo defensivo*`)
        this._partículas('smoke', 15)
        break

      case 'sinapse':
        const destino = dados.destino || ''
        this.bot.chat(`*${this.nome} ↔ ${destino}: sinapse formada*`)
        break

      case 'morte_vazia':
        this._partículas('smoke', 30)
        setTimeout(() => {
          if (this.bot) this.bot.chat(`*${this.nome} se foi silenciosamente*`)
        }, 1000)
        break

      case 'morte_plena':
        this._partículas('flame', 40)
        this._partículas('firework', 20)
        this.bot.chat(`*${this.nome} transcende com Legado Score ${dados.legado_score || 0}*`)
        break

      case 'reencarnacao':
        this._partículas('portal', 25)
        this.bot.chat(`*${this.nome} renasce — encarnação ${dados.encarnacao || '?'}*`)
        break

      default:
        // evento desconhecido: apenas loga
        break
    }
  }

  async _irParaCasa() {
    if (!this.bot || !this.conectado) return
    try {
      const mcData = require('minecraft-data')(this.bot.version)
      const movements = new Movements(this.bot, mcData)
      this.bot.pathfinder.setMovements(movements)
      const goal = new GoalNear(this.posBase.x, this.posBase.y, this.posBase.z, 3)
      await this.bot.pathfinder.goto(goal)
    } catch (e) {
      // Pathfinding pode falhar se o bloco não existe ainda — ignorar
    }
  }

  async _irParaAreaTrabalho() {
    // Área de trabalho = 5 blocos à frente da posição base
    const trabalho = {
      x: this.posBase.x + 5,
      y: this.posBase.y,
      z: this.posBase.z,
    }
    try {
      const mcData = require('minecraft-data')(this.bot.version)
      const movements = new Movements(this.bot, mcData)
      this.bot.pathfinder.setMovements(movements)
      const goal = new GoalNear(trabalho.x, trabalho.y, trabalho.z, 2)
      await this.bot.pathfinder.goto(goal)
    } catch (e) {}
  }

  async _celebrar() {
    if (!this.bot) return
    // Pula 3 vezes como celebração
    for (let i = 0; i < 3; i++) {
      this.bot.setControlState('jump', true)
      await new Promise(r => setTimeout(r, 300))
      this.bot.setControlState('jump', false)
      await new Promise(r => setTimeout(r, 300))
    }
    this._partículas('firework', 15)
    this.bot.chat(`*missão concluída!*`)
  }

  async _plantarArvoreFloresta() {
    // Vai à Floresta Proibida (norte extremo) simbolicamente
    this.bot.chat(`*plantando árvore memorial na Floresta Proibida*`)
    this._partículas('happy_villager', 10)
  }

  _partículas(tipo, quantidade) {
    // Mineflayer não emite partículas diretamente; usamos chat visual como fallback
    // Em servidores com plugins (Paper), seria via /particle command
    if (this.bot && this.bot.entity) {
      const pos = this.bot.entity.position
      // Tenta comando de partícula (funciona em Paper/Spigot com op)
      this.bot.chat(`/particle ${tipo} ${~~pos.x} ${~~pos.y + 1} ${~~pos.z} 0.5 0.5 0.5 0 ${quantidade} force @a`)
    }
  }

  get status() {
    return {
      nome: this.nome,
      casa: this.casa,
      conectado: this.conectado,
      posBase: this.posBase,
    }
  }
}

module.exports = AgentBot
