---
origem: C:/dev/ai-projects/nexus-construct/docs/FLUXO-OFICIAL-CRIACAO-AGENTES.md
tipo: md
indexado_em: nexus_knowledge
---
# Fluxo Oficial de Criação de Agentes — Nexus Construct

Data: 2026-04-03
Status: Vigente
Escopo: criação de Agente Pessoa e Agente Programa na perspectiva do Flynn

---

## 1) Princípio geral

O Flynn não materializa agentes diretamente. Ele identifica a necessidade e encaminha a solicitação ao responsável correto:

- **Agente Pessoa**: Flynn solicita ao **Arquiteto**
- **Agente Programa**: Flynn solicita ao **Deus Ex Machina**

Em ambos os casos, a validação de propósito é feita pelo **Oráculo** antes da criação ser materializada.

---

## 2) Fluxo oficial — Agente Pessoa

1. Flynn detecta a necessidade de um novo Agente Pessoa.
2. Flynn envia a solicitação ao **Arquiteto**.
3. O **Arquiteto** consulta o **Oráculo** para validar propósito, unicidade e necessidade.
4. Se o Oráculo aprovar, o **Arquiteto** materializa o agente.
5. O **Arquiteto** solicita ao **Zelador** a implantação.
6. O **Zelador** faz build, sobe o container e confirma saúde.
7. O Flynn acompanha o onboarding obrigatório:
   - Nascimento
   - Despertar
   - Treinamento
   - Teste Smith
   - Certificação
8. Após 5/5 fases e Buddy ativo, o agente passa a operar no Mundo.

---

## 3) Fluxo oficial — Agente Programa

1. Flynn detecta a necessidade de um novo Programa.
2. Flynn envia a solicitação ao **Deus Ex Machina**.
3. O **Deus Ex Machina** consulta o **Oráculo** para validar propósito, unicidade e necessidade.
4. Se o Oráculo aprovar, o **Deus Ex Machina** solicita ao **Arquiteto** a materialização.
5. O **Arquiteto** gera os artefatos do Programa.
6. O **Arquiteto** solicita ao **Zelador** a implantação.
7. O **Zelador** faz build, sobe o container e confirma saúde.
8. O **Deus Ex Machina** acompanha o diagnóstico funcional e o alinhamento do Programa ao propósito aprovado.

---

## 4) Responsabilidades de diagnóstico

### Diagnóstico técnico

Responsável: **Zelador**

- container `Up`
- `GET /health` 200
- logs sem erro crítico
- build e deploy concluídos

### Diagnóstico de propósito

Responsável: **Oráculo**

- propósito claro
- propósito único
- propósito necessário
- compatibilidade com o momento da civilização

### Diagnóstico operacional de Programas

Responsável: **Deus Ex Machina**

- acompanha se o Programa continua alinhado ao propósito aprovado
- recebe alertas do Oráculo
- decide correções, reinício ou evolução

### Teste adversarial / resiliência

Responsável: **Smith**

- não é o validador normal de endpoint
- atua como teste de estresse e resistência
- aparece principalmente em onboarding e cenários de proteção

---

## 5) Regra de bloqueio

Se o Oráculo reprovar o propósito:

- a criação é interrompida
- não há materialização
- não há implantação

Se o Zelador reprovar o deploy:

- a criação permanece incompleta
- a correção retorna ao Arquiteto ou ao Deus Ex Machina, conforme o tipo de agente

---

## 6) Resumo operacional

- **Pessoa**: Flynn → Arquiteto → Oráculo → Arquiteto → Zelador → onboarding
- **Programa**: Flynn → Deus Ex Machina → Oráculo → Deus Ex Machina → Arquiteto → Zelador → diagnóstico operacional

---

## 7) Observação final

Para fins de governança, o Oráculo continua sendo o guardião do propósito. O Flynn apenas inicia a demanda; quem carrega a validação formal até a criação é o responsável do domínio.

---

## 8) Regra canônica de compose no onboarding (anti-regressão)

Para qualquer agente de teste criado no fluxo Flynn → Arquiteto → Zelador:

- Arquivo canônico do onboarding: `infra/docker-compose-onboarding.yml`
- Nome interno do compose: `name: nexus-onboarding`
- Labels obrigatórios no container implantado via Zelador:
   - `com.docker.compose.project=nexus-onboarding`
   - `com.docker.compose.service=<service_slug>`
- Labels Nexus para identidade:
   - `nexus.kind=agent`
   - `nexus.domain=onboarding`
   - `nexus.agent_class=person`
   - `nexus.agent_name=<service_slug>`

Checklist mínimo pós-implantação:
1. `docker inspect <container>` confirma `com.docker.compose.project=nexus-onboarding`
2. `GET /health` retorna 200
3. entrada correspondente atualizada em `infra/onboarding_registry.json`