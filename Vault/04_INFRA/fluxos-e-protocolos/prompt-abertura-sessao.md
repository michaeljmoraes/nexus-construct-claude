# Prompt de Abertura — Nexus Construct (Cole no início de cada sessão)

```
Projeto: Nexus Construct — civilização de 32 agentes IA
Path: C:\dev\ai-projects\nexus-construct
OS: Windows 11 · Docker Desktop (WSL2) · Python 3.12 · Node 22

Fase atual: Fase 2 — Story Vivo
Última coisa feita: migração para Ollama remoto e remoção dos containers Ollama locais do core-infra
Próximo passo: monitorar latência/health do Flynn usando `http://192.168.15.7:11434`

Leia antes de qualquer ação:
- .claude/CLAUDE.md → regras e terminologia do projeto
- docs/ESTADO-TECNICO-ATUAL.md → o que está implementado

Stack ativa (docker ps | grep nexus):
- core/infra: infra-qdrant:6333-6334, infra-redis:6379, infra-db:5432, infra-n8n:5678, infra-litellm:4000, infra-langfuse-db:5432, infra-langfuse:3000, infra-grafana:3001
- remote LLM: 192.168.15.7:11434 (Ollama remoto compartilhado)
- core/agentes: founder-caretaker:9002, founder-architect:8100, founder-oracle:8101, founder-deus_ex_machina:8114, genysis-story:8001, person-researcher:8002, avatar-flynn:8090-8091
- sistema: program-accountant:9001, program-chronicler:9003, program-arbiter:9004, program-translator:9005, program-researcher:9006
- mundo: visual-minecraft-server:25565, visual-world-server:8200-8202, visual-dashboard:8203

Regras críticas:
- Zelador e Arquiteto = criação MANUAL, nunca automatizar
- Criação oficial: Pessoas via Arquiteto; Programas via Deus Ex Machina; ambos consultam o Oráculo antes da materialização
- ANTHROPIC_BASE_URL pode apontar para Blackbox.ai — intencional (Vigia de Tokens)
- Build context sempre na raiz do projeto (context: ..)
- Obsidian Nexus MCP: porta 22361 | Pessoal: 22360
- Nomenclatura canônica de compose: `nexus-core-infra`, `nexus-core`, `nexus-core-programs`, `nexus-world`, `nexus-onboarding`
- Startup obrigatória em sequência: infra → core → programs → world
- Para inferência do Nexus, usar Ollama remoto direto em `http://192.168.15.7:11434`.
- Topologia atual: sem containers `infra-ollama*` no `nexus-core-infra`; todo roteamento de modelo usa host remoto.
- Ao avaliar um modelo local, diferencie sempre cold start de warm start antes de concluir que o modelo é lento.
- Após `docker compose up -d --build`, validar readiness com polling de `GET /health` antes de enviar missões (`POST /missao`).
- Containers `infra-ollama`, `infra-ollama-code`, `infra-ollama-pull`, `infra-ollama-warmup`, `infra-ollama-code-pull` e `infra-ollama-code-warmup` foram removidos do stack canônico.
- Em modo local do Flynn, tokens reportados são telemetria de uso (prompt/completion/total), não custo financeiro.
- Em consultas do Flynn, a primeira fonte deve ser o corpus interno do Nexus (docs espelhados, Obsidian e Qdrant); só use fallback externo se não houver base local suficiente.
- Observação de operação atual: o `GET /health` do Flynn pode reportar `degradado` por timeout de checagem neural em runtime local, sem indicar queda dos fundadores.
### Checklist mínimo para todo agente pessoa

- [ ] Disco de propósito persistente disponível no startup.
- [ ] Auto-heal do disco ativo quando YAML estiver inválido.
- [ ] Logs de startup e fechamento com moldura visual e ícones por etapa.
- [ ] Identificação explícita de missão recebida, classificação e conclusão com ID.
- [ ] Classificação operacional em `deterministica`, `cognitiva` ou `ambigua` antes da execução.
- [ ] Fast-path aplicado para pedidos simples e triviais.
- [ ] Playbook operacional local carregado para rotinas repetitivas.
- [ ] Telemetria mínima de missão presente no retorno: `tempo_total_ms`, `tokens_info`, `tokens_breakdown`, `classificacao`, `workflow_candidates`.
- [ ] Retorno de execução real no `POST /missao` quando a missão for objetiva.
- [ ] Suporte a polling e/ou auditoria da última execução quando houver modo assíncrono.
- [ ] Envelope canônico de logs na API: `INICIO DA MISSAO` + `[TRACE]` + `[REQ]` com `missao="..."` + `[MISSION.TEXT]` + `[DONE]` + `FIM DA MISSAO`.
- [ ] Em agentes com CPF: presença explícita de `[MISSAO]`, `INICIO REAL DA EXECUCAO NEURAL`, `[PARALLEL]`, `[RESUMO]` e `FIM DA MISSAO`.
- [ ] Linha `[RESUMO]` do CPF com correlação completa: `cpf_id`, `api_id`, `classe`, `pipeline`, `nas`, `ciclos`, `tokens`, `tempo_ms`, `missao`.
- [ ] Logs compactos, sem verborragia de NAs, com prefixos consistentes por camada (`api`, `cpf`, `NAx`).
- [ ] Preferência por runtime local groundado antes de recorrer a LLM em health, observabilidade e diagnóstico simples.
```
