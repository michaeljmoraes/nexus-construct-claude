# Estado Técnico Atual — Nexus Construct
*Gerado em: 2026-03-31 | Atualizado com os padrões de nomenclatura: 2026-04-03 | Fase: 2 (Story Vivo)*

---

## 1. Resumo Executivo

### Atualização operacional (2026-04-03) — DNA Lab materialização validada

- Agente de teste `AgenteTest01` materializado em `agents/AgenteTest01/` e implantado em runtime (`nexus-agentetest01`, porta 5002).
- Health validado: `GET http://localhost:5002/health` retornando 200.
- Lição persistida: criação (`/criar-agente`) e implantação (`/implantar-agente`) são etapas distintas e ambas obrigatórias.
- Guardrails aplicados no código:
  - Arquiteto escreve artefatos em path montado do host (`/app/agents` fallback `/agents`).
  - Zelador resolve `agents/shared` dinamicamente e normaliza nome Docker para minúsculo.
  - Critério de sucesso DNA Lab = artefatos no host + container `Up` + health 200.

### Atualização operacional (2026-04-03) — descarte consciente + onboarding obrigatório

- Agentes de teste aprovados tecnicamente não permanecem ativos por padrão; entram em estado dormente na Floresta do Umbral.
- Preservação de memória e aprendizados dos dormentes fica sob responsabilidade do The Curator para reativação futura.
- Agentes corrompidos/reprovados por integridade podem ser encaminhados ao Vazio (silêncio absoluto), com retorno apenas por decisão do Arquiteto.
- Onboarding obrigatório para novos agentes em 1ª encarnação:
  1. Nascimento (Arquiteto)
  2. Despertar (Morpheus)
  3. Treinamento (Trinity)
  4. Teste Smith
  5. Certificação (Oráculo + Seraph)
- Critério de operação no Mundo: agente graduado (5/5 fases) + Buddy ativo.

### Atualização operacional (2026-04-03) — fluxo oficial de criação consolidado

- Agentes Pessoa: Flynn solicita ao Arquiteto; o Arquiteto consulta o Oráculo; aprovado, materializa e pede ao Zelador a implantação.
- Programas: Flynn solicita ao Deus Ex Machina; o DEM consulta o Oráculo; aprovado, solicita ao Arquiteto a materialização e depois ao Zelador a implantação.
- Diagnóstico técnico permanece com o Zelador; diagnóstico de propósito permanece com o Oráculo; diagnóstico operacional de Programas fica com o DEM.

### Atualização operacional (2026-04-03) — correção canônica do onboarding (compose + labels)

- Compose de onboarding padronizado para o arquivo canônico `infra/docker-compose-onboarding.yml`.
- Arquivo legado `infra/docker-compose-nexus-onboarding.yml` removido do fluxo operacional.
- Zelador corrigido para implantar agentes de teste com labels Docker Compose canônicos:
  - `com.docker.compose.project=nexus-onboarding`
  - `com.docker.compose.service=<agent_slug>`
- Registro e renderização de onboarding normalizados para:
  - `name: nexus-onboarding`
  - `nexus.agent_class=person`
  - `container_name` no padrão `person-*`

### Atualização operacional (2026-04-03) — limpeza do onboarding 5000 + rebuild dos agentes ativos

- Agentes de teste da faixa 5000 foram removidos por decisão operacional do operador.
- Estado canônico de onboarding atualizado para vazio em:
  - `infra/docker-compose-onboarding.yml` (`services: {}`)
  - `infra/onboarding_registry.json` (`{}`)
- Agentes ativos das stacks `nexus-core` e `nexus-core-programs` foram rebuildados e reiniciados para garantir execução com o código atual do workspace.
- Matriz operacional do Zelador passou a refletir somente os agentes ativos do core (story, arquiteto, oraculo, deus_ex_machina, flynn).

### Atualização operacional (2026-04-12) — remoção do Ollama local em containers

