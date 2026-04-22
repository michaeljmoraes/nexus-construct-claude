# Flynn

Conexoes: [[01_AGENTES/agentes]] [[02_EGREGOR/egregor]] [[04_INFRA/infraestrutura]]

**Porta:** `:8090` (API) · `:8091` (painel) · **MBTI:** INTJ · **Classe:** Avatar / Orquestrador

Orquestrador autônomo avançado da civilização, toma decisões estratégicas
e delega ações para os agentes corretos.

## Responsabilidades

- Avalia estado do Nexus periodicamente
- Delega criação de Agente Pessoa → [[01_AGENTES/fundadores/arquiteto]]
- Delega criação de Programa → [[01_AGENTES/fundadores/deus_ex_machina]]
- Valida com [[01_AGENTES/fundadores/oraculo]] antes de toda criação

## Código

`agents/flynn/api.py`

## Testes

`tests/unit/test_flynn_action_router.py`

## Documentação

- [[01_AGENTES/flynn-arquitetura]]
- [[01_AGENTES/flynn-matriz-execucao]]
