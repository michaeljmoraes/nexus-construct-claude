---
origem: C:/dev/ai-projects/nexus-construct/docs/FLYNN-ARQUITETURA.md
tipo: md
indexado_em: nexus_knowledge
---
# Arquitetura do Flynn

## Visão geral

O Flynn é o orquestrador autônomo do Nexus Construct. Ele não funciona como um agente simples de request/response. Ele combina:

- uma API FastAPI para entrada, estado e controle operacional
- um CPF LangGraph para raciocínio e decisão
- memória vetorial em Qdrant
- memória longa em Obsidian
- tracing em Langfuse
- emissão de eventos para o mundo visual via WorldBridge
- painel próprio para observabilidade e operação

O objetivo do Flynn é avaliar o estado do Nexus, tomar decisões estratégicas e delegar ações para os agentes corretos, sem violar os limites de responsabilidade dos outros containers.

## Responsabilidades centrais

- manter um ciclo de consciência autônomo
- receber missões do usuário ou do painel
- consultar o Zelador para saúde da infraestrutura
- recuperar memória relevante no Qdrant
- sintetizar decisão final com múltiplos neurônios
- persistir missões, checkpoints e decisões
- emitir eventos para o dashboard e para o mundo visual
- acionar outros agentes por delegação, não por execução direta

## Estrutura funcional

### 1. Camada de aplicação

Arquivo principal: [agents/flynn/api.py](../agents/flynn/api.py)

Essa camada faz:

- boot do agente
- carregamento de `dna.yaml` e `disc.yaml`
- criação do `CPF`
- manutenção do loop de consciência
- endpoints de saúde, missão, pausa, retomada, roadmap e log
- integração com painel e Zelador

Arquivos de estado usados por essa camada:

- [agents/flynn/ciclo_config.json](../agents/flynn/ciclo_config.json)
- [agents/flynn/checkpoint.json](../agents/flynn/checkpoint.json)
- [agents/flynn/missoes_log.json](../agents/flynn/missoes_log.json)
- [agents/flynn/na_feed_cache.json](../agents/flynn/na_feed_cache.json)
- [agents/flynn/disc.yaml](../agents/flynn/disc.yaml)

### 2. Camada cognitiva

Arquivo principal: [agents/flynn/cpf.py](../agents/flynn/cpf.py)

Pipeline LangGraph:

1. `NA8` — consciência e leitura do disco
2. `NA7` — verificação primitiva e segurança
3. `NA5` — memória e recuperação contextual
4. `NA9` — propósito e continuidade
5. `NA2`, `NA3`, `NA4`, `NA6` em paralelo
6. `NA1` — síntese final
7. persistência

### 3. Camada de neuroagentes

- [agents/flynn/neuro/na1_cpf.py](../agents/flynn/neuro/na1_cpf.py)
- [agents/flynn/neuro/na2_tecnico.py](../agents/flynn/neuro/na2_tecnico.py)
- [agents/flynn/neuro/na3_intuitivo.py](../agents/flynn/neuro/na3_intuitivo.py)
- [agents/flynn/neuro/na4_emocional.py](../agents/flynn/neuro/na4_emocional.py)
- [agents/flynn/neuro/na5_memoria.py](../agents/flynn/neuro/na5_memoria.py)
- [agents/flynn/neuro/na6_executor.py](../agents/flynn/neuro/na6_executor.py)
- [agents/flynn/neuro/na7_primitivo.py](../agents/flynn/neuro/na7_primitivo.py)
- [agents/flynn/neuro/na8_consciencia.py](../agents/flynn/neuro/na8_consciencia.py)
- [agents/flynn/neuro/na9_proposito.py](../agents/flynn/neuro/na9_proposito.py)

## Como o Flynn toma decisões

### NA8 — Consciência

O NA8 lê o `disc.yaml`, consulta o Zelador e monta o contexto de consciência. Ele injeta:

- identidade do Flynn
- missão principal
- próximas fases do roadmap
- estado da infraestrutura
- quantidade de agentes vivos
- regras de ação

### NA7 — Segurança

Antes de qualquer raciocínio, o NA7 verifica:

- se a missão é válida
- se os ciclos estão críticos
- se existe ataque Smith

Se necessário, ativa `modo_defensivo`.

### NA5 — Memória

Recupera contexto semelhante em Qdrant e traz memória do Akáshico para evitar decisões isoladas do histórico.

### NA9 — Propósito e continuidade

O NA9 consolida a intenção viva do Flynn após a leitura de memória. Ele injeta:

- propósito base do DNA
- foco atual da missão
- recorrência entre ciclos
- memória relevante para o próximo ciclo

Esse neurônio mantém o Flynn orientado por continuidade, não só por decisão pontual.

### NA2, NA3, NA4, NA6 — Análise paralela

