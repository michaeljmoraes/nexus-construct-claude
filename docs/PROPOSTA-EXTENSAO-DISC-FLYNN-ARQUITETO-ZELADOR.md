# Proposta de Extensao Minima de Disc (Flynn, Arquiteto, Zelador)

Status: Proposed
Data: 2026-04-06
Escopo: adicionar blocos de trabalho e skills sem quebrar o contrato atual

## 1. Objetivo

Adicionar uma extensao minima, aditiva e backward-compatible ao Disc dos 3 agentes centrais de execucao.

Agentes alvo:

1. Flynn
2. Arquiteto
3. Zelador

## 2. Blocos novos (comuns)

Os blocos abaixo devem ser adicionados ao Disc de cada agente:

1. active_work
2. delegation_profile
3. skills_profile
4. feedback_channel

## 3. Exemplo canonicamente minimo por bloco

```yaml
active_work:
  root_task_id: null
  current_task_id: null
  current_role: leader
  current_status: idle
  current_blockers: []
  next_checkpoint: startup

delegation_profile:
  can_lead: true
  can_be_led: true
  max_parallel_tasks: 3
  escalation_targets: []

skills_profile:
  assigned_skills: []
  preferred_skills: []
  restricted_skills: []
  last_skill_validation: null

feedback_channel:
  default_report_to: delphus
  report_frequency: on_state_change
  report_contract_version: "1.0"
```

## 4. Proposta por agente

### 4.1 Flynn

Recomendacoes especificas:

1. current_role padrao: leader
2. max_parallel_tasks inicial: 5
3. escalation_targets: [oraculo, delphus]
4. assigned_skills iniciais:
   - skill.mission_classification@1.0.0
   - skill.compliance_audit@1.0.0
   - skill.queue_clear@1.0.0

Snippet proposto:

```yaml
active_work:
  root_task_id: null
  current_task_id: null
  current_role: leader
  current_status: idle
  current_blockers: []
  next_checkpoint: startup

delegation_profile:
  can_lead: true
  can_be_led: true
  max_parallel_tasks: 5
  escalation_targets:
    - oraculo
    - delphus

skills_profile:
  assigned_skills:
    - skill.mission_classification@1.0.0
    - skill.compliance_audit@1.0.0
    - skill.queue_clear@1.0.0
  preferred_skills:
    - skill.code_patch@1.0.0
  restricted_skills:
    - skill.agent_deployment@1.0.0
  last_skill_validation: null

feedback_channel:
  default_report_to: delphus
  report_frequency: on_state_change
  report_contract_version: "1.0"
```

### 4.2 Arquiteto

Recomendacoes especificas:

1. current_role padrao: executor
2. max_parallel_tasks inicial: 3
3. escalation_targets: [oraculo, flynn]
4. assigned_skills iniciais:
   - skill.agent_materialization@1.0.0
   - skill.code_generation@1.0.0
   - skill.disc_read_write@1.0.0

Snippet proposto:

```yaml
active_work:
  root_task_id: null
  current_task_id: null
  current_role: executor
  current_status: idle
  current_blockers: []
  next_checkpoint: startup

delegation_profile:
  can_lead: true
  can_be_led: true
  max_parallel_tasks: 3
  escalation_targets:
    - oraculo
    - flynn

skills_profile:
  assigned_skills:
    - skill.agent_materialization@1.0.0
    - skill.code_generation@1.0.0
    - skill.disc_read_write@1.0.0
  preferred_skills:
    - skill.code_patch@1.0.0
  restricted_skills:
    - skill.agent_deployment@1.0.0
  last_skill_validation: null

feedback_channel:
  default_report_to: flynn
  report_frequency: on_state_change
  report_contract_version: "1.0"
```

### 4.3 Zelador

Recomendacoes especificas:

1. current_role padrao: executor
2. max_parallel_tasks inicial: 4
3. escalation_targets: [flynn, delphus]
4. assigned_skills iniciais:
   - skill.health_check@1.0.0
   - skill.agent_deployment@1.0.0
   - skill.compliance_audit@1.0.0

Snippet proposto:

```yaml
active_work:
  root_task_id: null
  current_task_id: null
  current_role: executor
  current_status: idle
  current_blockers: []
  next_checkpoint: startup

delegation_profile:
  can_lead: true
  can_be_led: true
  max_parallel_tasks: 4
  escalation_targets:
    - flynn
    - delphus

skills_profile:
  assigned_skills:
    - skill.health_check@1.0.0
    - skill.agent_deployment@1.0.0
    - skill.compliance_audit@1.0.0
  preferred_skills:
    - skill.queue_clear@1.0.0
  restricted_skills:
    - skill.code_generation@1.0.0
  last_skill_validation: null

feedback_channel:
  default_report_to: flynn
  report_frequency: on_state_change
  report_contract_version: "1.0"
```

## 5. Regras de compatibilidade

1. Nao remover campos existentes de Disc.
2. Nao trocar nomes de campos existentes.
3. Nao alterar schema_version atual na primeira adocao.
4. Loader deve aceitar ausencia dos novos blocos e preencher defaults.

## 6. Criterios de aceite

1. GET /disc continua funcional nos 3 agentes.
2. Startup nao falha com Disc antigo.
3. Startup normaliza Disc e preenche defaults dos novos blocos.
4. Missao pode atualizar active_work sem sobrescrever identidade e purpose.

## 7. Rollout sugerido

1. Flynn primeiro.
2. Arquiteto segundo.
3. Zelador terceiro.
4. Validar em onboarding/staging antes de propagar para demais agentes.
