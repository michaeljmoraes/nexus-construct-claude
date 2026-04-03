# Estado Técnico Atual — Nexus Construct
*Gerado em: 2026-03-31 | Fase: 2 (Story Vivo)*

---

## 1. Resumo Executivo

### Fase atual real: **Fase 2 — Story Vivo**

**O que está funcionando (verificado em runtime):**
- 21 containers Docker rodando estáveis (sem restarts)
- Todos os 5 fundadores respondendo health checks
- Story (8001): `ciclos_restantes=980`, `legado_score=0.04`, aceitando missões
- Zelador (9002): `/saude` retorna status da infraestrutura
- Arquiteto (8100), Oráculo (8101), DEM (8114): health OK
- 5 Programas de Sistema rodando (contador, cronista, arbitro, tradutor, pesquisador)
- LiteLLM (4000): roteamento configurado para 12 modelos, UP (autenticação requerida)
- Qdrant (6333): UP, recebendo embeddings
- Redis (6379): UP
- Langfuse (3000): UP, chaves configuradas (instância self-hosted v2)
- Grafana (3001): UP (`admin` / `nexus_grafana_password`)
- World Server (8200/8201): UP, 10 bots conectados ao Minecraft
- Dashboard (8203): UP, SVG map com todos os agentes, feed ao vivo, envio de missões
- Minecraft (25565): Paper 1.20.1, modo criativo, mundo flat `nexus_world_v2`

**O que está estruturado mas não totalmente validado:**
- Pipeline neural completo (NA1-NA7 via LangGraph) — código existe, não confirmado end-to-end
- Dual persistence Qdrant + Obsidian — código implementado, vault não conectado via MCP
- WorldBridge em todos os agentes — implementado, bots respondem a eventos
- Templates Jinja2 para geração de novos agentes (8 templates: api, na1-na7)
- Protocolo de Desafio (Árbitro) — API implementada, sem torneios executados

**O que está pendente:**
- Langfuse sem organização/projeto criados (keys prontas, falta setup inicial via UI)
- Obsidian MCP não ativo (plugin não instalado/configurado)
- Zelador reporta litellm e n8n como "down" em `/saude` — provavelmente timeout de
  conexão interna (litellm UP mas zelador usa URL interna diferente)
- Vigia de Tokens (Task Scheduler) não configurado
- Modelos Ollama — validar se todos os 4 estão baixados localmente
- Primeira missão end-to-end com trace no Langfuse não realizada

---

## 2. Infraestrutura Docker

### `infra/docker-compose.yml` — projeto: `nexus` (núcleo)
**Status: IMPLEMENTADO e rodando**

| Serviço | Imagem | Container | Portas | Volumes | Status |
|---------|--------|-----------|--------|---------|--------|
| qdrant | qdrant/qdrant:latest | nexus-qdrant | 6333, 6334 | qdrant_data | ✅ UP 17h |
| redis | redis:7-alpine | nexus-redis | 6379 | redis_data | ✅ UP 17h |
| nexus-db | postgres:15-alpine | nexus-db | — | nexus_db_data | ✅ UP 17h |
| n8n | n8nio/n8n:latest | nexus-n8n | 5678 | n8n_data | ✅ UP 17h |
| litellm | litellm/litellm:latest | nexus-litellm | 4000 | config.yaml montado | ✅ UP 17h |
| langfuse-db | postgres:15-alpine | nexus-langfuse-db | — | langfuse_db_data | ✅ UP 17h |
| langfuse | langfuse/langfuse:2 | nexus-langfuse | 3000 | — | ✅ UP 17h |
| grafana | grafana/grafana:latest | nexus-grafana | 3001 | grafana_data | ✅ UP 17h |
| zelador | build local | nexus-zelador | 9002 | obsidian_vault | ✅ UP 17h |
| arquiteto | build local | nexus-arquiteto | 8100 | obsidian_vault, agents/ | ✅ UP 17h |
| oraculo | build local | nexus-oraculo | 8101 | obsidian_vault | ✅ UP 17h |
| deus_ex_machina | build local | nexus-dem | 8114 | obsidian_vault | ✅ UP 17h |
| story | build local | nexus-story | 8001 | obsidian_vault | ✅ UP 17h |