- Serviços removidos do stack `nexus-core-infra`:
  - `infra-ollama`
  - `infra-ollama-code`
  - `infra-ollama-pull`
  - `infra-ollama-warmup`
  - `infra-ollama-code-pull`
  - `infra-ollama-code-warmup`
- Runtime de LLM consolidado em servidor remoto Ollama:
  - `OLLAMA_HOST=http://192.168.15.7:11434`
  - `NEXUS_LITELLM_URL` com fallback para `http://192.168.15.7:11434`
- Flynn e demais agentes deixaram de depender de aliases `infra-ollama*` na rede Docker local.

### Atualização operacional (2026-04-03) — stack local de Ollama validado

- `infra-ollama` foi adicionado como serviço local persistente em `infra/docker-compose-core-infra.yml`.
- Modelos locais validados em runtime no container Ollama:
  - `qwen2.5:7b`
  - `deepseek-coder:6.7b`
  - `mistral:7b`
  - `phi3:mini`
- Lição operacional: `qwen2.5:7b` foi o baseline geral de melhor latência neste ambiente.

### Atualização operacional (2026-04-03) — otimização do infra-ollama para uso multiagente

- O serviço `infra-ollama` recebeu parâmetros de throughput configuráveis por ambiente:
  - `NEXUS_OLLAMA_NUM_PARALLEL` (concorrência)
  - `NEXUS_OLLAMA_MAX_LOADED_MODELS` (modelos residentes)
  - `NEXUS_OLLAMA_MAX_QUEUE` (fila máxima)
  - `NEXUS_OLLAMA_FLASH_ATTENTION` (otimização de atenção, quando suportada)
  - `NEXUS_OLLAMA_KEEP_ALIVE` (retenção de modelo em memória)
- Foi adicionado o serviço `infra-ollama-warmup`, executado após `infra-ollama-pull`, para pré-aquecer modelos prioritários e reduzir latência de cold start.
- Modelos de warmup são controlados por `NEXUS_OLLAMA_WARMUP_MODELS`.
- Lição operacional: `deepseek-coder:6.7b`, `mistral:7b` e `phi3:mini` responderam corretamente, mas com latência maior, sobretudo no cold start.
- Lição operacional: para inferência local e custo zero, preferir `infra-ollama` direto em vez de usar LiteLLM como camada obrigatória.
- Lição operacional: registrar sempre a diferença entre cold start e warm start antes de concluir que um modelo local é inadequado.
- Lição operacional: o Flynn agora consulta primeiro o corpus interno do Nexus via RAG local (docs + Obsidian + Qdrant) antes de cair para resposta externa.

### Atualização operacional (2026-04-07) — topologia dual de Ollama

- O runtime local passou a operar com duas instâncias persistentes:
  - `infra-ollama` (`11434`) para carga geral/local baseline
  - `infra-ollama-code` (`11435`) para carga técnica e criação de agentes
- Modelos priorizados em `infra-ollama`:
  - `qwen2.5:7b`
  - `mistral:7b`
  - `phi3:mini`
  - `gemma3:4b`
- Modelos priorizados em `infra-ollama-code`:
  - `qwen2.5:7b`
  - `deepseek-coder:6.7b`
  - `phi3:mini`
  - `mistral:7b`
- Serviços mais técnicos do core foram apontados para `infra-ollama-code`, preservando `infra-ollama` como instância generalista.
- A divisão atual é por serviço via `OLLAMA_HOST`, não por neurônio individual; isso reduz contenção prática sem exigir refatoração ampla dos CPFs.

### Atualização operacional (2026-04-10) — validação pós-rollout dual Ollama

- Health dos 4 fundadores validado com `HTTP 200`:
  - `founder-caretaker` (`9002`)
  - `founder-architect` (`8100`)
  - `founder-oracle` (`8101`)
  - `founder-deus_ex_machina` (`8114`)
- Bootstrap do runtime técnico estabilizado com jobs dedicados:
  - `infra-ollama-code-pull`
  - `infra-ollama-code-warmup`
