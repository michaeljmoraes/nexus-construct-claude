---
tags:
---
# Oráculo

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:8101` · **Modelo:** mistral-local · **Classe:** Fundador

Validador, analista e previsor. Certifica novos agentes e prevê trajetórias.
Validação obrigatória antes da materialização de qualquer agente.

## Responsabilidades

- Valida propósito, unicidade e necessidade de novos agentes
- Emite certificação ao final do onboarding (fase 5)
- Analisa trajetórias e prevê comportamentos

## Código

`agents/cosmology/oraculo/api.py`

## Testes

`tests/unit/test_oraculo_onboarding_certification.py`

## Fundadores relacionados

- [[01_AGENTES/fundadores/arquiteto]] — é consultado antes da criação
- [[01_AGENTES/fundadores/deus_ex_machina]] — coordena certificação de programas

## Protocolos

- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