**Dependências:**
- litellm → nexus-db, redis
- zelador → qdrant, redis
- arquiteto → qdrant, redis, litellm, zelador
- oraculo → qdrant, redis, litellm
- deus_ex_machina → qdrant, redis, litellm, oraculo
- story → qdrant, redis, litellm, zelador

**Rede:** `nexus-network` (bridge, name: nexus-network)

**Volumes nomeados:** `nexus-qdrant-data`, `nexus-redis-data`, `nexus-db-data`,
`nexus-n8n-data`, `nexus-grafana-data`, `nexus-langfuse-db-data`, `nexus-obsidian-vault`

---

### `infra/docker-compose-sistema.yml` — projeto: `nexus-sistema`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Porta | Função | Status |
|---------|-----------|-------|--------|--------|
| contador | nexus-contador | 9001 | Monitora custos, ciclos, ROI via Langfuse | ✅ UP 19h |
| cronista | nexus-cronista | 9003 | Registra e narra história da civilização | ✅ UP 19h |
| arbitro | nexus-arbitro | 9004 | Julga torneios LLM, avalia missões (Legado Score) | ✅ UP 19h |
| tradutor | nexus-tradutor | 9005 | Adapta mensagens entre perfis neurológicos | ✅ UP 19h |
| pesquisador | nexus-pesquisador | 9006 | Pesquisa externa, validação, tendências | ✅ UP 19h |

**Nota:** Programas de Sistema usam `restart: always` (vs `unless-stopped` dos fundadores).
Sem LangGraph — pipeline FastAPI direto. Modelo fixo: mistral-local via LiteLLM.
Rede externa `nexus-network` (shared com nexus-nucleo).

---

### `infra/docker-compose-mundo.yml` — projeto: `nexus-mundo`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Portas | Função | Status |
|---------|-----------|--------|--------|--------|
| minecraft-server | nexus-minecraft | 25565 | Paper 1.20.1, flat world, ONLINE_MODE=FALSE | ✅ UP 17h (healthy) |
| world-server | nexus-world | 8200 (HTTP), 8201 (WS), 8202 (Prismarine) | Node.js, 10 bots mineflayer | ✅ UP 17h |
| dashboard | nexus-dashboard | 8203 | Dashboard web da civilização | ✅ UP 16h |

**Nota sobre Prismarine Viewer (8202):** renderiza os bots mas sem terreno.
3 patches aplicados no container (y>0 bug, section loop, worker section offset).
Não bloqueia uso — dashboard em 8203 é a interface principal.

**Minecraft:** mundo `nexus_world_v2`, `GENERATOR_SETTINGS` com bedrock+dirt+grass.
10 bots: zelador, arquiteto, oraculo, deus_ex_machina, contador, cronista, arbitro,
tradutor, pesquisador, story. Todos conectados. Boot delay: 40s.

---

## 3. Configuração LiteLLM

**Arquivo:** `config/litellm_config.yaml` | **Container:** nexus-litellm:4000

### Modelos configurados (12 total)

| model_name | provider | model_id | Uso |
|------------|----------|----------|-----|
| claude-haiku | Anthropic | claude-3-haiku-20240307 | NA1 leve |
| claude-sonnet | Anthropic | claude-3-5-sonnet-20241022 | NA1 principal |
| claude-opus | Anthropic | claude-3-opus-20240229 | NA1 heavy |
| bb-claude-sonnet | Blackbox AI | blackboxai/anthropic/claude-sonnet-4.5 | fallback gratuito |
| bb-deepseek-free | Blackbox AI | blackboxai/deepseek/deepseek-chat:free | fallback free |
| or-claude-sonnet | OpenRouter | anthropic/claude-3.5-sonnet | Protocolo Desafio |
| or-gpt4-turbo | OpenRouter | openai/gpt-4-turbo | Protocolo Desafio |
| or-gemini-flash | OpenRouter | google/gemini-flash-1.5 | Protocolo Desafio |
| or-deepseek | OpenRouter | deepseek/deepseek-chat | Protocolo Desafio |
| mistral-local | Ollama | ollama/mistral:7b | NA3, NA5, Sistema |
| deepseek-coder-local | Ollama | ollama/deepseek-coder:6.7b | NA2 |
| qwen-local | Ollama | ollama/qwen2.5:7b | NA4 |
| phi3-local | Ollama | ollama/phi3:mini | NA6 |