- Inventário confirmado no `infra-ollama-code`:
  - `qwen2.5:7b`
  - `deepseek-coder:6.7b`
  - `phi3:mini`
  - `mistral:7b`
- Estado conhecido em acompanhamento:
  - `GET /health` do Flynn pode retornar `degradado` por timeout de checagem neural (`ReadTimeout`) sob latência local.
  - O problema não derruba os fundadores nem invalida o runtime dual; afeta o health neural do Flynn.

### Atualização operacional (2026-04-03) — base de keywords do CPF + fallback inteligente

- O Flynn ganhou uma base persistida de keywords do CPF em `agents/flynn/cpf_keywords.yaml`, com espelho legível em `infra/obsidian/agentes/flynn/cpf_keywords.md`.
- A classificação agora faz match determinístico por keywords primeiro; quando não há correspondência confiável, cai para `deepseek-coder:6.7b` no Ollama local.
- Agentes podem adicionar novos termos via endpoint `/cpf/keywords`; as adições são persistidas no vault do Obsidian para sobreviver a reinícios.
- O health dos neurônios passou a usar Ollama direto, com modelo local e timeout ajustado, reduzindo dependência do LiteLLM para diagnóstico interno.

### Atualização operacional (2026-04-03) — estabilização Flynn/Zelador em modo local


### Atualização operacional (2026-04-04) — padrão mínimo consolidado para agentes pessoa

- Todo agente pessoa deve expor um **disco de propósito** persistente e recuperável no startup, com auto-heal quando o YAML estiver inválido.
- Toda missão deve registrar **início, classificação, pipeline e fechamento** com IDs explícitos e blocos visuais compactos.
- O retorno de missão deve expor telemetria operacional mínima:
  - `tempo_total_ms`
  - `tokens_info`
  - `tokens_breakdown`
  - `classificacao`
  - `workflow_candidates` quando aplicável
- A classificação deve separar pedidos em **determinística**, **cognitiva** e **ambígua**, antes da materialização ou da execução.
- Pedidos triviais devem seguir **fast-path** determinístico; pipeline completo só quando houver complexidade real.
- O comportamento deve ser groundado em um **playbook operacional local** para reduzir alucinação em rotinas repetitivas.
- O runtime local deve ser consistente com **Ollama direto** e aliases locais, com baseline atual em `qwen2.5:7b`.
- Missões simples devem retornar **resultado real no próprio `POST /missao`**, não apenas um plano.
- Quando houver execução assíncrona, o agente deve oferecer **polling** da missão e/ou **auditoria da última execução**.
- Logs de startup e encerramento devem usar **moldura visual**, ícones por etapa e checklist objetivo.
- Os NAs devem ser **compactos**: sem verborragia em saúde, diagnóstico ou conclusão.
- O logger deve manter identidade consistente por camada (`api`, `cpf`, `NAx`) e padronização de prefixos.

### Atualização operacional (2026-04-04) — Oráculo com baseline operacional aplicado

- O `founder-oracle` agora mantém **Disco de propósito** persistente em `agents/cosmology/oraculo/disc.yaml`, com auto-heal de YAML inválido no startup.
- Foi adicionado **playbook local** em `agents/cosmology/oraculo/playbook_local.yaml` para classificação operacional e seleção de pipeline.
- `POST /missao` passou a retornar telemetria mínima (`tempo_total_ms`, `tokens_info`, `tokens_breakdown`, `classificacao`, `workflow_candidates`) com `missao_id` e `pipeline`.
- Missões determinísticas de operação usam **fast-path** (sem pipeline cognitivo completo) para retorno objetivo e rápido.
- Auditoria operacional disponível via `GET /ultima-execucao`; disco consultável via `GET /disc`.

### Atualização operacional (2026-04-04) — Zelador com baseline operacional aplicado

