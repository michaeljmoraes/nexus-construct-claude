# Arquiteto

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:8100` · **Modelo:** mistral-local · **Classe:** Fundador

Criador de agentes. Gera DNA, código e estrutura completa do DNA Lab.
Materializa arquivos; a implantação é responsabilidade do Zelador.

## Responsabilidades

- `POST /criar-agente` — gera artefatos: `dna.yaml`, `api.py`, `cpf.py`, `Dockerfile`
- Consulta o Oráculo para validar propósito antes de materializar
- Escreve artefatos em path montado do host (`/app/agents`)

## Código

`agents/cosmology/arquiteto/api.py`

## Testes

`tests/unit/test_arquiteto_parity.py`

## Fundadores relacionados

- [[01_AGENTES/fundadores/zelador]] — delega implantação ao Zelador
- [[01_AGENTES/fundadores/oraculo]] — consulta antes de criar

## Protocolos

- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
