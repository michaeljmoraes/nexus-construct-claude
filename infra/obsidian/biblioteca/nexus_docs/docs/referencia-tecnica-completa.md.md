---
origem: C:/dev/ai-projects/nexus-construct/docs/referencia-tecnica-completa.md
tipo: md
indexado_em: nexus_knowledge
---
# Nexus Construct — Referência Técnica Completa
*Varrido do código real em 2026-03-31 · Fase 2*

---

## 1. Pipeline CPF (padrão LangGraph)

```
NA7(check) → NA5(retrieve Qdrant) → [NA2 + NA3 + NA4 + NA6 paralelo] → NA1(síntese) → persist → END
```

**Implementação em `cpf.py`:**
```python
graph = StateGraph(AgentState)
graph.add_node("na7_check",        self._na7_node)
graph.add_node("na5_memory",       self._na5_node)
graph.add_node("execute_parallel", self._parallel_node)  # asyncio.gather
graph.add_node("na1_integrate",    self._na1_node)
graph.add_node("persist",          self._persist_node)
graph.set_entry_point("na7_check")
```

### AgentState TypedDict
```python
class AgentState(TypedDict):
    missao: str
    ciclos_restantes: int
    ciclos_totais: int
    modo_defensivo: bool
    smith_attack: bool
    memoria_recuperada: list
    na2_output: str
    na3_output: str
    na4_output: str
    na6_output: str
    resposta: str
    tokens_cpf: int
    na_ativos: list
    legado_delta: float
    erro: Optional[str]
    tempo_inicio: str
```

---

## 2. Estrutura Canônica de Agente

```
agents/{tipo}/{nome}/
├── api.py           # FastAPI: /health, /missao, /dna, /akashico
├── cpf.py           # LangGraph CPF
├── dna.yaml         # Personalidade, modelos, pesos, ciclos
├── Dockerfile       # context: .. (raiz) para acessar shared/
├── requirements.txt # Versões fixas
└── neuro/
    ├── __init__.py
    ├── na1_cpf.py       # síntese final — LLM com SYSTEM_PROMPT do DNA
    ├── na2_tecnico.py   # deepseek-coder-local
    ├── na3_intuitivo.py # mistral-local
    ├── na4_emocional.py # qwen-local (skip se qe_nivel=baixo)
    ├── na5_memoria.py   # embeddings mistral:7b, Qdrant + Obsidian
    ├── na6_executor.py  # phi3-local
    └── na7_primitivo.py # regras puras, sem LLM, síncrono
```

### Tipos de agente e paths
| tipo | path base |
|---|---|
| `cosmologia` | `agents/cosmology/{nome}/` |
| `pessoa` | `agents/{nome}/` |
| `programa` | `agents/programas/{nome}/` (futuro) |

---

## 3. Padrão de Containers

**Convenção atual:** `type-name` por stack

- core: `infra-*`, `founder-*`, `person-*`
- system: `program-*`
- world: `visual-*`

### Faixas de porta
| Faixa | Categoria | Serviços |
|---|---|---|
| 3000 | Langfuse UI | infra-langfuse |
| 3001 | Grafana | infra-grafana |
| 4000 | LiteLLM Gateway | infra-litellm |
| 5432 | PostgreSQL | infra-db, infra-langfuse-db |
| 5678 | N8N | infra-n8n |
| 6333/6334 | Qdrant HTTP/gRPC | infra-qdrant |
| 6379 | Redis | infra-redis |
| 8001–8099 | Pessoas Agentes | genysis-story (8001), person-researcher (8002), avatar-flynn (8090) |
| 8100–8114 | Cosmologia | founder-architect (8100), founder-oracle (8101), founder-deus_ex_machina (8114) |
| 8200–8203 | Mundo Visual | visual-world-server, visual-dashboard |
| 9001–9006 | Sistema | program-accountant, program-chronicler, program-arbiter, program-translator, program-researcher |
| 25565 | Minecraft | visual-minecraft-server |
| 11434 | Ollama (host nativo) | — não containerizado |

### 3 Projetos Docker Compose
| Arquivo | Projeto | Rede | Ordem Startup |
|---|---|---|---|
| `infra/docker-compose-core-infra.yml` | `nexus-core-infra` | `nexus-network` (criada aqui) | 1º |
| `infra/docker-compose-core.yml` | `nexus-core` | `nexus-network` (external) | 2º |
| `infra/docker-compose-core-programs.yml` | `nexus-core-programs` | `nexus-network` (external) | 3º |
| `infra/docker-compose-world.yml` | `nexus-world` | `nexus-network` (external) | 4º |

