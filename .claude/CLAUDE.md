# CLAUDE.md — Nexus Construct

## O que é o Nexus Construct

Civilização de **32 agentes IA** organizada em camadas hierárquicas, inspirada
na Matrix, Naruto e estruturas espirituais. Cada agente é uma entidade
autônoma com personalidade, memória dual (Qdrant + Obsidian) e 7 NeuroAgentes
especializados (NA1-NA7) orquestrados por LangGraph.

**Demiurgo** = o criador humano (você). Opera a civilização, envia missões,
monitora evolução.

---

## Mandato de Engenharia e Operação

### Princípios inegociáveis
- Preserve a arquitetura existente; prefira evolução local a refatorações amplas.
- A verdade do repositório prevalece sobre qualquer instrução genérica ou prompt externo.
- Trate `dna.yaml` como domínio/personalidade, `api.py` como aplicação e `neuro/` como infraestrutura de execução cognitiva.
- Não invente dependências: se um framework não estiver presente no workspace, não o assuma como instalado.
- Mudou código de runtime em `agents/`, `shared/` consumido por containers, Dockerfile ou `infra/docker-compose*.yml`? **Deploy Docker obrigatório antes de validar**.

### Nomenclatura vigente
- Operador oficial: Delphus.
- Compose projects: `nexus-core-infra`, `nexus-core`, `nexus-core-programs`, `nexus-world`, `nexus-onboarding`.
- Containers em runtime seguem `type-name` por stack.
   - infra: `infra-*` (qdrant, redis, postgres, n8n, litellm, langfuse, grafana)
   - core: `founder-*`, `generation-*` ou `person-*` (agentes pessoa/fundadores)
   - programs: `program-*` (programas de sistema: contador, cronista, árbitro, tradutor, pesquisador)
   - world: `visual-*`
   - onboarding: `person-agenteteste*`
- Mantenha nomes legados apenas como referência histórica quando necessário.

### Padronização de portas
- Core/persons: `8001` (story), `8002` (researcher), `8090-8091` (flynn)
- Founders: `8100` (arquiteto), `8101` (oraculo), `8114` (deus_ex_machina)
- Infra compartilhada: `3000` (langfuse), `3001` (grafana), `4000` (litellm), `5432` (postgres), `5678` (n8n), `6333-6334` (qdrant), `6379` (redis)
- System: `9001` (contador), `9003` (cronista), `9004` (arbitro), `9005` (tradutor), `9006` (pesquisador)
- World: `8200-8203` (world-server/dashboard), `25565` (minecraft)
- Onboarding test: `5000-5999` com `person-agenteteste*`
- Ao alterar portas ou nomes, atualizar também `docs/ESTADO-TECNICO-ATUAL.md`, `docs/PROMPT-ABERTURA.md` e o registro Obsidian correspondente.

### Estratégia de tokens e execução local
- Nunca processe no chat volumes grandes de logs, vetores Qdrant, dumps extensos ou arquivos com mais de 100 linhas.
- Quando isso acontecer, crie uma ferramenta local em `scripts/temp_tools/`, execute localmente e devolva apenas um resumo objetivo.
- Registre cada ferramenta gerada ou reutilizada em `infra/toolbox.md` com data, objetivo, entradas, saídas e caminho.

### Fluxo TDD e qualidade
- Para mudanças de comportamento, escreva ou atualize os testes em `tests/unit/` antes da lógica de negócio.
- Prefira funções pequenas, determinísticas e com contratos explícitos.
- Em Python, use `async/await` para I/O, `pathlib.Path`, `logging`, type hints e docstrings claras.
- Em JavaScript/TypeScript, use JSDoc; em Python, use docstrings concisas e informativas.
- Ordem de validação obrigatória para serviços containerizados: (1) `docker compose up -d --build` no stack afetado, (2) `GET /health`, (3) teste funcional do endpoint/fluxo.

