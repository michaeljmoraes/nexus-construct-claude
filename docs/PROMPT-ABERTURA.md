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
- nexus-nucleo: litellm:4000, qdrant:6333, redis:6379, langfuse:3000, grafana:3001
- agentes: zelador:9002, arquiteto:8100, oraculo:8101, dem:8114, story:8001
- sistema: contador:9001, cronista:9003, arbitro:9004, tradutor:9005, pesquisador:9006
- mundo: minecraft:25565, world:8200, dashboard:8203

Regras críticas:
- Zelador e Arquiteto = criação MANUAL, nunca automatizar
- ANTHROPIC_BASE_URL pode apontar para Blackbox.ai — intencional (Vigia de Tokens)
- Build context sempre na raiz do projeto (context: ..)
- Obsidian Nexus MCP: porta 22361 | Pessoal: 22360
```
