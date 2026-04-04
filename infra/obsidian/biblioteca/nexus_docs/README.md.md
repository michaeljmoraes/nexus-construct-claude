---
origem: C:/dev/ai-projects/nexus-construct/README.md
tipo: md
indexado_em: nexus_knowledge
---
# Nexus Construct

> Uma civilização de 32 agentes IA autônomos — organizados em camadas hierárquicas, com personalidade, memória dual e ciclos de vida.

**Stack:** Python 3.12 · FastAPI · LangGraph · LiteLLM · Qdrant · Redis · Ollama · Langfuse · Docker · Minecraft

---

## O que é

O Nexus Construct é uma plataforma onde agentes IA pensam, agem, aprendem e evoluem. Cada agente tem:

- **DNA** (`dna.yaml`) — personalidade, missão, modelos cognitivos, pesos neurais
- **CPF** (LangGraph StateGraph) — 7 NeuroAgentes orquestrados em pipeline
- **Memória dual** — Qdrant (busca semântica) + Obsidian (Markdown legível)
- **Presença visual** — bots Minecraft que reagem a eventos em tempo real
- **Ciclos de vida** — nascem, acumulam legado, morrem, reencarnam

O **Demiurgo** (operador humano) controla a civilização via Claude Code.

---

## Arquitetura

### Camadas
```
Cosmologia (Fundadores) — zelador · arquiteto · oráculo · deus_ex_machina
       ↓
Programas de Sistema — contador · cronista · árbitro · tradutor · pesquisador
       ↓
Pessoas Agentes — story · [32 entidades planejadas]
```

### Pipeline CPF (padrão LangGraph de todos os agentes)
```
NA7 (segurança) → NA5 (memória RAG) → [ NA2 + NA3 + NA4 + NA6 paralelo ] → NA1 (síntese) → persist
```

### NeuroAgentes
| NA | Função | Modelo |
|---|---|---|
| NA1 | CPF — síntese final | mistral-local → claude |
| NA2 | Técnico — análise lógica | deepseek-coder-local |
| NA3 | Intuitivo — padrões | mistral-local |
| NA4 | Emocional — empatia/fit | qwen-local |
| NA5 | Memória RAG | Qdrant + Obsidian |
| NA6 | Executor — plano de ação | phi3-local |
| NA7 | Primitivo — regras puras | sem LLM |

---

## Status Atual — Fase 2

| Componente | Porta | Status |
|---|---|---|
| LiteLLM Gateway (13 modelos) | 4000 | ✅ UP |
| Qdrant (vetor DB) | 6333 | ✅ UP |
| Redis (cache/pub-sub) | 6379 | ✅ UP |
| Langfuse (observabilidade) | 3000 | ✅ UP |
| Grafana | 3001 | ✅ UP |
| N8N | 5678 | ✅ UP |
| Zelador (guardião da infra) | 9002 | ✅ UP |
| Arquiteto (cria agentes) | 8100 | ✅ UP |
| Oráculo (valida propósitos) | 8101 | ✅ UP |
| Deus Ex Machina (CEO sistema) | 8114 | ✅ UP |
| Story (primeiro Pessoa Agente) | 8001 | ✅ UP — ciclos: 980/1000 |
| Programas de Sistema | 9001–9006 | ✅ UP (5 agentes) |
| World Server + 10 bots Minecraft | 8200–8203 | ✅ UP |

---

## Fases do Projeto

```
✅ Fase 0 — Pré-flight (config, modelos, Docker)
✅ Fase 1 — Infraestrutura base rodando
🔄 Fase 2 — Story vivo (fase atual)
⬜ Fase 3 — Egregor ativo (memória coletiva)
⬜ Fase 4 — Zelador + Contador operacionais end-to-end
⬜ Fase 5 — Cosmologia completa + bootstrap automático
⬜ Fase 6 — DNA Lab (geração automática de novos agentes)
⬜ Fase 7 — Protocolo de Desafio (evolução por torneio LLM)
⬜ Fase 8+ — Vilas, negócios, escalada
```

---

## Estrutura de Pastas

```
nexus-construct/
├── agents/
│   ├── cosmology/        # zelador · arquiteto · oraculo · deus_ex_machina
│   │   └── {nome}/       # api.py · cpf.py · dna.yaml · Dockerfile · neuro/
│   ├── story/            # primeiro Pessoa Agente (Gryffindor, ENFP)
│   └── system/           # contador · cronista · arbitro · tradutor · pesquisador
├── shared/
│   ├── world_bridge.py   # fire-and-forget → bots Minecraft
│   ├── arquiteto/        # NeuroGenerator + 8 templates Jinja2
│   └── obsidian/         # NA5 base (RAG) + ObsidianWriter
├── infra/
│   ├── docker-compose.yml          # núcleo (nexus)
│   ├── docker-compose-system.yml   # programas (nexus-core-system)
│   └── docker-compose-world.yml    # mundo visual (nexus-world)
├── config/
│   └── litellm_config.yaml         # 13 modelos roteados
├── world/
│   ├── world_server.js   # HTTP:8200 · WS:8201 · Prismarine:8202
│   └── dashboard.js      # Dashboard SVG principal — porta 8203
└── tools/
    └── provider_manager.py  # Vigia de Tokens (Anthropic ↔ Blackbox)
```

---

## Documentação

| Doc | Descrição |
|---|---|
| [Estado Técnico Atual](docs/ESTADO-TECNICO-ATUAL.md) | O que está rodando agora, gaps, próximos passos |
| [Referência Técnica Completa](docs/referencia-tecnica-completa.md) | Padrões de código, paths absolutos, DNA dos agentes |
| [Vol 1 — Civilização](docs/nexus-vol1-civilizacao.md) | Visão, filosofia, o que é o Nexus |
| [Vol 2 — Arquitetura](docs/nexus-vol2-arquitetura.md) | Design técnico completo |
| [Vol 3 — Implementação](docs/nexus-vol3-implementacao.md) | Guia de construção passo a passo |

---

*Operado pelo Demiurgo via Claude Code · Fase 2 · Março 2026*
