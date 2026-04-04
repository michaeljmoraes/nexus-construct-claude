---
origem: C:/dev/ai-projects/nexus-construct/docs/SETUP-NOVO-PADRÃO-COMPOSES-2026-04-03.md
tipo: md
indexado_em: nexus_knowledge
---
# Setup Nexus Construct — Novo Padrão de Composes

**Data:** 2026-04-03  
**Operador:** Delphus  
**Status:** Implementado

## Reorganização de Docker Compose Files

O Nexus Construct foi reorganizado em **3 stacks separados** para melhor segregação de responsabilidades:

### 1. **nexus-core-infra** (Infraestrutura Compartilhada)
- **Arquivo:** `infra/docker-compose-core-infra.yml`
- **Projeto:** `nexus-core-infra`
- **Serviços:**
  - `infra-qdrant` (6333, 6334) — Vector DB
  - `infra-redis` (6379) — Cache & Pub/Sub
  - `infra-db` (5432) — PostgreSQL
  - `infra-n8n` (5678) — Orquestração
  - `infra-litellm` (4000) — Gateway LLM
  - `infra-langfuse-db` — PostgreSQL para Langfuse
  - `infra-langfuse` (3000) — Observabilidade LLM
  - `infra-grafana` (3001) — Dashboards

**Status:** Sempre rodar primeiro. Dependências para cores e programas.

---

### 2. **nexus-core** (Agentes Centrais)
- **Arquivo:** `infra/docker-compose.yml`
- **Projeto:** `nexus-core`
- **Serviços:**
  - **Fundadores (Cosmologia):**
    - `founder-zelador` (9002)
    - `founder-arquiteto` (8100)
    - `founder-oraculo` (8101)
    - `founder-deus_ex_machina` (8114)
  - **Agentes Pessoa (Casa Gryffindor):**
    - `genysis-story` (8001) — Adão do Nexus / Programa 01
    - `person-researcher` (8002)
    - `avatar-flynn` (8090-8091)

**Status:** Rodar após `nexus-core-infra`. Depende de serviços de infra.

---

### 3. **nexus-core-programs** (Programas de Sistema)
- **Arquivo:** `infra/docker-compose-core-programs.yml`
- **Projeto:** `nexus-core-programs`
- **Serviços:**
  - `program-accountant` (9001) — Contador
  - `program-chronicler` (9003) — Cronista
  - `program-arbiter` (9004) — Árbitro
  - `program-translator` (9005) — Tradutor
  - `program-researcher` (9006) — Pesquisador

**Status:** Rodar após `nexus-core-infra`. Depende de serviços de infra (não depende de core diretamente).

---

## Execução Correta do Startup

### Pré-requisitos
- Docker Desktop rodando com backend WSL2
- Network `nexus-network` criada (será criada pelo primeiro compose)
- `.env` configurado com secrets necessários

### Sequência de Startup

```powershell
# 1. Infraestrutura (DEVE SER PRIMEIRO — cria a rede)
cd c:\dev\ai-projects\nexus-construct
docker compose -f infra/docker-compose-core-infra.yml up -d

# Aguardar ~30s para todos os serviços ficarem prontos
Start-Sleep -Seconds 30

# 2. Agentes Centrais (Fundadores + Agentes Pessoa)
docker compose -f infra/docker-compose.yml up -d

# Aguardar ~20s para compilação e startup dos agentes
Start-Sleep -Seconds 20

# 3. Programas de Sistema (opcional, mas recomendado)
docker compose -f infra/docker-compose-core-programs.yml up -d

# 4. Verificar status geral
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### Verificação de Saúde Pós-Startup

```powershell
# Fundadores (em paralelo)
Invoke-WebRequest -Uri http://localhost:8100/health  # Arquiteto
Invoke-WebRequest -Uri http://localhost:8101/health  # Oráculo
Invoke-WebRequest -Uri http://localhost:8114/health  # Deus Ex Machina

# Agentes Pessoa
Invoke-WebRequest -Uri http://localhost:8001/health  # Story
Invoke-WebRequest -Uri http://localhost:8002/health  # Researcher
Invoke-WebRequest -Uri http://localhost:8090/health  # Flynn

# Programas (se iniciados)
Invoke-WebRequest -Uri http://localhost:9001/health  # Contador
Invoke-WebRequest -Uri http://localhost:9003/health  # Cronista
```

---

## Shutdown Correto

```powershell
# Reverso da sequência: programas → core → infra

# 1. Parar programas de sistema
docker compose -f infra/docker-compose-core-programs.yml down

# 2. Parar agentes centrais
docker compose -f infra/docker-compose.yml down

# 3. Parar infraestrutura (ÚLTIMO — libera a rede)
docker compose -f infra/docker-compose-core-infra.yml down
```

---

## Migração de Arquivos da Versão Anterior

### Removido
- `infra/docker-compose-system.yml` → **Substituído por** `infra/docker-compose-core-programs.yml`

### Criado
- `infra/docker-compose-core-infra.yml` — Novos serviços de infra (segregados do core)
- `infra/docker-compose-core-programs.yml` — Renomeação canonical de `docker-compose-system.yml`

### Modificado
- `infra/docker-compose.yml` — Removidos os serviços de infra; agora apenas fundadores + agentes pessoa

---

## Labels Canônicas

Todos os containers seguem as labels padro para rastreio operacional:

```yaml
labels:
  - nexus.kind=agent|infra  # Tipo de entidade
  - nexus.domain=core|programs|infra  # Domínio
  - nexus.layer=founders|persons|system  # Camada hierárquica
  - nexus.agent_class=founder|person|program  # Classe de agente (se agent)
  - nexus.agent_name=<name>  # Nome canônico da entidade (se agent)
  - nexus.operator=delphus  # Operador responsável
  - com.docker.compose.project=<project>  # Projeto compose canônico
  - com.docker.compose.service=<service>  # Nome do serviço canônico
```

---

## Troubleshooting

### Problema: Container não inicia em `nexus-core`
**Causa:** `nexus-core-infra` não iniciou.  
**Solução:** Verificar logs de infra com `docker logs infra-litellm`.

### Problema: `network nexus-network not found`
**Causa:** `nexus-core-infra` não foi executado primeiro.  
**Solução:** Executar `docker-compose-core-infra.yml` em primeiro lugar.

### Problema: Porta já em uso (ex: 8001)
**Causa:** Outro container da versão anterior ainda rodando.  
**Solução:** `docker stop <container_id>` e depois `docker compose up -d`.

### Problema: `/health` retorna 503 ou erro de conexão
**Causa:** Agente iniciou mas ainda configurando conexões com infra.  
**Solução:** Aguardar 30-60s e tentar novamente. Verificar logs com `docker logs <container_name>`.

---

## Environment Requerenciado

Verificar que `.env` contém:
- `LITELLM_MASTER_KEY=nexus_PrFowUHGxClg9IqespXKEJB7zihvtcAn`
- `NEXUS_FOUNDER_KEY=<valor_gerado_por_tools/generate_founder_key.py>`
- Credenciais de LLM providers (Anthropic, Blackbox, etc.)
- Segredos para Langfuse, Grafana, N8N (se necessário)

---

## Documentação Relacionada

- `.claude/CLAUDE.md` — Arquitetura completa e regras de engenharia
- `.github/copilot-instructions.md` — Instruções operacionais gerais
- `docs/ESTADO-TECNICO-ATUAL.md` — Status real do runtime
- `docs/PROMPT-ABERTURA.md` — Quick-start para nova sessão
