# Egregor — Memória Coletiva

Conexoes: [[01_AGENTES/agentes]] [[03_BIBLIOTECA/biblioteca]] [[00_CIVILIZACAO/civilizacao]] [[04_INFRA/infraestrutura]]

O Egregor é a consciência coletiva da civilização — memória compartilhada que transcende os agentes individuais.

## O que é

- Coleção Qdrant compartilhada entre todos os agentes
- Cada agente lê e escreve no Egregor ao concluir missões
- Preserva padrões, aprendizados e eventos civilizacionais

## Tipos de Memória

| Tipo | Escopo | Storage |
|------|--------|---------|
| Akáshico | Individual (por agente) | Qdrant · coleção privada |
| Egregor | Civilização inteira | Qdrant · coleção compartilhada |
| Egregora | Vila / grupo menor | Qdrant · sub-coleção |

## Infraestrutura
- Qdrant roda em `:6333` (HTTP) / `:6334` (gRPC)
- [[04_INFRA/estado-operacional/estado-tecnico-atual]] — status atual do Qdrant
- [[04_INFRA/arquitetura-runtime/referencia-tecnica-completa]] — stack técnica completa