Esses quatro neurônios rodam em paralelo:

- **NA2 Técnico**: estrutura, viabilidade, engenharia
- **NA3 Intuitivo**: padrões, visão lateral, conexões ocultas
- **NA4 Emocional**: tom, impacto, leitura humana
- **NA6 Executor**: passos práticos e próximos movimentos

### NA1 — Síntese final

O NA1 integra tudo e produz a decisão final. Ele respeita regras rígidas:

- não corrigir outros agentes diretamente
- não reiniciar containers
- delegar a execução ao agente correto
- registrar decisões no Obsidian

## Como ele aciona os outros containers

O Flynn não faz ação operacional pesada sozinho. Ele delega.

### Cliente de delegação

O Flynn centraliza as chamadas externas em um módulo dedicado:

- `delegar_para_arquiteto()`
- `delegar_para_zelador()`
- `delegar_para_oraculo()`
- `delegar_para_dem()`

Arquivo correspondente:

- [agents/flynn/delegation.py](../agents/flynn/delegation.py)

Esse cliente encapsula `POST /missao` dos agentes de destino e mantém o Flynn
livre para decidir o alvo correto sem repetir lógica HTTP na camada cognitiva.

### Planejador de ação

O Flynn usa um roteador de intenção para escolher entre três trilhas:

- delegar para outro agente
- criar script local
- executar comando no host quando houver comando explícito e a flag estiver ativa

Arquivo correspondente:

- [agents/flynn/action_router.py](../agents/flynn/action_router.py)

O endpoint `POST /missao` agora pode devolver `acao_planejada` e, quando
permitido, `acao_executada`.

#### Contrato único de missão

O payload de missão do Flynn passa a aceitar campos explícitos de ação:

- `descricao`
- `tipo_acao` = `delegar` | `criar_script` | `executar_host` | `nenhuma`
- `destino` = `arquiteto` | `zelador` | `oraculo` | `dem`
- `comando` = lista ou string de comando explícito para host
- `script_nome`
- `script_conteudo`
- `auto_executar`

Regra de prioridade:

1. intenção explícita no payload
2. heurística de roteamento
3. nenhuma ação operacional

### Execução de comandos no host

Quando houver necessidade de operação local, o Flynn pode executar comandos no
host/processo onde estiver hospedado, desde que a flag de ambiente esteja ativa.

- módulo: [agents/flynn/host_exec.py](../agents/flynn/host_exec.py)
- endpoint: `POST /executar-host`
- controle: `FLYNN_HOST_EXEC_ENABLED=true`

Esse mecanismo deve ser usado para automação local, inspeção operacional e
tarefas de manutenção. Ele não usa shell por padrão e captura stdout/stderr.

### Delegações típicas

- **Zelador (:9002)**: saúde, monitoramento e operação da infraestrutura
- **Arquiteto (:8100)**: geração de agentes, código e DNA
- **Deus Ex Machina (:8114)**: coordenação dos programas de sistema
- **Story (:8001)**: conteúdo e missões criativas
- **Tradutor (:9005)**: mediação entre perfis
- **Pesquisador (:9006)**: busca e validação externa
- **Árbitro (:9004)**: julgamento e legado

O Flynn decide a ação e o alvo; o container especializado executa.

## Modo humano desligado

No momento atual, o Flynn deve operar em modo frio:

- `qe_nivel: baixo`
- `na4_emocional` desativado
- `host_exec_ativo: false` por padrão até o operador habilitar explicitamente
- foco em objetividade, disciplina técnica e delegação
- sem camada de humanização na síntese final

Isso reduz viés emocional e aproxima o Flynn de um coordenador técnico de sistema.

## Execução e persistência

### Memória

- **Qdrant**: coleção `akashico_flynn`
- **Obsidian**: log de decisões em `/vault/Flynn/log_decisoes.md`

### Controle de ciclo

- `checkpoint.json`: pausa e retomada
- `ciclo_config.json`: intervalo e habilitação do loop
- `missoes_log.json`: histórico de missões
- `na_feed_cache.json`: feed dos neurônios

### Observabilidade

- **Langfuse**: tracing de missões e decisões
- **panel_app.py**: painel embutido na porta 8091
- **world/dashboard.js**: visualização da civilização
- **WorldBridge**: eventos para o mundo visual

## Integração com o mundo visual

O Flynn emite eventos pelo [shared/world_bridge.py](../shared/world_bridge.py). Isso alimenta o mundo visual em tempo real:

- `missao_iniciada`
- `na2_ativo`
- `na5_ativo`
- `na8_ativo`
- `missao_completa`
- `erro_fertil`
- `modo_defensivo`
- `sinapse`

## Interfaces principais

### API pública