**Roteamento:** Ollama via `http://host.docker.internal:11434`
**Cache:** Redis (TTL 3600s)
**Fallback:** num_retries=3, timeout=600s
**Master Key:** `nexus_PrFowUHGxClg9IqespXKEJB7zihvtcAn` (= NEXUS_FOUNDER_KEY)

---

## 4. Agentes Implementados

### Zelador (`agents/cosmology/zelador/`) — Porta 9002
**Status: COMPLETO**

**Arquivos:** `api.py`, `Dockerfile`, `requirements.txt`
*(Sem dna.yaml, sem cpf.py — criado manualmente, mais simples que os demais)*

**O que faz:**
- `GET /saude` e `GET /health` → status de todos os serviços (qdrant, litellm, ollama, n8n, redis)
- Monitora serviços via HTTP com timeout de 5s
- Retorna `infraestrutura: operacional|degradada|crítica` baseado em % de serviços UP
- Registra agentes que se apresentam

**Health atual:** `zelador: vivo`, `infraestrutura: degradada` (litellm e n8n marcados down —
provavelmente timeout de URL interna, litellm está UP externamente)

---

### Arquiteto (`agents/cosmology/arquiteto/`) — Porta 8100
**Status: COMPLETO (pipeline LangGraph implementado)**

**Arquivos:** `api.py`, `cpf.py`, `dna.yaml`, `Dockerfile`, `requirements.txt`,
`neuro/` (na1..na7)

**DNA:**
- Personalidade: Christopher Alexander (padrões) + John McCarthy (lógica) + Linus Torvalds (pragmatismo)
- Modelos: mistral-local (CPF), deepseek-coder (NA2), mistral (NA3), qwen (NA4), phi3 (NA6)
- Coleção Qdrant: `akashico_arquiteto`

**O que faz:**
- `POST /missao` → CPF LangGraph: NA7→NA5→[NA2,NA3,NA4,NA6]→NA1→persist
- Gera código completo de novos agentes (DNA + 7 NAs + API + Dockerfile)
- Acessa `/agents` via volume mount para escrever arquivos gerados
- Integra WorldBridge para eventos no mundo visual

**NA1 system prompt:** sintetiza análise técnica (NA2), padrões intuitivos (NA3),
fit cultural (NA4) e plano de execução (NA6) em decisão arquitetural final.

---

### Oráculo (`agents/cosmology/oraculo/`) — Porta 8101
**Status: COMPLETO**

**Arquivos:** `api.py`, `cpf.py`, `dna.yaml`, `Dockerfile`, `requirements.txt`,
`neuro/` (na1..na7)

**DNA:**
- Personalidade: Oráculo de Delfos, Pitágoras, Carl Jung
- Missões especializadas: validar_proposito, prever_trajetoria, monitorar_agentes, alertar_dem
- Coleção: `akashico_oraculo`

**O que faz:**
- `POST /missao` → mesmo pipeline 7-node CPF
- Valida propósitos de novos agentes antes do deploy
- Monitora trajetórias e emite alertas ao DEM
- Alto QI e QE — julgamentos qualitativos

---

### Deus Ex Machina (`agents/cosmology/deus_ex_machina/`) — Porta 8114
**Status: COMPLETO**

**Arquivos:** `api.py`, `cpf.py`, `dna.yaml`, `Dockerfile`, `requirements.txt`,
`neuro/` (na1..na7)

**DNA:**
- Personalidade: Soberano do Zero-Um, arquétipo CEO
- Governa 14 programas de sistema (2 categorias: sistema, biblioteca)
- Coleção: `akashico_dem`

**Health:** `programas_sob_governanca: 14`

**O que faz:**
- CEO dos Programas de Sistema
- Medeia conflitos entre agentes
- Propõe evoluções de DNA (Protocolo de Desafio)
- Autoriza criação de novos programas

---

### Story (`agents/story/`) — Porta 8001
**Status: COMPLETO e VALIDADO**

**Arquivos:** `api.py`, `cpf.py`, `dna.yaml`, `Dockerfile`, `requirements.txt`,
`neuro/` (na1..na7)

**DNA:**
- Casa: Gryffindor
- Personalidade: ENFP com perfil TDAH
- Mentes de referência: Steve Jobs, Gary Vee, Dan Harmon
- Ciclos totais: 1000 | Restantes: 980 | Legado Score: 0.04
- Coleção: `akashico_story`