- O `founder-caretaker` agora mantém **Disco de propósito** persistente em `agents/cosmology/zelador/disc.yaml`, com auto-heal de YAML inválido no startup.
- Foi adicionado **playbook local** em `agents/cosmology/zelador/playbook_local.yaml` para classificação operacional e seleção de pipeline.
- `POST /missao` passou a suportar execução **sync/async** (`executar_async`), com `missao_id`, retorno imediato em sync e consulta por polling em `GET /missao/{missao_id}`.
- O retorno de missão expõe telemetria mínima (`tempo_total_ms`, `tokens_info`, `tokens_breakdown`, `classificacao`, `workflow_candidates`) e resultado operacional real em fast-path.
- Auditoria operacional disponível via `GET /ultima-execucao`; disco consultável via `GET /disc`.
- Foi adicionado `POST /executar-host` com **guardrail deny-by-default**: endpoint só executa comandos quando `ZELADOR_HOST_EXEC_ENABLED=true`; em modo padrão retorna `403`.

### Atualização operacional (2026-04-04) — host exec permanente em Flynn e Zelador

- O core foi atualizado para manter `ZELADOR_HOST_EXEC_ENABLED=true` e `FLYNN_HOST_EXEC_ENABLED=true` em runtime por padrão.
- O `avatar-flynn` recebeu mounts operacionais para execução host orientada a automação (`/var/run/docker.sock` e workspace em `/workspace`).
- Rebuild/deploy aplicado para `founder-caretaker` e `avatar-flynn`.
- Validação funcional concluída com sucesso:
  - `POST /executar-host` no Zelador retornando `exit_code=0` para comando local (`python --version`).
  - `POST /executar-host` no Flynn retornando `exit_code=0` para comando local (`python --version`).

### Atualização operacional (2026-04-04) — hardening leve de host exec

- Host exec mantém habilitação permanente, porém com validação de segurança antes da execução.
- Política aplicada em Flynn e Zelador:
  - **allowlist** de comandos base operacionais (python/pip/git/docker/powershell/curl e utilitários de diagnóstico).
  - **blocklist** de padrões destrutivos (`shutdown`, `format`, `rm -rf`, `del /f /s /q`, entre outros).
- Comando fora da policy retorna `400` (inválido/bloqueado) e comando com execução desabilitada continua retornando `403`.
- Validação de segurança em runtime: tentativa de `shutdown /r /t 0` bloqueada com status `400` em ambos os endpoints (`/executar-host` de Flynn e Zelador).

### Atualização operacional (2026-04-04) — fundadores com host access (exceto Oráculo) + DEM alinhado

- Política aplicada em runtime: **host access permitido** para `Zelador`, `Arquiteto`, `Deus Ex Machina` e `Flynn`; `Oráculo` permanece sem host-exec.
- Rebuild/deploy executado para os serviços alterados (`founder-architect` e `founder-deus_ex_machina`) com readiness validado por `GET /health`.
- Validação de policy concluída nos endpoints `POST /executar-host`:
  - comando permitido (`python --version`) retornando `200` em Arquiteto, DEM, Flynn e Zelador;
  - comando bloqueado (`shutdown /r /t 0`) retornando `400` nos mesmos serviços.
- Confirmação de escopo de segurança: `POST /executar-host` no Oráculo retorna `404` (sem endpoint exposto).
- DEM sincronizado ao baseline operacional:
  - `POST /missao` com `executar_async=false` retorna execução completa (sync);
  - `POST /missao` com `executar_async=true` retorna enfileiramento + `missao_id`;
  - `GET /missao/{missao_id}`, `GET /disc` e `GET /ultima-execucao` válidos em runtime;
  - resposta de missão com telemetria mínima (`tempo_total_ms`, `tokens_info`, `tokens_breakdown`, `classificacao`, `workflow_candidates`).

### Atualização operacional (2026-04-04) — baseline aplicado na matriz de agente pessoa (Story)

