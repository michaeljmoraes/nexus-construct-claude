# Plano de Sprints — Autonomia por Tarefas, Skills e Disc

Status: Proposed
Data: 2026-04-06
Horizonte: 4 sprints

## 1. Objetivo

Implementar autonomia governada no Nexus, com foco em:

1. Delegacao por tarefa (ownership e feedback)
2. Skills reutilizaveis com validacao
3. Disc extendido para trabalho ativo e perfil de skills

## 2. Premissas

1. Sem quebra do contrato atual de /missao e /disc.
2. Sem alteracao estrutural de compose nesta trilha.
3. Validacao sempre com evidencias e rollback testado.

## 3. Sprint 1 — Contratos e Base de Compatibilidade

### Escopo

1. Publicar schemas canonicos de Task e Skill.
2. Implementar normalizador de Disc extendido (defaults aditivos).
3. Definir tipos de papel por tarefa: leader, executor, reviewer.

### Entregaveis

1. docs/contracts/task.schema.yaml
2. docs/contracts/skill.schema.yaml
3. adaptador de leitura/escrita de Disc com blocos novos opcionais
4. testes unitarios de schema e normalizacao

### Criterios de aceite

1. Disc antigo continua carregando sem erro.
2. Disc novo com extensao passa na validacao.
3. Testes unitarios verdes para parsing e defaults.
4. Nenhum endpoint existente muda contrato de resposta.

### Evidencias minimas

1. saida de testes unitarios
2. exemplos de Disc antigo e Disc novo aceitos

---

## 4. Sprint 2 — Fluxo de Tarefa e Feedback

### Escopo

1. Introduzir entidade Task em runtime (in-memory + persistencia leve).
2. Correlacionar mission_id com task_id e root_task_id.
3. Implementar update de active_work em Flynn, Arquiteto e Zelador.

### Entregaveis

1. API interna de tarefa (criar, delegar, feedback, bloquear, concluir)
2. envelope de log com task_id e parent_task_id
3. sincronizacao minima de active_work no Disc

### Criterios de aceite

1. Delegacao cria subtarefa com parent_task_id.
2. Executor bloqueado devolve feedback estruturado ao owner.
3. Owner mantem responsabilidade da tarefa raiz.
4. GET /disc mostra active_work consistente durante execucao.

### Evidencias minimas

1. logs com correlacao mission_id/task_id
2. testes de fluxo delegar -> feedback -> concluir

---

## 5. Sprint 3 — Registry e Validacao de Skills

### Escopo

1. Criar catalogo de skills versionado.
2. Implementar ciclo: draft -> testing -> validated.
3. Implementar atribuicao de skill por compatibilidade de classe e risco.

### Entregaveis

1. arquivo/servico de registry de skills
2. validadores de compatibilidade (classe, safety_class, dependencia)
3. atribuicao inicial para Flynn, Arquiteto e Zelador
4. trilha de auditoria de skill usage em missao

### Criterios de aceite

1. Skill nao validada nao pode ser atribuida em producao.
2. Skill high_risk exige dupla aprovacao de governanca.
3. Missao que requer skill nao atribuida falha com feedback claro.
4. Uso de skill atribuida aparece em evidence/provided_skills.

### Evidencias minimas

1. relatorio de skills por agente
2. testes de validacao de policy (allow/deny)

---

## 6. Sprint 4 — Autonomia Progressiva e Gates Operacionais

### Escopo

1. Habilitar autonomia progressiva por nivel de risco.
2. Introduzir gates operacionais por classe de tarefa.
3. Consolidar dashboard de delegacao, bloqueio e retrabalho.

### Entregaveis

1. politica de niveis de autonomia (L0-L4)
2. gates automaticos de health, testes e rollback por classe de mudanca
3. relatorio operacional de estabilidade da autonomia

### Criterios de aceite

1. Cada tarefa executada gera evidence completa.
2. Rollback testado para pelo menos uma tarefa high_risk.
3. Taxa de bloqueio e retrabalho monitorada por sprint.
4. Nenhuma violacao de policy de seguranca em host_exec.

### Evidencias minimas

1. relatorio de gates por tarefa
2. prova de rollback funcional
3. painel de metricas de autonomia

---

## 7. Metricas de sucesso

1. Taxa de conclusao de tarefas delegadas >= 85%.
2. Taxa de bloqueio sem feedback estruturado = 0%.
3. Cobertura de skills validadas por agente alvo >= 80%.
4. Regressao de health apos mudanca <= 2%.
5. Tempo medio de ciclo task root (P50) reduzido sprint a sprint.

## 8. Riscos e mitigacao

1. Risco: acoplamento excessivo entre task engine e endpoint /missao.
   Mitigacao: camada adaptadora e contratos versionados.
2. Risco: inflacao de Disc com historico extenso.
   Mitigacao: Disc guarda estado vivo; historico vai para auditoria.
3. Risco: atribuicao indevida de skill high_risk.
   Mitigacao: validacao dupla + trilha obrigatoria de evidence.

## 9. Ordem de implementacao recomendada

1. Sprint 1 completo antes de qualquer automacao de runtime.
2. Sprint 2 com rollout em Flynn -> Arquiteto -> Zelador.
3. Sprint 3 com 3 skills piloto:
   - skill.mission_classification
   - skill.agent_materialization
   - skill.health_check
4. Sprint 4 somente apos estabilidade dos 3 primeiros.
