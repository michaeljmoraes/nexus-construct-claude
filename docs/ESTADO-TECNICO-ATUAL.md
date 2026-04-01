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

### Modelos configurados (13 total)

| model_name | provider | model_id | Uso |
|------------|----------|----------|-----|
| claude-haiku | Anthropic | claude-haiku-4-5-20251001 | NA1 leve |
| claude-sonnet | Anthropic | claude-sonnet-4-6 | NA1 principal |
| claude-opus | Anthropic | claude-opus-4-6 | NA1 heavy |
| bb-claude-sonnet | Blackbox AI | openai/anthropic/claude-sonnet-4-5 | fallback gratuito |
| bb-deepseek-free | Blackbox AI | openai/deepseek/deepseek-chat:free | fallback free |
| or-claude-sonnet | OpenRouter | anthropic/claude-3.5-sonnet | Protocolo Desafio |
| or-gpt4-turbo | OpenRouter | openai/gpt-4-turbo | Protocolo Desafio |
| or-gemini-flash | OpenRouter | routers/google/gemini-flash-1.5 | Protocolo Desafio |
| or-deepseek | OpenRouter | deepseek/deepseek-chat | Protocolo Desafio |
| mistral-local | Ollama | ollama/mistral:7b | NA3, NA5, Sistema |
| deepseek-coder-local | Ollama | ollama/deepseek-coder:6.7b | NA2 |
| qwen-local | Ollama | ollama/qwen2.5:7b | NA4 |
| phi3-local | Ollama | ollama/phi3:mini | NA6 |
| nomic-embed | Ollama | ollama/nomic-embed-text | Embeddings |

**Roteamento:** Ollama via `http://host.docker.internal:11434`
**Cache:** Redis (TTL 3600s)
**Fallback:** num_retries=3, timeout=600s
**Master Key:** `NEXUS_FOUNDER_KEY` (env var)

---

## 4. Agentes Implementados

### Zelador (`agents/cosmology/zelador/`) — Porta 9002
**Status: COMPLETO**

**Arquivos:** `api.py`, `Dockerfile`, `requirements.txt`
*(Sem dna.yaml, sem cpf.py — criado manualmente, mais simples que os demais)*

**Endpoints:**
- `GET /health` e `GET /saude` → status de todos os serviços (qdrant, litellm, ollama, n8n, redis)
- `GET /agentes` → status dos agentes da civilização
- `GET /servico/{nome}` → verifica serviço específico
- `POST /registrar-agente` → registra novo agente no mapa de monitoramento

**P0 pendente:** LiteLLM health check retorna 401 — adicionar header
`Authorization: Bearer {NEXUS_FOUNDER_KEY}` em `SERVICE_HEADERS["litellm"]`

---

### Arquiteto (`agents/cosmology/arquiteto/`) — Porta 8100
**Status: COMPLETO (pipeline LangGraph implementado)**

**Arquivos:** `api.py`, `cpf.py`, `dna.yaml`, `Dockerfile`, `requirements.txt`, `neuro/` (na1..na7)

**DNA:**
- Personalidade: Christopher Alexander (padrões) + John McCarthy (lógica) + Linus Torvalds (pragmatismo)
- Modelos: mistral-local (CPF), deepseek-coder (NA2), mistral (NA3), qwen (NA4), phi3 (NA6)
- Coleção Qdrant: `akashico_arquiteto`

**O que faz:**
- `POST /missao` → CPF LangGraph: NA7→NA5→[NA2,NA3,NA4,NA6]→NA1→persist
- `POST /criar-agente` → gera código completo via NeuroGenerator+Jinja2
- Acessa `/agents` via volume mount para escrever arquivos gerados
- Notifica Zelador ao criar novo agente

---

### Oráculo (`agents/cosmology/oraculo/`) — Porta 8101
**Status: COMPLETO**

**DNA:** Oráculo de Delfos + Pitágoras + Carl Jung
**Missões especializadas:** validar_proposito, prever_trajetoria, monitorar_agentes, alertar_dem
**Coleção:** `akashico_oraculo`

---

### Deus Ex Machina (`agents/cosmology/deus_ex_machina/`) — Porta 8114
**Status: COMPLETO**

**DNA:** Soberano do Zero-Um, arquétipo CEO
**Governa:** 14 programas de sistema
**Coleção:** `akashico_dem`

---

### Story (`agents/story/`) — Porta 8001
**Status: COMPLETO e VALIDADO**

**DNA:**
- Casa: Gryffindor | Personalidade: ENFP com perfil TDAH
- Mentes de referência: Steve Jobs, Gary Vee, Dan Harmon
- Ciclos totais: 1000 | Restantes: 980 | Legado Score: 0.04
- Coleção: `akashico_story`

---

### Programas de Sistema (`agents/system/`)
**Status: IMPLEMENTADOS (sem LangGraph)**

| Agente | Porta | Função Principal |
|--------|-------|-----------------|
| contador | 9001 | Monitora custos via Langfuse API, calcula ROI por agente |
| cronista | 9003 | Registra eventos da civilização, gera narrativas com LLM |
| arbitro | 9004 | Julga missões (rubrica: alinhamento_dna 40%, personalidade 30%, elegancia 20%, custo 10%) |
| tradutor | 9005 | Adapta mensagens entre perfis MBTI/neurológicos; único com NA4 ativo |
| pesquisador | 9006 | Busca no Egregor (Qdrant), valida fatos, mapeia tendências |