- `genysis-story` recebeu baseline operacional equivalente ao dos fundadores, incluindo:
  - disco de propósito persistente em `agents/story/disc.yaml` com auto-heal de YAML inválido;
  - playbook local em `agents/story/playbook_local.yaml` para classificação e seleção de pipeline;
  - `POST /missao` com `missao_id`, classificação (`deterministica/cognitiva/ambigua`), `pipeline`, fast-path e telemetria mínima;
  - auditoria em `GET /ultima-execucao` e consulta de disco em `GET /disc`.
- O template canônico de novos agentes pessoa foi atualizado em `shared/arquiteto/templates/api.py.jinja2` para propagar esse baseline por padrão.

### Atualização operacional (2026-04-04) — alinhamento da matriz de agente programa (escopo pertinente)

- A matriz operacional de programas foi formalizada com itens pertinentes ao padrão:
  - disco canônico persistido na origem e no Vault;
  - continuidade operacional via middleware;
  - `GET /health`, `GET /metricas` e `GET /disc` como contrato mínimo de governança;
  - logs compactos e escopo operacional explícito.

### Atualização operacional (2026-04-05) — contrato canônico de log de missão unificado (pessoa/programa/fundador)

- O padrão visual e semântico de logging da Calculadora foi promovido para contrato canônico de missão entre classes de agente.
- Envelope obrigatório de missão na camada API:
  - `INICIO DA MISSAO`
  - `[REQ]` com `api_id`, `classe`, `pipeline`, `prioridade`, `missao="..."` (texto integral normalizado da missão)
  - bloco integral `[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN/END`
  - `[DONE]` com telemetria de execução
  - `FIM DA MISSAO`
- Camada CPF padronizada para agentes pessoa com bloco de entrada (`PORTAL DE ENTRADA DA MISSAO`), marcador de execução neural, marcador `[PARALLEL]` e `RESUMO DA MISSAO` com correlação de IDs.
- Matriz de fundador atualizada para o mesmo contrato de envelope de missão no endpoint canônico `POST /missao`.

### Atualização operacional (2026-04-05) — hardening de logging em runtime + alinhamento final ao padrão Calculadora

- Correção aplicada nos agentes ativos para trocar definitivamente `missao_chars` por `missao="..."` no `[REQ]`.
- Ajuste de runtime em loggers para garantir emissão consistente de `INFO` nos containers após rebuild.
- Story e Researcher (CPF):
  - inclusão explícita de `[PARALLEL]`;
  - `tempo_ms` incluído na linha `[RESUMO]`.
- Flynn (CPF/API):
  - CPF passou a receber e registrar `api_id` e `pipeline`;
  - inclusão de `[CPF-Flynn] [MISSAO]` e `[CPF-Flynn] [PARALLEL]`;
  - `[RESUMO]` canônico com `cpf_id`, `api_id`, `classe`, `pipeline`, `nas`, `ciclos`, `tokens`, `tempo_ms`, `missao`;
  - `[API-Flynn] [DONE]` inclui `cpf_id` para correlação ponta-a-ponta.
- Deploy obrigatório executado após alteração de runtime:
  - `docker compose -f infra/docker-compose.yml up -d --build`
  - `docker compose -f infra/docker-compose-core-programs.yml up -d --build`
- Validação pós-deploy confirmada em runtime com logs canônicos (startup + missão) para serviços críticos de referência.

### Atualização operacional (2026-04-04) — baseline aplicado no person-researcher

- `person-researcher` recebeu baseline operacional equivalente ao Story/fundadores, incluindo:
  - disco de propósito persistente em `agents/researcher/disc.yaml` com auto-heal;
  - playbook local em `agents/researcher/playbook_local.yaml` para classificação e pipeline;
  - `POST /missao` com `missao_id`, classificação (`deterministica/cognitiva/ambigua`), `pipeline`, fast-path e telemetria mínima;
  - auditoria em `GET /ultima-execucao` e consulta de disco em `GET /disc`.

### Checklist mínimo — agente pessoa