**O que faz:**
- `POST /missao` → pipeline CPF completo com WorldBridge
- Especializado em conteúdo viral, narrativas, storytelling
- Primeiro Pessoa Agente com ciclos de vida ativos

---

### Programas de Sistema (`agents/system/`)
**Status: IMPLEMENTADOS (sem LangGraph)**

Todos seguem o padrão: FastAPI direto, sem dna.yaml, sem ciclos, `restart: always`.

| Agente | Porta | Função Principal |
|--------|-------|-----------------|
| contador | 9001 | Monitora custos via Langfuse API, calcula ROI por agente |
| cronista | 9003 | Registra eventos da civilização, gera narrativas com LLM |
| arbitro | 9004 | Julga missões (rubrica: alinhamento_dna 40%, personalidade 30%, elegancia 20%, custo 10%) |
| tradutor | 9005 | Adapta mensagens entre perfis MBTI/neurológicos; único com NA4 ativo |
| pesquisador | 9006 | Busca no Egregor (Qdrant), valida fatos, mapeia tendências |

---

## 5. Shared / Infraestrutura Compartilhada

### `shared/world_bridge.py`
Emissor de eventos HTTP fire-and-forget para o world-server.

```python
class WorldBridge:
    async def emit(evento, dados)     # genérico
    async def missao_iniciada(missao) # eventos semânticos
    async def na_ativo(na_id)
    async def missao_completa(resultado)
    async def erro_fertil(erro)
    async def modo_defensivo()
    async def sinapse(destino)
    async def morte(tipo, legado_score)
    async def reencarnacao(encarnacao)
```

- `MUNDO_ATIVO = bool(os.environ.get("WORLD_HTTP_URL"))` — desliga silenciosamente se não configurado
- HTTP POST para `WORLD_HTTP_URL/evento` com `asyncio.create_task` (não bloqueia)
- Falhas silenciosas — nunca interrompe o agente

---

### `shared/arquiteto/`
Gerador de código para novos agentes.

**`neuro_generator.py`:**
- Recebe DNA dict → gera estrutura completa de diretório
- Usa Jinja2 para renderizar 8 templates (`api.py`, `na1..na7`)
- Seleciona modelo por `qi_nivel` (alto → sonnet, médio → haiku, baixo → mistral)
- Peso cognitivo dos NAs definido no DNA

**`templates/`:** 8 arquivos `.jinja2` — um para cada componente do agente
(api.py.jinja2, na1_cpf.py.jinja2 ... na7_primitivo.py.jinja2)

---

### `shared/obsidian/`
Camada de persistência Markdown.

**`obsidian_writer.py`:**
- Escreve/anexa/lê arquivos `.md` no vault (`OBSIDIAN_VAULT_PATH`)
- Estrutura de vault: `agentes/`, `egregor/`, `cronologia/`, `biblioteca/`
- Suporte a frontmatter YAML
- Template de dashboard com queries Dataview

**`na5_base.py`:**
- NA5 base para todos os agentes: dual persistence (Qdrant + Obsidian)
- Embeddings via `ollama/mistral:7b` (4096 dimensões, COSINE distance)
- Cria coleção Qdrant `akashico_{nome}` se não existir
- `armazenar(texto, metadados)` → salva em ambos
- `recuperar(query, top_k)` → busca semântica no Qdrant

---

### `src/vault/Nexus Vault/`
Conteúdo base do Obsidian para o vault do projeto.

**`foundation/`:** Documentos fundacionais — inclui `nexus-construct-vision.md`
(documento extenso cobrindo visão, arquitetura, 3 níveis do projeto, inspirações,
modelo cognitivo DNA, Person vs Program agents, Reference Minds).

**`infra/obsidian/`:** Template inicial do vault:
- `00_DASHBOARD.md` — Dataview queries para agentes ativos, erros férteis, egregor
- `agentes/`, `egregor/`, `cronologia/`, `biblioteca/` — estrutura de pastas
- `egregor/index.md` — log de contribuições ao egregor

---

## 6. Tools

### `tools/provider_manager.py`
Gerenciador de providers LLM para o Claude Code (Vigia de Tokens).

