# Workspace Rule: Project Context (Nexus Construct)

> **ATUALIZADO V2 (Varredura de Código Real)**
> A documentação abaixo reflete o *"As-Is"* real do código da Fase 2 (incluindo pipelines estendidos NA8/NA9 e a transição arquitetural *bypassando* o LiteLLM para uso direto do Ollama).

Este projeto hospeda uma civilização cibernética de agentes IA organizados em macro-camadas. O foco primário está nos fluxos LangGraph chamados Córtex Pré-Frontal (CPF), persistência modular assíncrona (Dual: Qdrant+Obsidian) e sincronização ativa com World Servers via websockets e portais simulados.

## 1. Stack Tecnológica Revisada
- **Back-end e Agenciamento**: Python 3.12 pesado em FastAPI e LangGraph.
- **Roteamento de Modelos**: 
  - **Ollama Direct** via client `AsyncOpenAI`. A aplicação agora contorna ativamente o roteador proxy pela porta 4000. Usa-se validações como `FLYNN_USE_OLLAMA_DIRECT=true` que mira direto em `http://host.docker.internal:11434`.
  - LiteLLM foi formalmente descartado da cadeia de tráfego constante do CPF na prática operacional atual.
- **Modelos Dominantes Roteados**: Principalmente `phi3:mini` (operações *Fast*), `deepseek-coder:6.7b` (fallback classificador) e demais variantes no host Ollama (`mistral:7b`, `qwen2.5`).
- **Engenharia de Memórias**:
  - `Qdrant` rodando embarcado (porta 6333) lidando com vetores RAG Rápido via Nomic-Embed.
  - `Obsidian` atuando no filesystem como Memória de Longuíssimo Prazo (Akáshico e logs descritivos para leitura de operadores).
- **Traces e Logs**: Toda a chamada interna CPF manda hooks para o container de Langfuse (porta 3000) trazeando o uso de tokens das missões associadas. Node.js para visualização de matriz (porta 8203).

## 2. Padrões de Arquitetura Roteada (CPF V2)
- **O Pipeline Cognitivo Atual (LangGraph)**: Ele sofreu consideráveis adições (saindo do escopo antigo onde eram NAs diretos no parallel_node). O core atual do agente roteado inclui:
  - **NA8 (Consciência)**: Instância que acorda o agente para definir seu status-quo operacional.
  - **NA7 (Segurança Primitiva)**: Corta instâncias defensivas antes de gastar GPU.
  - **NA5 (Memória)**: Varreduras no Qdrant retroalimentando contexto histórico.
  - **NA9 (Propósito/Roadmap)**: Garante que as atitudes respeitam a progressão do plano mestre contido no `dna.yaml`.
  - Seqüência paralela ativada `asyncio.gather` envolvendo `NA2` (Codificador), `NA3` (Intuitivo), `NA4` (Emocional) e `NA6` (Executor). Todos executados com uso pragmático do modelo menor (`llm_fast`).
  - **NA1 (Síntese)**: Recebe a panela neural com os outputs de *State* gerando as validações conclusivas.

- **Fast-Mode Determinístico**: A API agora não queima instâncias cognitivas em perguntas mundanas. Ela possui heurísticas (ex: cache léxico YAML com classificações `deterministica`, `cognitiva`, `ambigua`) que forçam saltos no grafo (executando apenas os primários em atalhos para responder queries de sistemas em ms).

## 3. Guias de Estilo e Diretórios
- **Estruturação Funcional dos Agentes**: Diferente do antigo framework engessado com slots em brancos, temos os agentes vivos estruturados localmente sob `agents/flynn`, `agents/story`, e `agents/researcher`. Ambos contam com:
  - `cpf.py` (Arquitetando as amarrações da "cabeça" neural via LangGraph).
  - `api.py` (Rotas REST assíncronas do agente).
  - Pasta `/neuro` englobando os NAs ativos.
- Toda rotina e chamada cruzada para base passiva RAG e de interface para o Mundo são consumidas da raiz nativa em `shared/obsidian/` e `shared/nexus_workflows`.
- Variáveis estritas Pydantic para APIs e `AgentState(TypedDict)` para o pipe.

## 4. Como Tracionar / Build Diário
Toda execução repousa sobre clusters localizados de docker compose, mantendo ordem e dependência.

- Execute individualmente cada sublayer para evitar timeout de inicializações em rede interna local (`nexus-network`):
  ```bash
  # 1. DB Vectores e Cache Layer
  docker-compose -f infra/docker-compose-core-infra.yml up -d
  # 2. Infra de Agentes Fundadores
  docker-compose -f infra/docker-compose-core.yml up -d
  # 3. Ecossistema dos Programas Juizes e Bibliotecários 
  docker-compose -f infra/docker-compose-core-programs.yml up -d
  # 4. Viewport Visual + Websockets
  docker-compose -f infra/docker-compose-world.yml up -d
  ```

- **Health Checks & Monitoring**
  - **Zelador Central** roda por padrão via `http://localhost:9002/health`.
  - Os logs semânticos completos rodam no frontend do Langfuse `http://localhost:3000`.
  - A dashboard vetorial que mostra o mapa 2D roda via Web e Svelte no Node `http://localhost:8203`.
