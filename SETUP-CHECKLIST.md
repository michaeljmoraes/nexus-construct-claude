# Setup Checklist — Claude Code no Nexus Construct

Marque `[x]` conforme for completando. Itens já identificados como prontos
estão marcados.

---

## 1. Pré-requisitos Windows

- [x] Windows 11 com WSL2 ativo
- [x] Docker Desktop instalado e rodando (backend WSL2)
- [x] Git instalado
- [x] Python 3.12 instalado (nativo Windows)
- [x] Node.js 22 instalado (nativo Windows)
- [x] Ollama instalado e rodando (`ollama list` responde)
- [ ] Modelos Ollama baixados: `mistral:7b`, `deepseek-coder:6.7b`, `qwen2.5:7b`, `phi3:mini`
      Verificar: `ollama list`
- [ ] GITHUB_TOKEN configurado como variável de ambiente Windows (para MCP github)
- [ ] GEMINI_API_KEY configurado como variável de ambiente Windows (para MCP gemini)

---

## 2. Claude Code

- [x] Claude Code instalado (`claude --version`)
- [x] Autenticado com conta Anthropic
- [x] `%USERPROFILE%\.claude\settings.json` configurado (model, autoCompact, permissões)
- [x] `%USERPROFILE%\.claude\CLAUDE.md` criado (identidade global, regras universais)

---

## 3. Arquivos de Configuração do Projeto

- [x] `.env` existe com todas as chaves obrigatórias
      (`ANTHROPIC_API_KEY`, `NEXUS_FOUNDER_KEY`, `LANGFUSE_PUBLIC_KEY`, etc.)
- [x] `.claude/CLAUDE.md` criado (contexto completo do projeto)
- [x] `.claude/settings.local.json` existe (permissões acumuladas)
- [x] `.claude/launch.json` configurado (7 entradas com autoPort: false)
- [x] `.mcp.json` criado na raiz do projeto
- [ ] `config/litellm_config.yaml` (legado opcional) revisado apenas se for usar fallback via gateway
- [x] `Vault/04_INFRA/fluxos-e-protocolos/prompt-abertura-sessao.md` criado
- [x] `Vault/04_INFRA/estado-operacional/estado-tecnico-atual.md` criado

---

## 4. MCPs

- [ ] `obsidian-nexus` funcionando (Obsidian open + plugin ativo na porta 22361)
      Testar: `npx mcp-remote http://localhost:22361/sse`
- [ ] `obsidian-pessoal` funcionando (porta 22360)
- [ ] `github` funcionando (GITHUB_TOKEN presente)
      Testar: listar repos com o MCP
- [ ] `playwright` funcionando (`npx @playwright/mcp --version`)
- [ ] `context7` funcionando
- [ ] `sequential-thinking` funcionando
- [ ] `gemini` funcionando (GEMINI_API_KEY presente)
- [ ] `notebooklm` funcionando (`npx notebooklm-mcp --version`)

---

## 5. Obsidian

- [ ] Obsidian instalado (Windows nativo)
- [ ] Vault Nexus aberto (`src/vault/Nexus Vault/`)
- [ ] Plugin `obsidian-claude-code-mcp` instalado no Vault Nexus
- [ ] Plugin configurado na porta 22361
- [ ] Vault pessoal configurado na porta 22360
- [ ] Dashboard `infra/obsidian/00_DASHBOARD.md` copiado para o vault

---

## 6. Skills Claude Code

- [ ] Criar skill `/nexus-status` — verifica todos os serviços via curl
- [ ] Criar skill `/nexus-missao` — envia missão para agente especificado
- [ ] Criar skill `/nexus-logs` — mostra logs dos últimos 50 eventos do world-server

---

## 7. Docker — Infraestrutura

- [x] Rede `nexus-network` criada
      Verificar: `docker network ls | grep nexus`
- [x] `docker-compose.yml` (nexus-nucleo) subindo sem erros
      Containers: qdrant, redis, nexus-db, n8n, litellm, langfuse-db, langfuse, grafana
- [x] `docker-compose-system.yml` (nexus-core-system) subindo
      Containers: contador, cronista, arbitro, tradutor, pesquisador
- [x] `docker-compose-world.yml` (nexus-world) subindo
      Containers: minecraft-server, world-server, dashboard
- [ ] LiteLLM (opcional legado) respondendo modelos: `curl http://localhost:4000/models`
      (validar somente se algum agente estiver com `*_USE_OLLAMA_DIRECT=false`)
- [x] Qdrant UP: `curl http://localhost:6333/healthz`
- [x] Redis UP: `docker exec nexus-redis redis-cli ping`
- [x] Langfuse UP: `http://localhost:3000`
- [x] Grafana UP: `http://localhost:3001` (admin / <GRAFANA_ADMIN_PASSWORD from .env>)
- [ ] Langfuse — criar organização "nexus-construct" e projeto "nexus"
      (keys já configuradas no .env: pk-lf-62a59253, sk-lf-0a829c99)

---

## 8. Agentes — Validação

- [x] `story` respondendo: `curl http://localhost:8001/health`
      → `{"status":"vivo","ciclos_restantes":980,"legado_score":0.04}`
- [x] `zelador` respondendo: `curl http://localhost:9002/health`
      → `{"zelador":"vivo","infraestrutura":"degradada"}`
- [ ] `zelador` infraestrutura → mudar de "degradada" para "operacional"
      (litellm e n8n estão down segundo zelador — investigar)
- [x] `arquiteto` respondendo: `curl http://localhost:8100/health`
- [x] `oraculo` respondendo: `curl http://localhost:8101/health`
- [x] `deus_ex_machina` respondendo: `curl http://localhost:8114/health`
- [ ] Enviar primeira missão real para `story` e verificar no Langfuse

---

## 9. Mundo Visual

- [x] `world-server` UP em :8200, :8201, :8202
- [x] Dashboard UP em :8203 (`http://localhost:8203`)
- [x] 10 bots conectados ao Minecraft (verificar: `curl http://localhost:8200/health`)
- [x] Prismarine viewer :8202 renderizando bots (sem terreno ainda — issue conhecido)

---

## 10. Vigia de Tokens

- [ ] `tools/provider_manager.py` testado (`python tools/provider_manager.py --status`)
- [ ] `tools/claude-switch.bat` testado (menu interativo funciona)
- [ ] Task Scheduler configurado para rodar Vigia automaticamente
      (daemon Python que alterna ANTHROPIC_BASE_URL conforme consumo)

---

## 11. Primeira Validação End-to-End

- [ ] Abrir `http://localhost:8203` (dashboard)
- [ ] Clicar em `story` no mapa → ver pipeline neural
- [ ] Enviar missão: "Crie um post viral sobre IA em 140 caracteres"
- [ ] Ver evento `missao_iniciada` no feed
- [ ] Ver evento `missao_completa` no feed
- [ ] Verificar trace no Langfuse: `http://localhost:3000`
- [ ] Verificar nota criada no Obsidian vault

---

**Estado no momento desta geração (2026-03-31):**
- 21 containers rodando (todos UP)
- Fase 2 ativa (Story vivo)
- Principais pendências: alinhar health do zelador ao modo Ollama direto, Langfuse sem projeto configurado,
  Obsidian MCP não ativo, Vigia de Tokens não configurado