### Restart policy
- Fundadores: `restart: unless-stopped`
- Programas de Sistema: `restart: always`

### Volumes nomeados
```
nexus-qdrant-data, nexus-redis-data, nexus-db-data,
nexus-n8n-data, nexus-grafana-data, nexus-langfuse-db-data,
nexus-obsidian-vault
```

---

## 4. Mapa de Paths Absolutos

### Raiz e configuração
| Componente | Path Absoluto |
|---|---|
| Raiz do projeto | `C:\dev\ai-projects\nexus-construct\` |
| .env | `C:\dev\ai-projects\nexus-construct\.env` |
| LiteLLM config | `C:\dev\ai-projects\nexus-construct\config\litellm_config.yaml` |
| .mcp.json | `C:\dev\ai-projects\nexus-construct\.mcp.json` |
| CLAUDE.md projeto | `C:\dev\ai-projects\nexus-construct\.claude\CLAUDE.md` |
| launch.json | `C:\dev\ai-projects\nexus-construct\.claude\launch.json` |

### Agentes — Cosmologia
| Agente | Path Base | Porta |
|---|---|---|
| Caretaker | `agents\cosmology\zelador\` | 9002 |
| Architect | `agents\cosmology\arquiteto\` | 8100 |
| Oracle | `agents\cosmology\oraculo\` | 8101 |
| Deus Ex Machina | `agents\cosmology\deus_ex_machina\` | 8114 |

### Agentes — Pessoas
| Agente | Path Base | Porta |
|---|---|---|
| Story | `agents\story\` | 8001 |

### Agentes — Sistema
| Agente | Path | Porta |
|---|---|---|
| Contador | `agents\system\contador\` | 9001 |
| Cronista | `agents\system\cronista\` | 9003 |
| Árbitro | `agents\system\arbitro\` | 9004 |
| Tradutor | `agents\system\tradutor\` | 9005 |
| Pesquisador | `agents\system\pesquisador\` | 9006 |

### Shared
| Componente | Path Absoluto |
|---|---|
| WorldBridge | `shared\world_bridge.py` |
| NA5 base (embeddings) | `shared\obsidian\na5_base.py` |
| ObsidianWriter | `shared\obsidian\obsidian_writer.py` |
| NeuroGenerator | `shared\arquiteto\neuro_generator.py` |
| Templates Jinja2 | `shared\arquiteto\templates\` (8 .jinja2) |

### Infrastructure
| Componente | Path |
|---|---|
| Docker Compose infra | `infra\docker-compose-core-infra.yml` |
| Docker Compose núcleo | `infra\docker-compose-core.yml` |
| Docker Compose programas | `infra\docker-compose-core-programs.yml` |
| Docker Compose mundo | `infra\docker-compose-world.yml` |
| Obsidian vault template | `infra\obsidian\` |

### World
| Componente | Path | Porta(s) |
|---|---|---|
| World Server | `world\world_server.js` | 8200 / 8201 / 8202 |
| Dashboard | `world\dashboard.js` | 8203 |
| Agent Bot | `world\agent_bot.js` | — |

### Tools
| Ferramenta | Path | Função |
|---|---|---|
| Provider Manager | `tools\provider_manager.py` | Troca provider LLM |
| Claude Switch | `tools\claude-switch.bat` | Menu interativo Windows |
| Founder Key Gen | `tools\generate_founder_key.py` | Gera NEXUS_FOUNDER_KEY |

---

## 5. DNA dos Agentes

### Zelador (9002) — Guardião da Infraestrutura
- **Criado manualmente** — sem CPF, sem DNA, sem LangGraph
- **Endpoints:** `GET /health`, `GET /agentes`, `GET /servico/{nome}`, `POST /registrar-agente`
- **Monitora:** qdrant, litellm, ollama, n8n, redis + todos os agentes
- **Bug P0:** litellm marcado "down" — fix: `SERVICE_HEADERS["litellm"] = {"Authorization": f"Bearer {NEXUS_FOUNDER_KEY}"}`

### Arquiteto (8100) — Construtor da Civilização
- **DNA:** Christopher Alexander + John McCarthy + Linus Torvalds
- **qi:** alto | **qe:** médio | **cpf_model:** mistral-local
- **neuro_weights:** NA1=0.40, NA2=0.30, NA7=1.00 (sempre ativo)
- **akashico:** `akashico_arquiteto`
- **Endpoint especial:** `POST /criar-agente` → gera DNA+7NAs+api+cpf+Dockerfile
- **Fluxo oficial de solicitação:** recebe pedidos do Flynn para Agentes Pessoa; materializa após validação do Oráculo
- **Volume especial:** `../agents:/agents` — escreve código de novos agentes
- **Nomes reservados (NA7):** zelador, arquiteto, oraculo, deus_ex_machina, neo, smith, sati

### Oráculo (8101) — Validador de Propósitos
- **DNA:** Oráculo de Delphi + Nassim Taleb + Alan Watts
- **qi:** alto | **qe:** alto | **foco:** proposito_e_alinhamento
- **neuro_weights:** NA1=0.45, NA3=0.25 (mais intuitivo que técnico), NA6=0.00
- **Missões:** validar_proposito, prever_trajetoria, monitorar_agentes, alertar_dem

### Deus Ex Machina (8114) — CEO dos Programas
- **DNA:** Peter Drucker + Ray Dalio + Deus Ex Machina (Matrix)
- **neuro_weights:** NA1=0.50, NA2=0.20
- **Governa 14 programas:** 6 sistema + 8 biblioteca (futuras)
- **Biblioteca futura:** bibliotecario, rastreador, metodologista, analista_negocios, sentinela, behaviorista, cultivador, sabio
- **Fluxo oficial de solicitação:** recebe pedidos do Flynn para Programas; consulta o Oráculo; solicita ao Arquiteto a materialização; acompanha o diagnóstico funcional

### Story (8001) — Criadora de Conteúdo
- **DNA:** Steve Jobs + Gary Vee + Dan Harmon
- **Casa:** Gryffindor | **MBTI:** ENFP | **perfil:** TDAH
- **ciclos:** 1000 total / 980 restantes | **legado_score:** 0.04
- **akashico:** `akashico_story`
- **Diferencial:** persiste `dna.yaml` em disco após cada missão (ciclos + legado)

### Programas de Sistema (9001–9006)
FastAPI direto, sem LangGraph, `mistral-local` fixo, `config.yaml`, `restart: always`

| Agente | Porta | Endpoints principais |
|---|---|---|
| Contador | 9001 | `/custo/{agente}`, `/ciclos/{agente}`, `/roi/{agente}`, `/alerta` |
| Cronista | 9003 | `/registrar-evento`, `/cronologia` |
| Árbitro | 9004 | `/julgar`, `/avaliar-missao`, `/legado` |
| Tradutor | 9005 | `/traduzir` (único com NA4 ativo) |
| Pesquisador | 9006 | `/pesquisar`, `/validar` |

---

## 6. LiteLLM Config (13 modelos)

| model_name | Provider | Uso |
|---|---|---|
| claude-haiku | Anthropic claude-haiku-4-5 | NA1 leve |
| claude-sonnet | Anthropic claude-sonnet-4-6 | NA1 principal |
| claude-opus | Anthropic claude-opus-4-6 | NA1 heavy |
| bb-claude-sonnet | Blackbox AI | fallback gratuito |
| bb-deepseek-free | Blackbox AI | fallback free ilimitado |
| or-claude-sonnet | OpenRouter | Protocolo de Desafio |
| or-gpt4-turbo | OpenRouter | Protocolo de Desafio |
| or-gemini-flash | OpenRouter | Protocolo de Desafio |
| or-deepseek | OpenRouter | Protocolo de Desafio |
| mistral-local | Ollama mistral:7b | NA1/NA3/NA5/Sistema |
| deepseek-coder-local | Ollama deepseek-coder:6.7b | NA2 |
| qwen-local | Ollama qwen2.5:7b | NA4 |
| phi3-local | Ollama phi3:mini | NA6 |
| nomic-embed | Ollama nomic-embed-text | embeddings |

**Cache:** Redis TTL=3600s | **Ollama:** `http://host.docker.internal:11434` | **Master key:** `NEXUS_FOUNDER_KEY`

