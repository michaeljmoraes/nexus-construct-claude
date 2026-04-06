# RFC — Autonomia por Tarefas, Skills e Disc

Status: Proposed
Data: 2026-04-06
Escopo: governança de autonomia operacional e de engenharia no Nexus
Operador oficial: Delphus
Agente executivo primário: Flynn

---

## 1. Objetivo

Definir um modelo canônico para autonomia do Nexus com três contratos:

1. Contrato de Tarefa (delegação rastreável)
2. Contrato de Skill (habilidades reutilizáveis e atribuíveis)
3. Extensão do Disc (propósito + continuidade + trabalho ativo)

A autonomia aqui é governada, auditável e progressiva. Não substitui a arquitetura atual; evolui a arquitetura atual.

---

## 2. Princípios

1. Flynn representa Delphus na execução interna, sob limites explícitos de segurança e governança.
2. Cada agente pode liderar ou ser liderado dependendo da missão.
3. Quem delega continua responsável pelo resultado final da missão.
4. O Disc é contrato de identidade e continuidade, não dump de histórico infinito.
5. Skills são patrimônio da civilização e podem ser atribuídas a agentes compatíveis.
6. Nenhuma autonomia bypassa os gates de validação já definidos no Nexus.

---

## 3. Contrato Canônico de Tarefa

### 3.1 Schema mínimo

Formato recomendado: YAML ou JSON interno com os campos abaixo.

- task_id: identificador único da tarefa
- parent_task_id: identificador da tarefa pai (opcional)
- root_task_id: identificador da raiz da missão
- mission_id: correlação com POST /missao
- title: resumo curto da tarefa
- description: descrição completa
- requested_by: agente solicitante
- owned_by: agente dono da tarefa
- delegated_to: agente executor atual (opcional)
- status: pending | in_progress | blocked | completed | failed | canceled
- priority: baixa | media | alta | critica
- required_skills: lista de skills requeridas
- provided_skills: lista de skills usadas na execução
- constraints: limites operacionais da tarefa
- acceptance_criteria: critérios objetivos de aceite
- evidence: artefatos gerados para auditoria
- feedback_to_requester: resumo de progresso/dificuldade para o solicitante
- blocker_reason: motivo do bloqueio (quando status=blocked)
- next_action: próxima ação planejada
- created_at: timestamp UTC
- updated_at: timestamp UTC
- due_at: prazo (opcional)

### 3.2 Regras de responsabilidade

1. requested_by define a intenção.
2. owned_by é responsável por concluir ou replanejar.
3. delegated_to executa etapa atual e devolve feedback.
4. Se delegated_to bloquear, retorna para owned_by com blocker_reason e evidence.
5. Nenhuma delegação remove responsabilidade de owned_by.

### 3.3 Regras de subtarefas

1. Toda subtarefa aponta para parent_task_id.
2. Subtarefas podem ser executadas em paralelo, mas a raiz conclui apenas quando todas subtarefas obrigatórias concluírem.
3. Em cancelamento da raiz, subtarefas não iniciadas devem ser canceladas.

---

## 4. Contrato Canônico de Skill

### 4.1 Definição

Skill é uma capacidade operacional reutilizável, validável e atribuível a múltiplos agentes.

### 4.2 Schema mínimo

- skill_id: identificador único da skill
- name: nome canônico
- version: versão semântica
- summary: objetivo da skill
- owner_agent: agente responsável pela manutenção da skill
- category: coding | infra | governance | memory | observability | world | onboarding
- input_contract: formato e validações de entrada
- output_contract: formato esperado de saída
- safety_class: low_risk | medium_risk | high_risk
- allowed_for_classes: founder | person | program (lista)
- forbidden_for_classes: classes proibidas (opcional)
- dependencies: serviços, bibliotecas, endpoints necessários
- tests_required: testes obrigatórios para validação
- validation_protocol: checklist de aprovação
- rollout_policy: canary | staged | full
- rollback_policy: como desfazer atribuição/uso
- status: draft | testing | validated | deprecated | revoked
- validated_by: agente(s) que aprovaram
- validated_at: timestamp UTC

### 4.3 Ciclo de vida de skill

1. Draft: skill proposta, sem atribuição.
2. Testing: skill executada em sandbox com evidências.
3. Validated: skill aprovada para atribuição.
4. Deprecated: skill mantida por compatibilidade, sem novas atribuições.
5. Revoked: skill removida por risco ou obsolescência.

### 4.4 Política de atribuição

1. Atribuir skill somente a agentes cujo Disc permita a capability.
2. Skills high_risk exigem aprovação explícita de governança (Oráculo + agente responsável de domínio).
3. Toda atribuição deve registrar evidência e versão da skill.

---

## 5. Extensão do Disc (sem romper o contrato atual)

A extensão abaixo é aditiva ao contrato universal de Disc já vigente.

### 5.1 Blocos novos recomendados

- active_work:
  - root_task_id
  - current_task_id
  - current_role: leader | executor | reviewer
  - current_status
  - current_blockers
  - next_checkpoint

- delegation_profile:
  - can_lead: true|false
  - can_be_led: true|false
  - max_parallel_tasks
  - escalation_targets

