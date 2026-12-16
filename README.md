# Nexus Construct

A personal R&D platform for multi-agent orchestration: autonomous LLM agents organized in layers, each with its own configuration, a shared reasoning pipeline, persistent memory and full observability. Everything runs locally on Docker, with local models through Ollama and Claude as the fallback for final synthesis.

> Status: active research project, in progress. Not production software.

## What it explores

- **Agent orchestration with LangGraph.** Every agent runs the same StateGraph pipeline of specialized sub-agents (safety, memory, analysis, planning) whose outputs are merged into one response.
- **Declarative agents.** Each agent is defined by a `dna.yaml` file (role, mission, model routing, weights). A builder agent generates new agents from Jinja2 templates.
- **Hybrid memory.** Semantic search in Qdrant plus human-readable Markdown notes in an Obsidian vault, used as RAG context.
- **Local-first LLM routing.** Small local models (Mistral, DeepSeek Coder, Qwen, Phi-3) served by Ollama for the parallel steps, Claude for final synthesis, with a provider manager for switching backends.
- **Observability.** Every pipeline run is traced in self-hosted Langfuse, with Grafana dashboards on top.
- **Agent lifecycle.** Agents run on a bounded cycle budget and persist a summary of what they learned for the next instance.
- **Live visualization.** Agent events are mirrored in real time by bots in a Minecraft world (Mineflayer / Prismarine viewer) and an SVG dashboard.

## Stack

Python 3.12 · FastAPI · LangGraph · Ollama · Claude · Qdrant · Redis · PostgreSQL · Langfuse · Grafana · n8n · Docker Compose · Node.js

## Architecture

### Agent layers

| Layer | Purpose | Agents |
|---|---|---|
| Platform | Keep the system running and create new agents | infra keeper, agent builder, purpose validator, supervisor |
| System services | Shared services used by every agent | accounting, chronicle/logging, arbitration, translation, research |
| Domain agents | Task-level agents built from `dna.yaml` | first agent live, more planned |

### Reasoning pipeline (shared by all agents)

```
safety rules → memory (RAG) → [ technical + intuitive + empathy + planning, in parallel ] → synthesis → persist
```

| Step | Role | Model |
|---|---|---|
| Safety | Rule-based checks, no LLM | none |
| Memory | Retrieval from Qdrant + Obsidian | embeddings |
| Technical | Logical analysis | deepseek-coder (local) |
| Intuitive | Pattern recognition | mistral (local) |
| Empathy | Fit and tone | qwen (local) |
| Planning | Action plan | phi3 (local) |
| Synthesis | Final answer | mistral (local) → Claude |

### Services

| Service | Port |
|---|---|
| Qdrant (vector DB) | 6333 |
| Redis (cache, pub/sub) | 6379 |
| Langfuse (tracing) | 3000 |
| Grafana | 3001 |
| n8n (automation) | 5678 |
| LiteLLM gateway (optional, legacy) | 4000 |
| Platform agents | 8100–8114, 9002 |
| System services | 9001–9006 |
| World server + dashboard | 8200–8203 |

## Repository layout

```
agents/
  cosmology/      platform agents (api.py, cpf.py pipeline, dna.yaml, Dockerfile)
  system/         system service agents
  story/          first domain agent
shared/
  world_bridge.py fire-and-forget events to the visual world
  arquiteto/      agent generator + Jinja2 templates
  obsidian/       memory (RAG) base + Obsidian writer
infra/            Docker Compose files (core infra, system services, world)
config/           LiteLLM model routing
world/            world server and SVG dashboard (Node.js)
tools/            provider manager (switch LLM backends)
Vault/            Obsidian vault used as human-readable memory
```

Some folder and agent names are in Portuguese; the code and pipeline are documented in this README.

## Running it locally

Requirements: Docker, Ollama with the local models pulled, Python 3.12, Node.js.

```bash
cp .env.example .env        # then fill in your own values
docker compose --env-file .env -f infra/docker-compose-core-infra.yml up -d
```

Secrets are never stored in the repo. Every password and key is read from `.env`, and Compose stops with a clear error if one is missing.

### Environment variables

Copy `.env.example` to `.env` and give every variable your own value. Never commit `.env`; it is already in `.gitignore`. For passwords and secrets, generate strong values with `openssl rand -base64 32`.

| Variable | Used by | What to put there |
|---|---|---|
| `NEXUS_DB_PASSWORD` | PostgreSQL (core infra) | A strong password of your choice |
| `N8N_BASIC_AUTH_USER`, `N8N_BASIC_AUTH_PASSWORD` | n8n login | A user name and a strong password |
| `LITELLM_MASTER_KEY` | LiteLLM gateway (optional) | Any secret starting with `sk-`, e.g. `sk-` plus a random string |
| `LANGFUSE_DB_PASSWORD`, `LANGFUSE_NEXTAUTH_SECRET`, `LANGFUSE_SALT` | Langfuse | Three different random values |
| `GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD` | Grafana login | A user name and a strong password |
| `ANTHROPIC_API_KEY` | Claude (final synthesis, native provider) | Your key from the Anthropic Console |
| `GEMINI_API_KEY` | Gemini models (optional) | Your key from Google AI Studio |
| `GITHUB_TOKEN` | GitHub integrations (optional) | A fine-grained personal access token |
| `OPENROUTER_API_KEY` | `tools/claude-switch.bat`, OpenRouter options | Your key from OpenRouter |
| `BLACKBOX_API_KEY` | `tools/claude-switch.bat`, Blackbox options | Your key from Blackbox AI |

Start the core infrastructure with `--env-file .env`, as shown above.

`tools/claude-switch.bat` runs outside Docker, so it reads its keys from Windows environment variables instead of `.env`. Set them once and open a new terminal:

```bat
setx OPENROUTER_API_KEY "your-openrouter-key"
setx BLACKBOX_API_KEY "your-blackbox-key"
setx ANTHROPIC_API_KEY "your-anthropic-key"
```

If the key for the provider you pick is missing, the script says so and returns to the menu.

## Roadmap

- [x] Phase 0: config, models, Docker
- [x] Phase 1: base infrastructure running
- [ ] Phase 2: first domain agent running end to end (current)
- [ ] Phase 3: shared collective memory across agents
- [ ] Phase 4: infra keeper and accounting agents end to end
- [ ] Phase 5: full platform layer with automatic bootstrap
- [ ] Phase 6: automatic generation of new agents
- [ ] Phase 7: agents improving through LLM-judged tournaments

## Author

Michael Moraes, senior .NET engineer working on AI agent architecture. Built with Claude Code.