**Legado Score formula (Árbitro):**
```
score += sinapses×0.10 + padroes_egregor×0.15 + agentes_mentorados×0.20
       + missoes_alto_risco×0.25 + erros_ferteis×0.12
       - missoes_evitadas×0.15 - ciclos_modo_seguro×0.05
score = min(1.0, max(0.0, score))
```

---

## 5. Shared / Infraestrutura Compartilhada

### `shared/world_bridge.py`
Emissor de eventos HTTP fire-and-forget para o world-server.

- `MUNDO_ATIVO = os.getenv("MUNDO_VISUAL_ATIVO", "true").lower() == "true"`
- HTTP POST para `WORLD_HTTP_URL/evento` com `asyncio.create_task` (não bloqueia)
- Falhas silenciosas — nunca interrompe o agente
- Eventos semânticos: missao_iniciada, na_ativo, missao_completa, erro_fertil,
  modo_defensivo, sinapse, morte, reencarnacao

### `shared/arquiteto/neuro_generator.py`
- Recebe DNA dict → gera estrutura completa de diretório via Jinja2
- 8 templates: `api.py.jinja2`, `na1_cpf.py.jinja2` ... `na7_primitivo.py.jinja2`
- Seleciona modelo por `qi_nivel` (alto → sonnet, médio → haiku, baixo → mistral)

### `shared/obsidian/na5_base.py`
- VECTOR_SIZE=4096, EMBED_MODEL="mistral:7b" via Ollama
- Cria coleção Qdrant `akashico_{nome}` se não existir
- `retrieve(query, top_k=3, score_threshold=0.4)` → busca semântica
- `persist()` → Qdrant upsert + ObsidianWriter.registrar_missao + contribuir_egregor

### `shared/obsidian/obsidian_writer.py`
Vault structure:
```
/vault/agentes/{nome}/(dna_snapshot.md, akashico.md, encarnacoes.md, sinapses.md)
/vault/egregor/(index.md, contribuicoes/{nome}.md, erros_ferteis/{id}.md)
/vault/cronologia/{ano}/{mm}/{yyyy-mm-dd}.md
/vault/00_DASHBOARD.md  (Dataview queries)
```

---

## 6. Tools

### `tools/provider_manager.py`
Providers: bb-claude (Blackbox), bb-free (DeepSeek gratuito), native (Anthropic),
openrouter-claude, openrouter-gpt4.
CLI: `python tools/provider_manager.py set bb-claude`

### `tools/claude-switch.bat`
Menu interativo Windows para troca de provider LLM do Claude Code.

### `tools/generate_founder_key.py`
Gera `NEXUS_FOUNDER_KEY` (prefixo `nexus_` + 32 chars alfanuméricos).

---

## 7. World (Minecraft + Dashboard)

### Portas
| Serviço | Porta | Descrição |
|---------|-------|-----------|
| world-server HTTP | 8200 | POST /evento, GET /health, GET /status |
| world-server WS | 8201 | Broadcast de eventos em tempo real |
| Prismarine Viewer | 8202 | Viewer 3D (cosmético, bug de terreno) |
| Dashboard | 8203 | **Interface principal** — mapa SVG + missões |
| Minecraft | 25565 | Paper 1.20.1, 10 bots mineflayer |

### Posições dos bots (y=-59)
- cosmologia: x=0, z=0
- gryffindor: x=0, z=-40 | slytherin: x=0, z=40
- ravenclaw: x=40, z=0 | hufflepuff: x=-40, z=0

---

## 8. Gaps e Próximos Passos

### P0 — Bloqueantes (Fase 2 → 3)

1. **Zelador reporta litellm e n8n como down** — adicionar
   `SERVICE_HEADERS["litellm"] = {"Authorization": f"Bearer {NEXUS_FOUNDER_KEY}"}` em `zelador/api.py`

2. **Langfuse sem projeto configurado** — acessar `http://localhost:3000`,
   criar org "nexus-construct" + projeto "nexus". Keys já no .env.

### P1 — Importantes

3. **Validar modelos Ollama** — `ollama list` → confirmar mistral:7b, deepseek-coder:6.7b,
   qwen2.5:7b, phi3:mini, nomic-embed-text

4. **Missão end-to-end** — story → verificar Langfuse trace + Obsidian nota + world event

5. **Obsidian MCP** — instalar plugin `obsidian-claude-code-mcp`, portas 22361/22360

### P2 — Melhorias

6. **Vigia de Tokens** — Task Scheduler com `provider_manager.py` para alternância automática

7. **Egregor ativo (Fase 3)** — coleção `egregor` no Qdrant + contribuições automáticas pós-missão

### Recomendações

- Dashboard (8203) > Prismarine (8202) para monitoramento
- Arquiteto pode gerar novos agentes agora (volume + templates prontos)
- Não reconstruir containers sem motivo — estáveis há 17+ horas