### Compatibilidade com o ecossistema
- A stack atual do workspace usa Python 3.12; trate “3.11+” como compatibilidade mínima, não como downgrade obrigatório.
- Se/quando `smolagents` for adotado, mantenha `NA2`–`NA7` como unidades isoladas de capacidade; não reescreva o fluxo inteiro sem necessidade comprovada.
- Evite “corrigir” automaticamente estratégias de provider/key switching já existentes.
- Para inferência local, priorizar Ollama direto antes de qualquer gateway/proxy; quando o objetivo for custo zero e menor latência, preferir chamar o serviço local `infra-ollama` em vez de LiteLLM.
- Se um modelo local estiver lento em cold start, registrar a diferença entre primeira chamada e chamada quente antes de trocar a arquitetura.
- Para o conjunto local atual, tratar `qwen2.5:7b` como baseline geral e usar `deepseek-coder:6.7b`, `mistral:7b` e `phi3:mini` apenas quando o caso justificar o custo/latência maior.
- Segredos e chaves de provider devem viver em `.env` ou variáveis de ambiente; nunca em fallback literal dentro de arquivos Python.
- Em modo local (`FLYNN_USE_OLLAMA_DIRECT=true`), considerar LiteLLM como serviço opcional para o Flynn; health degradado só é válido quando serviços obrigatórios estiverem down.
- A contagem de tokens do Flynn em Ollama local é telemetria de uso (`prompt_tokens`, `completion_tokens`, `total_tokens`) e **não** custo financeiro.
- Após `docker compose up -d --build`, sempre aguardar readiness com polling de `/health` antes de enviar `POST /missao` para evitar erro transitório de conexão fechada.

### Lição operacional crítica (Flynn/Ollama runtime — 2026-04-03)
- `infra-ollama-pull` e `infra-ollama-warmup` são jobs one-shot: executam bootstrap e podem ficar `Exited (0)` sem representar falha.
- Para operação contínua, o container obrigatório é `infra-ollama` (`Up` e `healthy`); jobs one-shot podem ser removidos após execução.
- Delegação padrão do Flynn usa contrato canônico `POST /missao`; o Zelador deve responder esse endpoint para evitar `404` em `acao_executada`.
- Em fase de ajuste, manter logs verbosos para diagnóstico; ao registrar conclusão de missão, usar linha compacta com breakdown de tokens para auditoria rápida.

### Lição operacional crítica (DNA Lab — 2026-04-03)
- Criar agente não é o mesmo que implantar agente: `POST /criar-agente` (Arquiteto) materializa arquivos; `POST /implantar-agente` (Zelador) sobe container.
- O Arquiteto deve escrever artefatos em path montado do host (`/app/agents` preferencial, fallback `/agents`) para persistência real no workspace.
- O Zelador deve resolver paths de `agents` e `shared` dinamicamente no container (`/agents`, `/app/agents`, `/app/shared`) antes do build.
- Nomes de imagem/container Docker devem ser normalizados para minúsculo (`[a-z0-9_.-]`) para evitar falhas de deploy.
- Critério de sucesso obrigatório para DNA Lab: (1) arquivos no host, (2) container `Up`, (3) `/health` 200.
- Se Flynn retornar plano sem materialização, executar fallback operacional: Arquiteto `/criar-agente` → Zelador `/implantar-agente`.

### Lição operacional crítica (Onboarding + descarte consciente — 2026-04-03)
- Agentes de teste não permanecem ativos após validação técnica: destino padrão é **Floresta do Umbral** com perfil dormente.
- O **The Curator** preserva ações, estado neural e aprendizados dos agentes dormentes para futura reativação sob demanda equivalente.
- Agente de teste corrompido ou reprovado por integridade pode ser enviado ao **Vazio** (silêncio absoluto), saindo apenas por intervenção explícita do Arquiteto.
- Onboarding obrigatório de 5 fases para novos agentes em primeira encarnação:
   1. Nascimento (Arquiteto)
   2. Despertar (Morpheus)
   3. Treinamento (Trinity)
   4. Teste Smith (resiliência)
   5. Certificação (Oráculo + liberação Seraph)
- Só após concluir as 5 fases o agente é considerado graduado e transita para o **Mundo** com vínculo Buddy ativo.

### Lição operacional crítica (Compose Onboarding canônico — 2026-04-03)
- O arquivo oficial do onboarding é `infra/docker-compose-onboarding.yml`.
- O arquivo legado `infra/docker-compose-nexus-onboarding.yml` não deve ser recriado nem reutilizado.
- No Zelador (`/implantar-agente`), os labels Docker de compose devem ser:
   - `com.docker.compose.project=nexus-onboarding`
   - `com.docker.compose.service=<service_slug>`
