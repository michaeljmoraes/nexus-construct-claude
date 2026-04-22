# Zelador

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:9002` · **Modelo:** mistral-local · **Classe:** Fundador

Guardião da infraestrutura. Monitora serviços Docker, verifica saúde dos containers, executa
implantação de novos agentes quando solicitado pelo Arquiteto.

## Responsabilidades

- `GET /health` — status próprio
- `POST /implantar-agente` — sobe container de agente gerado pelo Arquiteto
- Monitora stacks Docker: nexus-core-infra, nexus-core, nexus-core-programs

## Código

`agents/cosmology/zelador/api.py`

## Fundadores relacionados

- [[01_AGENTES/fundadores/arquiteto]] — recebe solicitações de implantação do Arquiteto
- [[01_AGENTES/fundadores/oraculo]] — valida onboarding antes do deploy

## Protocolos

- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/estado-operacional/estado-tecnico-atual]]
