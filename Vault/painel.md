# Painel

Conexoes: [[mapa-geral]] [[00_CIVILIZACAO/civilizacao]] [[01_AGENTES/agentes]] [[03_BIBLIOTECA/biblioteca]] [[04_INFRA/infraestrutura]]

## Fase Atual: 2 — Story Vivo
*Atualizado: 2026-04-11 | Ref: [docs/ESTADO-TECNICO-ATUAL.md](../docs/ESTADO-TECNICO-ATUAL.md)*

| Fase | Descrição | Status |
|------|-----------|--------|
| 0 | Pré-flight (config, Docker, models) | ✅ Concluída |
| 1 | Docker + serviços base (infra rodando) | ✅ Concluída |
| **2** | **Story vivo (primeiro agente respondendo)** | 🔄 **Em curso** |
| 3 | Egregor ativo (memória coletiva) | ⏳ Pendente |
| 4 | Zelador + Contador operacionais | ⏳ Pendente |
| 5 | Cosmologia completa + bootstrap automático | ⏳ Pendente |
| 6 | DNA Lab (geração de novos agentes) | ⏳ Pendente |
| 7 | Protocolo de Desafio (evolução) | ⏳ Pendente |
| 8+ | Vilas, negócios, escalada | ⏳ Pendente |

---

## Agentes Implementados

| Agente | Tipo | Modelo | Porta | Código | Teste |
|--------|------|--------|-------|--------|-------|
| zelador | fundador | mistral-local | 9002 | [api.py](../agents/cosmology/zelador/api.py) | — |
| arquiteto | fundador | mistral-local | 8100 | [api.py](../agents/cosmology/arquiteto/api.py) | [teste](../tests/unit/test_arquiteto_parity.py) |
| oraculo | fundador | mistral-local | 8101 | [api.py](../agents/cosmology/oraculo/api.py) | [teste](../tests/unit/test_oraculo_onboarding_certification.py) |
| deus_ex_machina | fundador | mistral-local | 8114 | [api.py](../agents/cosmology/deus_ex_machina/api.py) | [teste](../tests/unit/test_dem_operational_baseline.py) |
| story | pessoa | mistral:7b | 8001 | [api.py](../agents/story/api.py) | [teste](../tests/unit/test_story_operational_baseline.py) |
| researcher | pessoa | mistral:7b | 8002 | [api.py](../agents/researcher/api.py) | [teste](../tests/unit/test_researcher_operational_baseline.py) |
| flynn | pessoa | flynn-cpf | 8090 | [api.py](../agents/flynn/api.py) | [teste](../tests/unit/test_flynn_action_router.py) |
| calculadora | programa | mistral:7b | — | [api.py](../agents/programas/calculadora/api.py) | [teste](../tests/unit/test_calculadora_contract_and_matrix.py) |
| cronista | programa | mistral:7b | 9003 | [api.py](../agents/programas/cronista/api.py) | [teste](../tests/unit/test_program_continuity_phase3.py) |

---

## Próximos Passos Imediatos

Ref: [docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md](../docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md)

- [ ] **Onda A** — Implementar validador de compliance de labels/compose/portas em todos os serviços ativos
- [ ] **Onda A** — Checklist automático pós-deploy (inspect + health + registry) no Zelador
- [ ] **Onda A** — Publicar relatório de conformidade em `docs/reports/`
- [ ] **Onda B** — Criar `disc.yaml` mínimo para os 5 programas (contador, cronista, árbitro, tradutor, pesquisador)
- [ ] **Onda B** — Implementar módulo de continuidade NA9-lite para programas
- [ ] **Onda B** — Testes unitários de schema, presença e continuidade do Disc
- [ ] **Onda C** — Indexar snapshots de Disc no Qdrant (`nexus_discs`)
- [ ] **Onda C** — Dry-run de stacks futuras (biblioteca, pentest, vila-*)

---

## Sprints — Autonomia por Tarefas e Skills

Ref: [docs/PLANO-SPRINTS-AUTONOMIA-TAREFAS-SKILLS.md](../docs/PLANO-SPRINTS-AUTONOMIA-TAREFAS-SKILLS.md)

| Sprint | Foco | Entregáveis principais | Status |
|--------|------|------------------------|--------|
| 1 | Contratos e compatibilidade | schemas Task + Skill, normalizador Disc extendido, testes unitários | ⏳ Pendente |
| 2 | Fluxo de tarefa e feedback | API interna de tarefa, correlação mission_id/task_id, active_work no Disc | ⏳ Pendente |
| 3 | Registry e validação de Skills | catálogo versionado, ciclo draft→testing→validated, atribuição por classe/risco | ⏳ Pendente |
| 4 | Autonomia DISC integrada | roteamento por perfil DISC, skills em execução real, audit trail completo | ⏳ Pendente |

---

## Backlog Futuro

- Egregor ativo (Fase 3): memória coletiva em Qdrant, coleção compartilhada entre agentes
- Protocolo de Desafio (Fase 7): torneio LLM para evolução do CPF, árbitro como juiz
- Vilas de negócio (Fase 8+): unidades autônomas, cada uma com conjunto próprio de agentes — ref: [[00_CIVILIZACAO/negocios/arquitetura-negocios-e-vilas]]
- Catálogo de funções e tipos de negócio: 17 tipos mapeados — ref: [[00_CIVILIZACAO/negocios/catalogo-funcoes-e-matriz-negocios]]