- `GET /health`
- `POST /missao`
- `POST /ciclo-consciencia`
- `GET /atividade/estado`
- `POST /atividade/pausar`
- `POST /atividade/retomar`
- `GET /log`
- `GET /neuronios/feed`
- `GET /ciclo/config`
- `PUT /ciclo/config`
- `POST /criar-script`
- `GET /disc`
- `PUT /disc/fases-concluidas`
- `GET /roadmap`
- `GET /missao/{missao_id}`

### Painel embutido

Arquivo: [agents/flynn/panel_app.py](../agents/flynn/panel_app.py)

Ele faz proxy para a API do Flynn e para o Zelador, permitindo operação visual e acompanhamento do estado.

## Infraestrutura de suporte

### Container Flynn

Arquivo: [agents/flynn/Dockerfile](../agents/flynn/Dockerfile)

Principais pontos:

- base Python 3.11 slim
- cópia do código do Flynn e de `shared/`
- exposição das portas 8090 e 8091
- inicialização via `python api.py`

### Compose

- [infra/docker-compose.yml](../infra/docker-compose.yml)
- [infra/docker-compose-world.yml](../infra/docker-compose-world.yml)

O Flynn depende do núcleo do Nexus, do Zelador, do Qdrant, do LiteLLM e do mundo visual.

## Fluxo resumido

```text
missão recebida
→ NA8 lê disco + Zelador
→ NA7 valida segurança
→ NA5 traz memória do Qdrant
→ NA9 consolida propósito e recorrência
→ NA2/NA3/NA4/NA6 analisam em paralelo
→ NA1 sintetiza decisão
→ persiste em Qdrant + Obsidian + logs
→ emite eventos no mundo visual
→ painel e dashboard refletem o estado
```

## Mermaid

```mermaid
flowchart TB
  subgraph UI[Interfaces]
    PANEL["Panel App 8091\ncontrole e proxy"]
    DASH["World Dashboard 8203\nmapa + feed + missões"]
  end

  subgraph API[Camada de Aplicação]
    FAPI["Flynn API 8090\nFastAPI + ciclo autônomo"]
    CFG["ciclo_config.json\nintervalo / enabled"]
    CP["checkpoint.json\npausa / retomada"]
    LOG["missoes_log.json\nhistórico de missões"]
    FEED["na_feed_cache.json\nfeed dos neurônios"]
    DISC["disc.yaml\nidentidade + roadmap + regras"]
  end

  subgraph CPF[CPF LangGraph]
    NA8["NA8 Consciência\nlê disco + Zelador + propósito"]
    NA7["NA7 Primitivo\nsegurança / modo defensivo"]
    NA5["NA5 Memória\nQdrant Akáshico"]
    NA9["NA9 Continuidade\npropósito + recorrência"]
    PAR["NA2 + NA3 + NA4 + NA6\nparalelos"]
    NA1["NA1 Síntese\ndecisão final"]
  end

  subgraph NAs[NeuroAgentes Paralelos]
    NA2["NA2 Técnico"]
    NA3["NA3 Intuitivo"]
    NA4["NA4 Emocional"]
    NA6["NA6 Executor"]
  end

  subgraph INFRA[Infraestrutura / Serviços]
    ZEL["Zelador 9002\nsaúde dos containers"]
    QDR["Qdrant\nmemória vetorial"]
    LIT["LiteLLM 4000\nroteamento LLM"]
    LANG["Langfuse 3000\ntracing"]
    OBS["Obsidian /vault\nmemória longa"]
    WB["WorldBridge\neventos visuais"]
    WS["World Server 8200/8201"]
  end

  subgraph EXEC[Execução final]
    PERSIST["persistência\nQdrant + Obsidian + logs"]
    WORLD["mundo visual\nMinecraft + dashboard"]
  end

  PANEL --> FAPI
  DASH --> WS
  DASH --> FAPI

  FAPI --> CFG
  FAPI --> CP
  FAPI --> LOG
  FAPI --> FEED
  FAPI --> DISC

  FAPI --> NA8 --> NA7 --> NA5 --> NA9 --> PAR --> NA1 --> PERSIST
  PAR --> NA2
  PAR --> NA3
  PAR --> NA4
  PAR --> NA6

  NA8 --> ZEL
  NA8 --> OBS
  NA5 --> QDR
  NA1 --> LANG
  NA1 --> WB --> WS --> WORLD

  ZEL --> FAPI
  LIT --> NA1
  LIT --> NA2
  LIT --> NA3
  LIT --> NA4
  LIT --> NA6

  PERSIST --> QDR
  PERSIST --> OBS
```

## Conclusão

O Flynn é o orquestrador autônomo da civilização. Ele percebe o estado do sistema, decide com base em consciência, segurança, memória e análise paralela, e delega a execução para o agente especializado correto.
