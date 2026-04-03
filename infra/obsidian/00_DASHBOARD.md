# 🌐 Nexus Construct — Dashboard

> Atualizado automaticamente pelos agentes.

## Agentes Ativos

```dataview
TABLE agente, tipo, legado_score, ciclos_restantes, encarnacao
FROM "agentes"
WHERE file.name = "dna_snapshot"
SORT legado_score DESC
```

## Erros Férteis Recentes

```dataview
TABLE agente, data, file.name
FROM "egregor/erros_ferteis"
SORT data DESC
LIMIT 10
```

## Últimas Contribuições ao Egregor

```dataview
TABLE file.mtime, file.name
FROM "egregor/contribuicoes"
SORT file.mtime DESC
LIMIT 5
```