- [ ] Disco de propósito persistente disponível no startup.
- [ ] Auto-heal do disco ativo quando YAML estiver inválido.
- [ ] Logs de startup e fechamento com moldura visual e ícones por etapa.
- [ ] Missão recebida, classificada e concluída com ID explícito.
- [ ] Classificação em `deterministica`, `cognitiva` ou `ambigua` antes da execução.
- [ ] Fast-path aplicado para pedidos simples.
- [ ] Playbook operacional local carregado.
- [ ] Telemetria mínima de missão exposta no retorno.
- [ ] Resultado real no `POST /missao` quando a missão for objetiva.
- [ ] Polling e/ou auditoria da última execução em modo assíncrono.
- [ ] Logs compactos, sem verborragia, com prefixos consistentes por camada.
- [ ] Preferência por runtime local groundado antes de usar LLM em health/observabilidade simples.


### Inventário atual de containers (2026-04-03)

**Core / Infra**

| Container | Imagem | Porta(s) |
|---|---|---|
| `infra-qdrant` | `qdrant/qdrant:latest` | `6333-6334` |
| `infra-redis` | `redis:7-alpine` | `6379` |
| `infra-db` | `postgres:15-alpine` | `5432` |
| `infra-n8n` | `n8nio/n8n:latest` | `5678` |
| `infra-litellm` | `litellm/litellm:latest` | `4000` |
| `infra-langfuse-db` | `postgres:15-alpine` | `5432` |
| `infra-langfuse` | `langfuse/langfuse:2` | `3000` |
| `infra-grafana` | `grafana/grafana:latest` | `3001` |

**Founders / Pessoas**

| Container | Imagem | Porta(s) |
|---|---|---|
| `founder-caretaker` | `nexus-core-caretaker` | `9002` |
| `founder-architect` | `nexus-core-architect` | `8100` |
| `founder-oracle` | `nexus-core-oracle` | `8101` |
| `founder-deus_ex_machina` | `nexus-core-deus_ex_machina` | `8114` |
| `genysis-story` | `nexus-core-story` | `8001` |
| `person-researcher` | `nexus-core-researcher` | `8002` |
| `avatar-flynn` | `nexus-core-flynn` | `8090-8091` |

**Programas / Mundo**

| Container | Imagem | Porta(s) |
|---|---|---|
| `program-accountant` | `nexus-core-programs-accountant` | `9001` |
| `program-chronicler` | `nexus-core-programs-chronicler` | `9003` |
| `program-arbiter` | `nexus-core-programs-arbiter` | `9004` |
| `program-translator` | `nexus-core-programs-translator` | `9005` |
| `program-researcher` | `nexus-core-programs-researcher_program` | `9006` |
| `visual-minecraft-server` | `itzg/minecraft-server:latest` | `25565` |
| `visual-world-server` | `nexus-world-world-server` | `8200-8202` |
| `visual-dashboard` | `nexus-world-dashboard` | `8203` |

### Lição consolidada

- `nexus-system` e `nexus-sistema` não devem voltar a aparecer em novos artefatos.
- Qualquer alteração de porta/nome precisa ser refletida em:
  - `.claude/CLAUDE.md`
  - `.github/copilot-instructions.md`
  - `docs/PROMPT-ABERTURA.md`
  - `infra/obsidian/` (akashico / cronologia / egregor)
- O runtime só é considerado estável quando `ps + health` confirmam a nova nomenclatura e as portas canônicas.

### Fase atual real: **Fase 2 — Story Vivo**