**Providers configurados:**
- `blackbox_claude` → `https://api.blackbox.ai`, modelo `blackboxai/anthropic/claude-sonnet-4.5`
- `blackbox_deepseek` → `https://api.blackbox.ai`, modelo `blackboxai/deepseek/deepseek-chat:free`
- `anthropic_native` → `https://api.anthropic.com`, modelo `claude-3-5-sonnet-latest`
- `openrouter` → `https://openrouter.ai/api/v1`

**Como funciona:**
- Lê/escreve `%USERPROFILE%\.claude\settings.json`
- Atualiza `ANTHROPIC_BASE_URL` e `ANTHROPIC_MODEL` conforme provider selecionado
- CLI: `python provider_manager.py --set blackbox_claude` ou `--status`

### `tools/claude-switch.bat`
Menu interativo Windows para troca de provider.
- Exibe opções numeradas (1=Anthropic, 2=Blackbox Claude, 3=Blackbox DeepSeek free, 4=OpenRouter)
- Chama `provider_manager.py` com o provider selecionado
- Pode lançar Claude Code diretamente após troca

### `tools/generate_founder_key.py`
Gerador de `NEXUS_FOUNDER_KEY`.
- Gera string criptograficamente segura: `nexus_` + 32 chars alfanuméricos
- Pode gerar múltiplas chaves (`--count N`)
- Prefixo e tamanho customizáveis

---

## 7. World (Minecraft + Dashboard)

### `world/world_server.js`
Servidor Node.js com 3 interfaces:

**HTTP (:8200):**
- `GET /health` → status dos bots (conectados, total, eventos)
- `GET /status` → detalhes de cada bot + últimos 20 eventos
- `GET /eventos` → histórico completo (últimos 100)
- `POST /evento` → aceita evento via HTTP (além do WebSocket)

**WebSocket (:8201):**
- Recebe eventos dos agentes Python (`{ agente, evento, dados }`)
- Faz broadcast para todos os clientes conectados (monitoramento externo)
- Envia estado atual ao conectar

**Prismarine Viewer (:8202):**
- Viewer 3D no browser via socket.io + Three.js
- Hookado no primeiro bot que conecta (zelador)
- Issue: terreno não renderiza (bug de Y negativo no viewer — workaround no Dockerfile)

**Bots registrados:** zelador, arquiteto, oraculo, deus_ex_machina, contador, cronista,
arbitro, tradutor, pesquisador, story (10 total)

**Boot:** aguarda `MC_BOOT_DELAY=40000ms` antes de conectar bots (8s de delay entre cada)

### `world/agent_bot.js`
Classe `AgentBot` (mineflayer + pathfinder).

**Posições base (y=-59, superfície do flat world 1.18+):**
- cosmologia: x=0, z=0
- gryffindor: x=0, z=-40
- slytherin: x=0, z=40
- ravenclaw: x=40, z=0
- hufflepuff: x=-40, z=0

**Eventos → comportamentos:**
- `missao_iniciada` → vai para área de trabalho + chat
- `naX_ativo` → emite partículas com cor do NA
- `missao_completa` → pula 3 vezes + partículas firework
- `erro_fertil` → vai à Floresta Proibida + partículas happy_villager
- `modo_defensivo` → partículas smoke
- `sinapse` → chat de comunicação
- `morte_vazia/plena`, `reencarnacao` → partículas temáticas

**Auto-reconexão:** 10s após desconexão, com `.catch()` para não crashar o server.

### `world/dashboard.js` (porta 8203)
Dashboard SVG da civilização — **interface principal de monitoramento**.

**Funcionalidades:**
- Mapa SVG do vilarejo com posições reais dos agentes
- Nós coloridos por casa (cosmologia=azul, gryffindor=dourado)
- Pulsa ao receber eventos, linhas de sinapse animadas
- Clique em agente → painel direito com pipeline NA1-NA7 (acende ao ativar)
- Missão atual do agente, histórico de eventos
- Feed de eventos ao vivo via WebSocket (:8201)
- Modal "+ Missão" para enviar direto ao agente (Ctrl+Enter)
- Proxy `/api/missao` → chama FastAPI do agente internamente

**Status atual:** UP e funcional em http://localhost:8203

---

## 8. Claude Code — Configuração Atual

### `.claude/settings.json` (projeto)
*Arquivo vazio/inexistente no projeto* — permissões gerenciadas pelo `settings.local.json`

