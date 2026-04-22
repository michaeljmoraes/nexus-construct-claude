# Plano de Validação — Criação de Novos Agentes

Data: 2026-04-03  
Status: Vigente  
Escopo: garantir que os agentes necessários para criar novos agentes estejam ativos e que o fluxo complete com evidência técnica e de propósito

---

## 1) Objetivo

Garantir que nenhuma criação de agente (Pessoa ou Programa) seja executada sem:

1. pré-requisitos de agentes-orquestradores ativos;
2. validação de propósito pelo Oráculo;
3. implantação técnica validada pelo Zelador;
4. evidências mínimas de conclusão.

---

## 2) Agentes necessários por tipo de criação

### 2.1 Agente Pessoa

Obrigatórios:

- Flynn (inicia solicitação)
- Arquiteto (materializa)
- Oráculo (valida propósito)
- Zelador (implanta e valida saúde)

### 2.2 Agente Programa

Obrigatórios:

- Flynn (inicia solicitação)
- Deus Ex Machina (governa solicitação de Programas)
- Oráculo (valida propósito)
- Arquiteto (materializa)
- Zelador (implanta e valida saúde)

---

## 3) Pré-check obrigatório (antes de qualquer criação)

Para cada agente obrigatório, validar health endpoint:

- Flynn: `GET /health`
- Arquiteto: `GET /health`
- Oráculo: `GET /health`
- Zelador: `GET /health`
- Deus Ex Machina (somente Programas): `GET /health`

Regra:

- Se qualquer obrigatório estiver `down`, a criação deve ser bloqueada.

---

## 4) Fluxo validado por tipo

### 4.1 Pessoa

1. Flynn abre solicitação para Arquiteto.
2. Arquiteto consulta Oráculo para validação de propósito.
3. Oráculo aprova/reprova.
4. Se aprovado, Arquiteto materializa artefatos.
5. Arquiteto aciona Zelador para implantação.
6. Zelador valida runtime e health.
7. Flynn registra resultado e inicia trilha de onboarding.

### 4.2 Programa

1. Flynn abre solicitação para Deus Ex Machina.
2. DEM consulta Oráculo para validação de propósito.
3. Oráculo aprova/reprova.
4. Se aprovado, DEM solicita materialização ao Arquiteto.
5. Arquiteto gera artefatos do Programa.
6. Arquiteto aciona Zelador para implantação.
7. Zelador valida runtime e health.
8. DEM valida diagnóstico operacional contínuo.

---

## 5) Gates de validação (checklist de conclusão)

Uma criação só pode ser marcada como concluída quando todos os itens abaixo forem verdadeiros:

1. **Gate de Dependências**
   - Todos os agentes obrigatórios do fluxo estavam `up` no momento da criação.

2. **Gate de Propósito**
   - Oráculo retornou aprovação explícita (`aprovado=true` ou equivalente semântico documentado).

3. **Gate de Materialização**
   - Artefatos criados em `agents/<nome>/` (ou caminho canônico da classe).
   - Arquivos mínimos: `api.py`, `requirements.txt`, `Dockerfile`, `dna.yaml` (quando aplicável), `disc.yaml` (Programas).

4. **Gate de Implantação**
   - Container criado e em status `Up`.
   - Porta esperada mapeada.

5. **Gate de Saúde**
   - `GET /health` retorna HTTP 200.

6. **Gate de Registro**
   - Registro operacional gravado (cronologia/egregor/docs de estado técnico conforme política vigente).

7. **Gate de Observabilidade (Langfuse)**
   - Agente criado inicia com `LANGFUSE_HOST` configurado.
   - Se `LANGFUSE_PUBLIC_KEY` e `LANGFUSE_SECRET_KEY` estiverem presentes no runtime, startup deve registrar tracing ativo.
   - Missão de teste pós-criação deve ser rastreável no Langfuse (nome de trace `missao_<agente>` ou equivalente do CPF).

---

## 6) Regras de bloqueio

Bloquear imediatamente se:

- Oráculo reprovar propósito;
- Zelador não conseguir implantar;
- health não retornar 200;
- algum agente obrigatório estiver indisponível.

Ação de fallback:

- Pessoa: retorno para Arquiteto com motivo e nova proposta de propósito/contexto.
- Programa: retorno para DEM com motivo; DEM decide reavaliação com Oráculo ou cancelamento.

---

## 7) Responsáveis por diagnóstico

- Diagnóstico técnico: **Zelador**
- Diagnóstico de propósito: **Oráculo**
- Diagnóstico operacional de Programas: **Deus Ex Machina**
- Teste adversarial/resiliência: **Smith** (não substitui diagnóstico técnico padrão)

---

## 8) Evidências mínimas por criação

Para auditoria, anexar:

1. snapshot de health dos agentes obrigatórios pré-criação;
2. resposta de validação do Oráculo;
3. lista de artefatos gerados no workspace;
4. status de container após deploy;
5. resposta de `GET /health` do novo agente;
6. registro final (sucesso/falha + motivo + responsável).

---

## 9) Critério de qualidade do processo

Meta operacional recomendada:

- taxa de criação concluída com todos os gates >= 95%;
- 0 criação marcada como sucesso sem health 200;
- 100% das criações com evidência completa em registro.

---

## 10) Próximo passo recomendado

Implementar um endpoint único de pré-validação (preflight) para o Flynn, que retorne:

- dependências `up/down` por tipo de agente;
- status de bloqueio;
- rota recomendada (Arquiteto para Pessoa, DEM para Programa);
- checklist pendente antes de liberar criação.