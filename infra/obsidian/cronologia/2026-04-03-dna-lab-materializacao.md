# 2026-04-03 — DNA Lab: materialização e implantação real

## Evento
Missões de fase 6 estavam retornando sucesso textual, porém sem materialização consistente no host e sem container novo estável.

## Causa raiz
- Criação e implantação estavam desacopladas no fluxo, sem critério obrigatório de fechamento.
- Paths em container assumidos de forma rígida (`/agents`) em vez de resolução dinâmica.
- Nome Docker sem normalização para minúsculo.
- `api.py` do agente gerado podia depender de `cpf.py` ausente.
- Build de agente podia faltar `shared/` no contexto.

## Correções persistidas
- Arquiteto grava artefatos em path montado do host (`/app/agents`, fallback `/agents`).
- Zelador resolve paths dinamicamente (`/agents`, `/app/agents`, `/app/shared`) e normaliza nome Docker.
- DNA Lab só conclui com:
  1. arquivos em `agents/<nome>/`
  2. container `Up`
  3. `GET /health` 200

## Evidência
- `AgenteTest01` criado no host.
- Container `nexus-agentetest01` em execução na porta 5002.
- Health 200 validado.

## Regra de continuidade
Se houver resposta de planejamento sem materialização, executar fallback operacional:
Arquiteto `/criar-agente` → Zelador `/implantar-agente`.