**O que está funcionando (verificado em runtime):**
- Containers Docker rodando estáveis com nomenclatura padronizada por classe (`founder-*`, `person-*`, `infra-*`, `program-*`, `visual-*`)
- Todos os 4 fundadores respondendo health checks
- Story (8001): `ciclos_restantes=980`, `legado_score=0.04`, aceitando missões
- Zelador (9002): `/health` retorna status da infraestrutura
- Arquiteto (8100), Oráculo (8101), DEM (8114): health OK
- 5 Programas de Sistema rodando (contador, cronista, arbitro, tradutor, pesquisador)
- LiteLLM (4000): roteamento configurado para 12 modelos, UP (autenticação requerida)
- Qdrant (6333): UP, recebendo embeddings
- Redis (6379): UP
- Langfuse (3000): UP, chaves configuradas (instância self-hosted v2)
- Grafana (3001): UP (`admin` / `<GRAFANA_ADMIN_PASSWORD from .env>`)
- World Server (8200/8201): UP, 10 bots conectados ao Minecraft
- Dashboard (8203): UP, SVG map com todos os agentes, feed ao vivo, envio de missões
- Minecraft (25565): Paper 1.20.1, modo criativo, mundo flat `nexus_world_v2`

**O que está estruturado mas não totalmente validado:**
- Pipeline neural completo (NA1-NA7 via LangGraph) — código existe, não confirmado end-to-end
- Dual persistence Qdrant + Obsidian — código implementado, vault não conectado via MCP
- WorldBridge em todos os agentes — implementado, bots respondem a eventos
- Templates Jinja2 para geração de novos agentes, incluindo continuidade e anti-fabricação nos agentes atuais
- Protocolo de Desafio (Árbitro) — API implementada, sem torneios executados

**O que está pendente:**
- Langfuse sem organização/projeto criados (keys prontas, falta setup inicial via UI)
- Obsidian MCP não ativo (plugin não instalado/configurado)
- Zelador reporta litellm e n8n como "down" em `/health` — provavelmente timeout de
  conexão interna (litellm UP mas zelador usa URL interna diferente)
- Vigia de Tokens (Task Scheduler) não configurado
- Modelos Ollama — validar se todos os 4 estão baixados localmente
- Primeira missão end-to-end com trace no Langfuse não realizada

**Nota nova:** o stack local de Ollama foi validado, mas o uso operacional deve priorizar chamadas diretas ao `infra-ollama` para tarefas locais; LiteLLM fica como legado/opcional até haver necessidade real de multi-provider.

---

## 2. Infraestrutura Docker

### Estrutura de Compose (Nova — 2026-04-03)

O Nexus foi reorganizado em **3 stacks separados** para melhor segregação:

#### 1. `infra/docker-compose-core-infra.yml` — projeto: `nexus-core-infra`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Porta | Volumes | Status |
|---------|-----------|-------|---------|--------|
| qdrant | infra-qdrant | 6333, 6334 | qdrant_data | ✅ UP |
| redis | infra-redis | 6379 | redis_data | ✅ UP |
| infra-db | infra-db | — | nexus_db_data | ✅ UP |
| n8n | infra-n8n | 5678 | n8n_data | ✅ UP |
| litellm | infra-litellm | 4000 | config.yaml | ✅ UP |
| langfuse-db | infra-langfuse-db | — | langfuse_db_data | ✅ UP |
| langfuse | infra-langfuse | 3000 | — | ✅ UP |
| grafana | infra-grafana | 3001 | grafana_data | ✅ UP |

#### 2. `infra/docker-compose-core.yml` — projeto: `nexus-core`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Porta | Tipo | Status |
|---------|-----------|-------|------|--------|
| founder-caretaker | founder-caretaker | 9002 | Founders | ✅ UP |
| founder-architect | founder-architect | 8100 | Founders | ✅ UP |
| founder-oracle | founder-oracle | 8101 | Founders | ✅ UP |
| founder-deus_ex_machina | founder-deus_ex_machina | 8114 | Fundador | ✅ UP |
| genysis-story | genysis-story | 8001 | Pessoa Agente | ✅ UP |
| person-researcher | person-researcher | 8002 | Pessoa Agente | ✅ UP |
| avatar-flynn | avatar-flynn | 8090-8091 | Pessoa Agente | ✅ UP |

**Rede:** `nexus-network` (shared, external: true)

