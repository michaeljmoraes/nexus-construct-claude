# Workspace Rule: Project Context (Nexus Construct)

## Project Overview
O **Nexus Construct** é uma civilização cibernética e colaborativa composta por até 32 agentes de IA autônomos organizados em camadas hierárquicas (Fundadores, Programas de Sistema e Pessoas Agentes). O projeto simula a vida e a evolução destes agentes através de:
- **Córtex Pré-Frontal (CPF)**: Pipelines cognitivos orquestrados via LangGraph contendo subset de agentes neurais (ex: NA1 a NA9) para síntese, execução e memória.
- **DNA e Personalidade**: Modelos baseados em `dna.yaml` determinam comportamento, propósitos e respostas.
- **Memória Dual**: Uma combinação entre vetores densos (RAG rápido local) e markdown em disco (Longuíssimo prazo).
- **Presença Visual em Tempo Real**: Conexões ativas via websockets que refletem a atividade de agentes em dashboards HTTP/SVG 2D e servidores do Minecraft (via Prismarine).

## Tech Stack
- **Linguagem Principal**: Python 3.12 (forte tipagem estática e concorrência assíncrona).
- **Core Frameworks**: FastAPI (API de Agentes) e LangGraph (StateGraph dos agentes).
- **Roteamento de IA**: Conexão com LLMs via `AsyncOpenAI` direto contra um host do **Ollama** local (O LiteLLM foi deprecado/desconsiderado no caminho crítico do v2). *Modelos predominantes: `phi3:mini` (fast execution), `deepseek-coder:6.7b`, `mistral`, e `qwen2.5`*.
- **Memory & Storage**: 
  - **Qdrant** (embarcado na porta 6333) lidando com RAG vetorial via `nomic-embed-text`.
  - **Obsidian** (Filesystem local como cofre e explorador do conhecimento longo e "Registro Akáshico").
  - **Redis** local para filas e pub/sub de estados.
- **Observabilidade**: Langfuse (Traços profundos de agentes em `3000`) e Grafana.
- **Infra & World**: Docker Compose clusterizados. Servidor em **Node.js** operando os WebSockets e visualização (Mundo Voxel/Dashboard `8200-8203`).

## Project Structure
- `agents/`: Contém os agentes vivos da civilização agrupados hierarquicamente (`cosmology/`, `programas/`, `system/`, `story/`, `flynn/`, etc.). Cada agente tem seu próprio ambiente local contendo tipicamente `api.py`, `cpf.py`, `dna.yaml`, e um subdiretório `neuro/` (contendo os sub-nós orquestrados).
- `shared/`: Bibliotecas comuns que dão vida à infra do projeto. Como clientes do `obsidian/`, conectores vetorais, catálogo mestre (`nexus_workflows.py`) e pontes (`world_bridge.py`).
- `infra/`: Organização segmentada dos arquivos `docker-compose-*.yml` para spin up e controle de falhas em lote (isolando core, db, scripts e web).
- `world/`: Servidores em Javascript atuando como ambiente visual para as atividades no back-end.
- `tools/`/`scripts/`: Ferramentas secundárias, gerentes de tokens e checks isolados do projeto.
- `docs/`: Documentação fundacional (Vol 1 a 3 da civilização Nexus).

## Coding Standards
- **Tipagem Forte**: O código em Python 3.12 faz uso massivo e explícito de `from __future__ import annotations`, assinaturas completas incluindo `Literal`, `tuple`, `dict`, e validações/schemas como `TypedDict` via Pydantic para grafos de estado.
- **Estruturas Baseadas em Dados**: Uso frequente de `@dataclass(frozen=True, slots=True)` para definições restritas e seguras de workflows imutáveis em memória.
- **Naming Conventions**: 
  - Fucionalidades e variáveis seguem `snake_case` (ex: `list_workflows`, `agent_deployment`).
  - Classes seguem `PascalCase` (ex: `WorkflowDefinition`, `AgentState`).
  - Constantes Globais usam `UPPER_SNAKE_CASE` (ex: `WORKFLOWS`).
- **Comentários e Docstrings**: Excelente documentação interna. Módulos iniciam com explicações largas sob três-aspas (`"""`) e componentes possuem mini resumos descrevendo a intenção do fluxo de negócios.

## Common Tasks

A execução completa do projeto necessita do carregamento particionado e ordenado via sublayers no Docker Compose (evita timeout da rede `nexus-network`):

**1. Rodar DB Vetorial e Camada de Cache (Infra Básica)**
```bash
docker-compose -f infra/docker-compose-core-infra.yml up -d
```

**2. Subir Agentes Fundadores e Serviços Core**
```bash
docker-compose -f infra/docker-compose-core.yml up -d
```

**3. Ecossistemas de Programas Complementares (Juizes, Oráculos)**
```bash
docker-compose -f infra/docker-compose-core-programs.yml up -d
```

**4. Viewport Visual e Sincronização Server (Mundo)**
```bash
docker-compose -f infra/docker-compose-world.yml up -d
```

**Checks de Saúde / Dashboard**:
- **Zelador Central:** `http://localhost:9002/health`
- **Langfuse Traces:** `http://localhost:3000`
- **Mapa e Dashboard Visual Node.js:** `http://localhost:8203`