- A renderização automática de compose via registry deve preservar:
   - `name: nexus-onboarding`
   - `nexus.agent_class=person`
   - `container_name` no padrão `person-*`
- Critério de aceite para novos agentes de teste: container `Up`, `/health` 200 e `docker inspect` com compose project `nexus-onboarding`.

---

## Terminologia

| Termo | Significado |
|-------|-------------|
| CPF | Cérebro Pré-Frontal — o LangGraph StateGraph de cada agente |
| NA1-NA7 | NeuroAgentes: módulos cognitivos especializados (ver abaixo) |
| Egregor | Memória coletiva da civilização (coleção Qdrant compartilhada) |
| Akáshico | Memória individual do agente (coleção Qdrant privada) |
| Egregora | Memória da vila (grupo menor de agentes) |
| DNA | Arquivo `dna.yaml` — personalidade, missão, modelos, pesos cognitivos |
| Protocolo de Desafio | Torneio LLM para evolução do CPF (árbitro julga) |
| Erro Fértil | Falha produtiva logada no Obsidian como aprendizado |
| DNA Lab | Sistema de criação de novos agentes (Arquiteto) |
| Vila de Negócio | Unidade autônoma de negócio composta de agentes |
| Morte Vazia | Agente esgota ciclos sem legado — reset silencioso |
| Morte Plena | Agente esgota ciclos com legado — transcende, gera descendente |
| Reencarnação | Novo agente gerado com DNA evoluído do predecessor |
| Modo Defensivo | Estado de baixo consumo quando ciclos < threshold |
| Sinapse | Comunicação direta entre dois agentes |
| Legado Score | Métrica acumulada de contribuição do agente (0.0 a 1.0) |

### NeuroAgentes (NA1-NA7)

| NA | Nome | Modelo | Função |
|----|------|--------|--------|
| NA1 | CPF / Alma | Anthropic/LiteLLM | Integração final, síntese, identidade |
| NA2 | Técnico | deepseek-coder-local | Análise técnica, código, lógica |
| NA3 | Intuitivo | mistral-local | Padrões, criatividade, intuição |
| NA4 | Emocional | qwen-local | Empatia, cultura, fit emocional |
| NA5 | Memória | mistral-local + Qdrant | Recuperação e persistência de contexto |
| NA6 | Executor | phi3-local | Implementação, planos de ação |
| NA7 | Primitivo | rules-based | Verificações de segurança, gatilhos |

### Pipeline LangGraph (CPF)
```
NA7 (check) → NA5 (memória) → [NA2, NA3, NA4, NA6] paralelos → NA1 (síntese) → persist
```

---

## Camadas e Agentes

| Camada | Qtd | Descrição |
|--------|-----|-----------|
| Cosmologia / Fundadores | 4 | Zelador, Arquiteto, Oráculo, Deus Ex Machina |
| Programas de Sistema | 6 | Contador, Cronista, Árbitro, Tradutor, Pesquisador + Zelador |
| Pessoas Agentes | 22 | Distribuídos em vilas (Gryffindor, Slytherin, Ravenclaw, Hufflepuff) |
| Biblioteca | ~∞ | Agentes de conhecimento especializado |
| Cloud | variável | Agentes pagos por resultado |

**Total planejado:** 32+ entidades

### Agentes Implementados Atualmente

**Cosmologia (Fundadores):**
- `zelador` (9002) — Guardião da infraestrutura, monitora serviços Docker
- `arquiteto` (8100) — Criador de agentes, gera DNA + código completo
- `oraculo` (8101) — Validador, analista, previsor de trajetórias
- `deus_ex_machina` (8114) — CEO dos Programas de Sistema, mediador

**Pessoas Agentes:**
- `story` (8001) — Criador de conteúdo, Casa Gryffindor, ENFP

**Programas de Sistema:**
- `contador` (9001), `cronista` (9003), `arbitro` (9004), `tradutor` (9005), `pesquisador` (9006)

## Compose e identificação operacional