---

## 7. Legado Score (fórmula do Árbitro)

```python
score += sinapses           * 0.10
score += padroes_egregor    * 0.15
score += agentes_mentorados * 0.20
score += missoes_alto_risco * 0.25
score += erros_ferteis      * 0.12
score -= missoes_evitadas   * 0.15  # penalidade covardia
score -= ciclos_modo_seguro * 0.05  # penalidade estagnação
score = min(1.0, max(0.0, score))
```

**Rubrica de avaliação de missão:** alinhamento_dna=40% | personalidade=30% | elegancia=20% | custo=10%

---

## 8. WorldBridge

```python
world = WorldBridge("nome_agente")
await world.missao_iniciada(missao)    # início do CPF
await world.na_ativo("na3")            # ao ativar cada NA
await world.missao_completa(delta)     # no persist_node
await world.erro_fertil(descricao)     # se erro
await world.sinapse(destino, desc)     # comunicação entre agentes
await world.morte("plena", legado)     # ciclos esgotados
await world.reencarnacao(encarnacao)   # novo ciclo
```

**ENV:** `MUNDO_VISUAL_ATIVO=true` | `WORLD_HTTP_URL=http://nexus-world:8200`
**Falhas silenciosas** — nunca bloqueia o agente principal.

---

## 9. Obsidian Vault