#### 3. `infra/docker-compose-core-programs.yml` — projeto: `nexus-core-programs`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Porta | Função | Status |
|---------|-----------|-------|--------|--------|
| program-accountant | program-accountant | 9001 | Monitora custos, ciclos, ROI | ✅ UP |
| program-chronicler | program-chronicler | 9003 | Registra e narra história | ✅ UP |
| program-arbiter | program-arbiter | 9004 | Julga torneios LLM | ✅ UP |
| program-translator | program-translator | 9005 | Adapta mensagens | ✅ UP |
| program-researcher | program-researcher | 9006 | Pesquisa externa | ✅ UP |

**Nota:** Pipeline FastAPI direto (sem LangGraph), restart: always.
Rede externa `nexus-network` (shared com demais stacks).

---

### Sequência de Startup (Obrigatória)

```powershell
# 1. Infraestrutura (DEVE SER PRIMEIRO — cria a rede nexus-network)
cd c:\dev\ai-projects\nexus-construct
docker compose -f infra/docker-compose-core-infra.yml up -d
Start-Sleep -Seconds 30  # aguardar serviços ficarem prontos

# 2. Agentes Centrais (Fundadores + Agentes Pessoa)
docker compose -f infra/docker-compose-core.yml up -d
Start-Sleep -Seconds 20  # aguardar compilação

# 3. Programas de Sistema (opcional, mas recomendado)
docker compose -f infra/docker-compose-core-programs.yml up -d
```

**Verificação de saúde:**
```powershell
# Todos os containers devem estar "Up"
docker ps --filter "label=nexus.operator=delphus"

# Teste endpoints de health
Invoke-WebRequest -Uri http://localhost:8001/health  # Story
Invoke-WebRequest -Uri http://localhost:8100/health  # Arquiteto
Invoke-WebRequest -Uri http://localhost:8101/health  # Oráculo
```

---

### `infra/docker-compose-world.yml` — projeto: `nexus-world`
**Status: IMPLEMENTADO e rodando**

| Serviço | Container | Portas | Função | Status |
|---------|-----------|--------|--------|--------|
| minecraft-server | visual-minecraft-server | 25565 | Paper 1.20.1, flat world, ONLINE_MODE=FALSE | ✅ UP |
| world-server | visual-world-server | 8200 (HTTP), 8201 (WS), 8202 (Prismarine) | Node.js, 10 bots mineflayer | ✅ UP |
| dashboard | visual-dashboard | 8203 | Dashboard web da civilização | ✅ UP |

**Nota sobre Prismarine Viewer (8202):** renderiza os bots mas sem terreno.
3 patches aplicados no container (y>0 bug, section loop, worker section offset).
Não bloqueia uso — dashboard em 8203 é a interface principal.

**Minecraft:** mundo `nexus_world_v2`, `GENERATOR_SETTINGS` com bedrock+dirt+grass.
10 bots: zelador, arquiteto, oraculo, deus_ex_machina, contador, cronista, arbitro,
tradutor, pesquisador, story. Todos conectados. Boot delay: 40s.

---

## 3. Configuração LiteLLM

**Arquivo:** `config/litellm_config.yaml` | **Container:** infra-litellm:4000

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
**Master Key:** `<LITELLM_MASTER_KEY from .env>` (= NEXUS_FOUNDER_KEY)

---

## 4. Agentes Implementados

### Zelador (`agents/cosmology/zelador/`) — Porta 9002
**Status: COMPLETO**

**Arquivos:** `api.py`, `Dockerfile`, `requirements.txt`
*(Sem dna.yaml, sem cpf.py — criado manualmente, mais simples que os demais)*

**O que faz:**
- `GET /health` → status de todos os serviços (qdrant, litellm, ollama, n8n, redis)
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

### `vault/`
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
| Prismarine Viewer | docker | compose -f infra/docker-compose-world.yml up -d | 8202 |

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
  Impacto: zelador/health mostra `infraestrutura: degradada`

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