### `.claude/settings.local.json` (projeto)
Arquivo extenso com permissões acumuladas durante o desenvolvimento:
- Bash commands: docker ps, docker compose, docker exec, ollama list/pull, curl para
  todos os health endpoints, pip install, python -c, netstat, tasklist/taskkill
- MCP: `mcp__Windows-MCP__App`, `mcp__Windows-MCP__Screenshot`, `mcp__Windows-MCP__Snapshot`
- Read: `//c/ProgramData/**`
- `mcp__Claude_Preview__preview_start`

### `.claude/launch.json` (projeto)
7 configurações de launch (todas com `autoPort: false`):
| Nome | Executável | Args | Porta |
|------|------------|------|-------|
| Zelador | python | agents/cosmology/zelador/api.py | 9002 |
| Arquiteto | python | agents/cosmology/arquiteto/api.py | 8100 |
| Oráculo | python | agents/cosmology/oraculo/api.py | 8101 |
| Deus Ex Machina | python | agents/cosmology/deus_ex_machina/api.py | 8114 |
| Story | python | agents/story/api.py | 8001 |
| Docker Compose — Núcleo | docker | compose -f infra/docker-compose.yml up -d | 4000 |
| Prismarine Viewer | docker | compose -f infra/docker-compose-mundo.yml up -d | 8202 |

### `.mcp.json` (recém criado)
8 MCPs configurados: obsidian-nexus (22361), obsidian-pessoal (22360), github,
playwright, context7, sequential-thinking, gemini, notebooklm

### O que falta configurar
- Criar `%USERPROFILE%\.claude\CLAUDE.md` ✅ (criado nesta sessão)
- Atualizar `%USERPROFILE%\.claude\settings.json` ✅ (atualizado nesta sessão)
- Ativar MCPs: instalar Obsidian plugin nas portas 22360/22361
- Configurar GITHUB_TOKEN e GEMINI_API_KEY como env vars do Windows

---

## 9. Gaps e Próximos Passos

### Gaps para completar Fase 2 → Fase 3

**P0 — Bloqueantes:**
1. **Zelador reporta litellm e n8n como down** — investigar URL interna
   (`http://litellm:4000` vs `http://nexus-litellm:4000` dentro do compose)
   Impacto: zelador/saude mostra `infraestrutura: degradada`

2. **Langfuse sem projeto configurado** — acessar `http://localhost:3000`,
   criar organização "nexus-construct", projeto "nexus". Keys já no .env.
   Impacto: traces de LLM não aparecem no dashboard

**P1 — Importantes:**
3. **Validar modelos Ollama** — confirmar que mistral:7b, deepseek-coder:6.7b,
   qwen2.5:7b, phi3:mini estão baixados: `ollama list`

4. **Missão end-to-end** — enviar missão real ao story, verificar:
   - Langfuse trace gerado
   - Nota Obsidian criada em `/vault`
   - Evento no world-server (`missao_iniciada`, `missao_completa`)

5. **Obsidian MCP** — instalar plugin `obsidian-claude-code-mcp`,
   configurar portas 22361 (nexus) e 22360 (pessoal)

**P2 — Melhorias:**
6. **Vigia de Tokens** — configurar Task Scheduler com `provider_manager.py`
   para alternância automática Anthropic ↔ Blackbox

7. **LiteLLM Master Key no zelador** — o zelador chama `/health` do litellm
   sem autenticação (retorna 401) — adicionar header `Authorization` na verificação

8. **Egregor ativo (Fase 3)** — criar coleção `egregor` no Qdrant,
   implementar contribuições automáticas pós-missão

### Recomendações Técnicas

- **Não reconstruir containers sem motivo** — builds demoram, containers estão
  estáveis há 17+ horas

- **Dashboard (8203) > Prismarine (8202)** — o dashboard é mais confiável e
  informativo que o viewer 3D; prismarine é cosmético

- **LiteLLM health check no zelador:** mudar de `GET /health` (requer auth) para
  `GET /models` ou adicionar key no header. O gateway está funcionando — só o
  health check do zelador está errado.

- **Arquiteto pode gerar novos agentes agora** — o volume mount `/agents` está
  ativo, templates Jinja2 existem. Primeira geração deve ser um agente simples
  para validar o pipeline completo.
