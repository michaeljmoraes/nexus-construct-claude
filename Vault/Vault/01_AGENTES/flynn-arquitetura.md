# Arquitetura do Flynn

Conexoes: [[01_AGENTES/pessoas/flynn]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

## Visão Geral

O Flynn é o orquestrador autônomo do Nexus. Combina:

- API FastAPI para entrada, estado e controle operacional
- CPF LangGraph para raciocínio e decisão
- Memória vetorial em Qdrant (Akáshico + leitura do Egregor)
- Memória longa em Obsidian
- Tracing em Langfuse
- Emissão de eventos para o mundo visual via WorldBridge
- Painel próprio de observabilidade (`:8091`)

Avalia o estado do Nexus, toma decisões estratégicas e delega para os agentes corretos
sem violar limites de responsabilidade dos outros containers.

## Contratos principais

- `POST /missao` — recebe e executa uma missão
- `GET /health` — status e telemetria

## Relacionamentos

- [[01_AGENTES/fundadores/arquiteto]] — delega criação de Agente Pessoa
- [[01_AGENTES/fundadores/deus_ex_machina]] — delega criação de Programa
- [[01_AGENTES/fundadores/oraculo]] — valida antes de criar
- [[02_EGREGOR/egregor]] — lê e escreve memória coletiva

## Documentação complementar

- [[01_AGENTES/flynn-matriz-execucao]]
- [[04_INFRA/rfcs/rfc-autonomia-tarefas-skills-disco]]