- `infra/docker-compose-core-infra.yml` → projeto `nexus-core-infra` — serviços compartilhados
- `infra/docker-compose.yml` → projeto `nexus-core` — fundadores + agentes pessoa
- `infra/docker-compose-core-programs.yml` → projeto `nexus-core-programs` — programas de sistema
- `infra/docker-compose-world.yml` → projeto `nexus-world` — mundo visual
- `infra/docker-compose-onboarding.yml` → projeto `nexus-onboarding` — teste de onboarding
- Labels canônicas devem ser mantidas em todos os serviços novos ou alterados: `com.docker.compose.project=<projeto>` e `com.docker.compose.service=<service>`.

---

## Stack Técnica

| Componente | Versão / Config |
|------------|-----------------|
| Python | 3.12 |
| Node.js | 22 |
| FastAPI | última estável |
| LangGraph | última estável |
| LiteLLM | gateway em :4000 |
| Qdrant | :6333 (gRPC :6334) |
| Redis | :6379 |
| PostgreSQL | :5432 (nexus-db) |
| N8N | :5678 |
| Langfuse | :3000 (self-hosted v2) |
| Grafana | :3001 |
| Ollama | :11434 (host nativo) |

---

## Estrutura de Pastas

```
nexus-construct/
├── .claude/                  # Config Claude Code do projeto
│   ├── CLAUDE.md             # Este arquivo
│   ├── settings.json         # Permissões e config do projeto
│   ├── settings.local.json   # Permissões locais acumuladas
│   └── launch.json           # Definições de servidores para launch
│
├── .env                      # Variáveis de ambiente (nunca commitar)
├── .mcp.json                 # MCPs do projeto para Claude Code
│
├── agents/
│   ├── cosmology/            # Fundadores (Zelador, Arquiteto, Oráculo, DEM)
│   │   └── {nome}/
│   │       ├── api.py        # FastAPI endpoints
│   │       ├── cpf.py        # LangGraph StateGraph
│   │       ├── dna.yaml      # Personalidade e configuração
│   │       ├── Dockerfile    # Container isolado (build context = raiz)
│   │       ├── requirements.txt
│   │       └── neuro/        # NA1-NA7 individuais
│   │           ├── na1_cpf.py, na2_tecnico.py, ... na7_primitivo.py
│   │           └── na5_memoria.py
│   ├── story/                # Casa Gryffindor, primeiro Pessoa Agente
│   └── system/               # Programas de Sistema (sem LangGraph)
│       └── {nome}/
│           ├── api.py        # FastAPI direto (sem CPF)
│           ├── config.yaml   # Configuração simplificada
│           └── Dockerfile
│
├── config/
│   └── litellm_config.yaml   # Roteamento de modelos (Anthropic, BB, OR, Ollama)
│
├── infra/
│   ├── docker-compose-core-infra.yml  # infraestrutura: qdrant, redis, postgres, n8n, litellm, langfuse, grafana
│   ├── docker-compose.yml             # núcleo: fundadores + agentes pessoa
│   ├── docker-compose-core-programs.yml # programas de sistema
│   ├── docker-compose-world.yml       # Minecraft + world-server + dashboard
│   ├── docker-compose-onboarding.yml  # teste de onboarding
│   ├── config/                        # configs específicas de containers
│   └── obsidian/                      # templates e estrutura inicial do vault
│
├── shared/
│   ├── world_bridge.py       # Emissor de eventos para o mundo visual
│   ├── arquiteto/            # Gerador de código (neuro_generator.py)
│   └── obsidian/             # Persistência Obsidian (obsidian_writer.py, na5_base.py)
│
├── tools/
│   ├── provider_manager.py   # Chaveamento Anthropic ↔ Blackbox
│   ├── claude-switch.bat     # Menu interativo de providers (Windows)
│   └── generate_founder_key.py  # Gerador de NEXUS_FOUNDER_KEY
│
├── world/
│   ├── world_server.js       # Node.js: HTTP/WS para eventos + Prismarine viewer
│   ├── agent_bot.js          # Classe AgentBot (mineflayer + pathfinder)
│   ├── dashboard.js          # Dashboard web (porta 8203)
│   ├── Dockerfile            # Para world-server (com patches prismarine)
│   ├── Dockerfile.dashboard  # Para dashboard
│   ├── package.json          # mineflayer, prismarine-viewer, express, ws
│   └── package-dashboard.json
│
├── src/
│   └── vault/
│       └── Nexus Vault/      # Conteúdo base do Obsidian (markdown)
│           └── foundation/   # Documentos fundacionais do projeto
│
└── docs/
    └── ESTADO-TECNICO-ATUAL.md  # Estado real atual (gerado/atualizado)
```

