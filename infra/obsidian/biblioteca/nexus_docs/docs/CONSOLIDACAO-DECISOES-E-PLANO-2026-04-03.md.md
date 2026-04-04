---
origem: C:/dev/ai-projects/nexus-construct/docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md
tipo: md
indexado_em: nexus_knowledge
---
# Consolidação — Decisões e Plano de Execução (2026-04-03)

Status: Vigente
Data: 2026-04-03
Operador oficial: Delphus
Escopo: consolidar decisões operacionais, correções aplicadas e plano priorizado de execução

Referências canônicas:
- docs/RFC-DISCO-E-NOMENCLATURA.md
- docs/FLYNN-EXECUTION-MATRIX.md
- docs/NEXUS-IMPROVEMENTS-EXECUTION-PLAYBOOK.md
- docs/FLUXO-OFICIAL-CRIACAO-AGENTES.md
- docs/reports/nexus_implementation_detailed-analysis.md

---

## 1) O que foi decidido e já está consolidado

### 1.1 Nomenclatura canônica (sem regressão)

- Compose projects oficiais:
  - `nexus-core`
  - `nexus-core-system`
  - `nexus-world`
  - `nexus-onboarding`
- Padrão de containers em runtime: `type-name`
  - core: `infra-*`, `founder-*`, `person-*`
  - system: `program-*`
  - world: `visual-*`
  - onboarding: `person-agenteteste*`
- Nomes legados permanecem apenas como histórico documental.

### 1.2 Onboarding canônico

- Arquivo oficial: `infra/docker-compose-onboarding.yml`.
- Arquivo legado removido do fluxo: `infra/docker-compose-onboarding.yml`.
- Labels Docker Compose obrigatórios para agentes onboarding implantados pelo Zelador:
  - `com.docker.compose.project=nexus-onboarding`
  - `com.docker.compose.service=<service_slug>`
- Labels Nexus obrigatórios para identidade:
  - `nexus.kind=agent`
  - `nexus.domain=onboarding`
  - `nexus.agent_class=person`
  - `nexus.agent_name=<service_slug>`

### 1.3 Fluxo oficial de criação

- Pessoa: Flynn -> Arquiteto -> Oráculo -> Arquiteto -> Zelador -> onboarding (5 fases).
- Programa: Flynn -> DEM -> Oráculo -> DEM -> Arquiteto -> Zelador.
- Regra operacional crítica: criação (`/criar-agente`) e implantação (`/implantar-agente`) são etapas distintas e obrigatórias.

### 1.4 Estado de runtime consolidado

- Onboarding da faixa 5000 removido por decisão operacional.
- Estado canônico atual de onboarding:
  - `infra/docker-compose-onboarding.yml` com `services: {}`
  - `infra/onboarding_registry.json` com `{}`
- Stacks core e system rebuildadas e em execução com código atualizado.

---

## 2) Consolidação estratégica derivada do SVG

### 2.1 Fronteiras de domínio

- `core`: kernel civilizacional (fundadores + pessoas core + infra base).
- `system`: programas operacionais.
- `world`: visualização/execução de mundo.
- `onboarding`: ciclo transitório de validação para agentes de teste.
- Expansões futuras isoladas por stack dedicada: `biblioteca`, `pentest`, `vila-*`.

### 2.2 Portfólio de composes

Baseline permanente:
- `infra/docker-compose.yml` (`nexus-core`)
- `infra/docker-compose-system.yml` (`nexus-core-system`)
- `infra/docker-compose-world.yml` (`nexus-world`)

Baseline transitório:
- `infra/docker-compose-onboarding.yml` (`nexus-onboarding`)

Expansão sob demanda (não auto-start):
- `infra/docker-compose-biblioteca.yml` (`nexus-biblioteca`)
- `infra/docker-compose-pentest.yml` (`nexus-pentest`)
- `infra/docker-compose-vila-<slug>.yml` (`nexus-vila-<slug>`)

### 2.3 Política canônica de portas

- `3000-3999`: observabilidade e UI de apoio (ex.: Langfuse 3000, Grafana 3001)
- `4000-4999`: gateway/model-routing (ex.: LiteLLM 4000)
- `5000-5999`: onboarding transitório (`person-agenteteste*`)
- `8000-8099`: pessoas core
- `8100-8199`: fundadores
- `8200-8299`: mundo visual
- `9000-9099`: programas de sistema e guardiões operacionais
- Portas de infraestrutura já estabelecidas permanecem fixas: 5432, 5678, 6333/6334, 6379, 25565.

---

## 3) Plano consolidado por ondas (execução incremental)

## Onda A — Governança e compliance de configuração (não quebrante)

Objetivo:
- travar anti-regressão de labels, compose project e ranges de portas.

Entregas:
1. Validador de compliance para compose + runtime (labels, project, range de portas).
2. Checklist automático pós-deploy (inspect + health + registry).
3. Relatório em `docs/reports/` com status de conformidade por stack.

Critério de aceite:
- 100% dos serviços das stacks ativas aderentes aos labels canônicos.
- 0 serviço fora do range permitido do seu domínio.

## Onda B — Disc universal e continuidade para Programas

Objetivo:
- cumprir RFC sem quebrar APIs atuais.

Entregas:
1. `disc.yaml` mínimo para `contador`, `cronista`, `arbitro`, `tradutor`, `pesquisador`.
2. Módulo de continuidade NA9-lite para programas.
3. Testes unitários de schema, presença e continuidade.

Critério de aceite:
- 100% dos programas com Disc canônico e continuidade ativa.

## Onda C — Indexação/auditoria e preparação de expansão

Objetivo:
- rastreabilidade completa e prontidão para `biblioteca`/`pentest`/`vila-*`.

Entregas:
1. Indexação de snapshots de Disc em Qdrant (`nexus_discs`).
2. Relatório de cobertura por classe/domínio.
3. Dry-run de composes futuros com labels e ranges válidos.

Critério de aceite:
- consultas por classe/domínio com cobertura total e evidência versionada.

---

## 4) Backlog priorizado imediato (ação)

1. Implementar validador de compliance de portas/labels/compose project.
2. Rodar validação nas stacks ativas e publicar relatório em `docs/reports/`.
3. Adicionar gate de validação no fluxo do Zelador (pré-run + pós-run).
4. Abrir execução da Onda B (Disc de Programas) após Onda A estável.

---

## 5) Riscos e guardrails

Riscos principais:
- divergência entre padrão documental e runtime real
- regressão de compose project em onboarding
- crescimento de stacks sem isolamento de domínio

Guardrails vigentes:
- labels first, names later
- onboarding sempre com arquivo e project canônicos
- validação obrigatória por evidência (`inspect`, `health`, compose state)
- Flynn executa e delega com trilha auditável por fase

---

## 6) Definição de pronto desta consolidação

Esta consolidação é considerada pronta quando:

1. referência única para decisões e plano estiver publicada neste arquivo;
2. RFC, matriz e playbook permanecerem consistentes com este resumo;
3. backlog imediato estiver orientado para o validador de compliance (próxima entrega técnica).