- skills_profile:
  - assigned_skills: lista de skill_id@version
  - preferred_skills
  - restricted_skills
  - last_skill_validation

- feedback_channel:
  - default_report_to
  - report_frequency
  - report_contract_version

### 5.2 Regra de tamanho e foco do Disc

1. O Disc mantém estado operacional vivo e resumido.
2. Histórico completo fica no Akáshico/logs/auditoria.
3. O Disc não deve armazenar payloads longos de evidência.

---

## 6. Modelo de Delegação Lider-Liderado

### 6.1 Estado por tarefa

Em uma tarefa, um agente assume um papel:

- leader: define direção, aceite e integra entrega final
- executor: realiza atividade técnica específica
- reviewer: valida conformidade e risco

O mesmo agente pode ser leader em uma tarefa e executor em outra.

### 6.2 Regra de feedback obrigatório

1. Todo executor deve enviar feedback estruturado ao leader.
2. Todo bloqueio deve conter blocker_reason, impacto e proposta de next_action.
3. Feedback deve atualizar o bloco active_work no Disc do executor e do leader.

---

## 7. Catálogo Inicial de Skills do Nexus

Lista inicial sugerida (baseada no estado atual do projeto):

1. skill.health_check
2. skill.disc_read_write
3. skill.mission_classification
4. skill.queue_clear
5. skill.agent_materialization
6. skill.agent_deployment
7. skill.purpose_validation
8. skill.code_generation
9. skill.code_patch
10. skill.compliance_audit
11. skill.obsidian_persistence
12. skill.qdrant_indexing

Observação: a existência da skill não implica atribuição automática.

---

## 8. Matriz Inicial de Atribuição (proposta)

### Founder

- Flynn: mission_classification, queue_clear, compliance_audit, code_patch (restrito), code_generation (restrito)
- Arquiteto: code_generation, agent_materialization, disc_read_write
- Zelador: agent_deployment, health_check, compliance_audit
- Oráculo: purpose_validation, compliance_audit
- DEM: governance/program alignment, compliance_audit

### Person

- Story/Researcher e demais pessoas: mission_classification, obsidian_persistence, disc_read_write
- code_generation/code_patch somente quando Disc permitir explicitamente e governança aprovar

### Program

- Programs de sistema: health_check, disc_read_write, compliance_audit (escopo restrito)
- code_generation/code_patch por padrão desabilitado

---

## 9. Endpoints futuros (proposta, sem implementação nesta RFC)

1. POST /tarefas
2. GET /tarefas/{task_id}
3. POST /tarefas/{task_id}/delegar
4. POST /tarefas/{task_id}/feedback
5. POST /skills
6. POST /skills/{skill_id}/validar
7. POST /skills/{skill_id}/atribuir
8. GET /skills/catalogo

Todos devem preservar correlação com mission_id e logs canônicos já vigentes.

---

## 10. Governança e Segurança

1. Restrições de host_exec atuais permanecem válidas.
2. Operações high_risk exigem dupla validação de governança.
3. Nenhuma mudança estrutural ignora gates de health, evidência e rollback.
4. Proibição de ações financeiras continua global.
5. Source of truth de Disc segue o contrato canônico do Nexus.

---

## 11. Roadmap de adoção

### Fase 1 — Contratos

1. Publicar schemas de Task e Skill.
2. Adicionar extensão de Disc em modo compatível.
3. Definir catálogo inicial e políticas de atribuição.

### Fase 2 — Observabilidade

1. Registrar task_id e parent_task_id no envelope de missão.
2. Expor estado de active_work no GET /disc.
3. Gerar relatório de delegação e bloqueios.

### Fase 3 — Execução controlada

1. Habilitar delegação por tarefa em Flynn e fundadores.
2. Validar skills em sandbox.
3. Atribuir skills por compatibilidade de Disc.

### Fase 4 — Autonomia progressiva

1. Expandir para pessoas e programas elegíveis.
2. Aplicar níveis de autonomia por risco.
3. Medir estabilidade por taxa de bloqueio, retrabalho e rollback.

---

## 12. Critérios de aceite desta RFC

1. Contratos de Task e Skill definidos e versionados.
2. Extensão do Disc documentada sem quebrar o schema atual.
3. Política de delegação leader/executor/reviewer definida.
4. Política de atribuição de skills por classe definida.
5. Roadmap com fases e gates explícitos.

---

## 13. Decisão de design

A autonomia do Nexus será orientada a tarefas e capabilities, com Flynn como executor primário da vontade de Delphus, sem quebrar fronteiras de domínio, governança de propósito e segurança operacional já estabelecidas.

---

## 14. Artefatos desta RFC

1. Contrato de Tarefa: `docs/contracts/task.schema.yaml`
2. Contrato de Skill: `docs/contracts/skill.schema.yaml`
3. Proposta de extensao de Disc para Flynn/Arquiteto/Zelador: `docs/PROPOSTA-EXTENSAO-DISC-FLYNN-ARQUITETO-ZELADOR.md`
4. Plano de execucao por sprints: `docs/PLANO-SPRINTS-AUTONOMIA-TAREFAS-SKILLS.md`