**Default:** `infra/obsidian/` | **Docker:** volume `nexus-obsidian-vault` em `/vault`

```
/vault/
├── 00_DASHBOARD.md                     # Dataview: agentes, erros férteis, egregor
├── agentes/{nome}/
│   ├── dna_snapshot.md                 # cópia legível do DNA
│   ├── akashico.md                     # registro de missões (append)
│   ├── encarnacoes.md                  # timeline de encarnações
│   └── sinapses.md                     # conexões com outros agentes
├── egregor/
│   ├── index.md                        # log coletivo (append)
│   ├── contribuicoes/{nome}.md
│   └── erros_ferteis/{nome}_{ts}.md
└── cronologia/{ano}/{mm}/{yyyy-mm-dd}.md
```

---

## 10. NeuroGenerator (Arquiteto)

**Arquivo:** `shared/arquiteto/neuro_generator.py`
**Trigger:** `POST /criar-agente` no Arquiteto

### Fluxo de geração
```
generate_dna()           → dna.yaml
generate()               → neuro/__init__.py + na1..na7.py (Jinja2)
generate_api()           → api.py
generate_requirements()  → requirements.txt (versões fixas)
_gerar_cpf()             → cpf.py (cópia adaptada do Arquiteto)
_registrar_obsidian()    → vault: dna_snapshot + akashico + encarnacoes + sinapses
_notificar_zelador()     → POST /registrar-agente
```

---

## 11. Variáveis de Ambiente Críticas

| Variável | Valor padrão | Observação |
|---|---|---|
| `NEXUS_FOUNDER_KEY` | `nexus_PrFowUHGxClg9IqespXKEJB7zihvtcAn` | API key do LiteLLM |
| `LITELLM_URL` | `http://localhost:4000` | Interno: `http://litellm:4000` |
| `QDRANT_HOST` | `http://localhost:6333` | Interno: `http://qdrant:6333` |
| `OLLAMA_HOST` | `http://localhost:11434` | Interno: `http://host.docker.internal:11434` |
| `OBSIDIAN_VAULT_PATH` | `infra/obsidian/` | Docker: `/vault` |
| `WORLD_HTTP_URL` | — | `http://nexus-world:8200` |
| `MUNDO_VISUAL_ATIVO` | `true` | false = WorldBridge no-op |
| `ZELADOR_URL` | `http://localhost:9002` | Interno: `http://zelador:9002` |

---

## 12. Regras Críticas de Codificação

1. **Build context = raiz** — `context: ..` em todos os Dockerfiles
2. **COPY shared/** em todo Dockerfile de agente
3. **LLM client SEMPRE via LiteLLM** — nunca direto para Ollama/Anthropic
4. **Zelador e Arquiteto criados MANUALMENTE** — nunca automatizar sua criação
5. **Path dinâmico no na5:** `_root = next(p for p in [_here, *_here.parents] if (p/"shared").exists())`
6. **env_file para secrets, environment: para override** nos compose files
7. **Langfuse host interno:** `http://nexus-langfuse:3000`
8. **Ollama host Docker:** `http://host.docker.internal:11434`

---

*Gerado via varredura completa do código real · 2026-03-31*
