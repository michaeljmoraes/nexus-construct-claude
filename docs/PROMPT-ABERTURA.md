# Prompt de Abertura — Nexus Construct (Cole no início de cada sessão)

```
Projeto: Nexus Construct — civilização de 32 agentes IA
Path: C:\dev\ai-projects\nexus-construct
OS: Windows 11 · Docker Desktop (WSL2) · Python 3.12 · Node 22

Fase atual: [FASE ATUAL]
Última coisa feita: [ÚLTIMA COISA FEITA]
Próximo passo: [PRÓXIMO PASSO]

Leia antes de qualquer ação:
- .claude/CLAUDE.md → regras e terminologia do projeto
- docs/ESTADO-TECNICO-ATUAL.md → o que está implementado

Stack ativa (docker ps | grep nexus):
- core/infra: infra-qdrant:6333-6334, infra-redis:6379, infra-db:5432, infra-n8n:5678, infra-litellm:4000, infra-langfuse-db:5432, infra-langfuse:3000, infra-grafana:3001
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
```