---

## Docker Compose — Serviços por Arquivo

### `infra/docker-compose-core-infra.yml` (nexus-core-infra)
| Serviço | Container | Porta | Função |
|---------|-----------|-------|--------|
| qdrant | infra-qdrant | 6333, 6334 | Vetor DB |
| redis | infra-redis | 6379 | Cache, pub/sub |
| infra-db | infra-db | 5432 | PostgreSQL para LiteLLM |
| n8n | infra-n8n | 5678 | Orquestração |
| litellm | infra-litellm | 4000 | Gateway LLM |
| langfuse-db | infra-langfuse-db | — | PostgreSQL para Langfuse |
| langfuse | infra-langfuse | 3000 | Observabilidade LLM |
| grafana | infra-grafana | 3001 | Dashboards |

### `infra/docker-compose.yml` (nexus-core)
| Serviço | Container | Porta | Tipo |
|---------|-----------|-------|------|
| founder-caretaker | founder-caretaker | 9002 | Founders |
| founder-architect | founder-architect | 8100 | Founders |
| founder-oracle | founder-oracle | 8101 | Founders |
| founder-deus_ex_machina | founder-deus_ex_machina | 8114 | Fundador |
| genysis-story | genysis-story | 8001 | Pessoa Agente |
| person-researcher | person-researcher | 8002 | Pessoa Agente |
| avatar-flynn | avatar-flynn | 8090-8091 | Pessoa Agente |

### `infra/docker-compose-core-programs.yml` (nexus-core-programs)
| Serviço | Container | Porta |
|---------|-----------|-------|
| accountant | program-accountant | 9001 |
| chronicler | program-chronicler | 9003 |
| arbiter | program-arbiter | 9004 |
| translator | program-translator | 9005 |
| researcher_program | program-researcher | 9006 |

### `infra/docker-compose-world.yml` (nexus-world)
| Serviço | Container | Porta |
|---------|-----------|-------|
| minecraft-server | nexus-minecraft | 25565 |
| world-server | nexus-world | 8200, 8201, 8202 |
| dashboard | nexus-dashboard | 8203 |

---

## Regras Críticas de Codificação

1. **Build context sempre na raiz** — todos os Dockerfiles usam `context: ..`
   para poder acessar `shared/`
2. **COPY shared/** em todo Dockerfile de agente — nunca depender de volume mount
3. **Path dinâmico** em `na5_memoria.py`:
   ```python
   _root = next(p for p in [_here, *_here.parents] if (p / "shared").exists())
   ```
4. **env_file + environment** nos compose — `env_file: - ../.env` para secrets,
   `environment:` para override específico do container
5. **OBSIDIAN_VAULT_PATH=/vault** em todos os agentes com persistência Obsidian
6. **WORLD_HTTP_URL=http://nexus-world:8200** para WorldBridge funcionar
7. **Langfuse host interno:** `http://nexus-langfuse:3000` (não localhost)
8. **Ollama host:** `http://host.docker.internal:11434` (Ollama roda no host)
9. **DNA Lab bootstrap:** nunca considerar “agente criado” sem `cpf.py`, `shared/` no contexto de build e container saudável.

---

## ⛔ REGRA CRÍTICA — Zelador e Arquiteto

**Zelador** e **Arquiteto** são os ÚNICOS agentes criados MANUALMENTE.
NUNCA automatizar sua criação ou modificação estrutural.
São os guardiões da civilização — qualquer erro neles derruba tudo.

Para todos os outros agentes: usar o Arquiteto para gerar via `POST /missao`.

---

## Fases do Projeto

```
0  Pré-flight (config, Docker, models)
1  Docker + serviços base (infra rodando)
2  Story vivo (primeiro agente respondendo)  ← FASE ATUAL
3  Egregor ativo (memória coletiva)
4  Zelador + Contador operacionais
5  Cosmologia completa + bootstrap automático
6  DNA Lab (geração de novos agentes)
7  Protocolo de Desafio (evolução)
8+ Vilas, negócios, escalada
```
