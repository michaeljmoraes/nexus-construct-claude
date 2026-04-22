# Tabelas Normalizadas - DNA, Custos e Neurociencia

Conexoes: [[03_BIBLIOTECA/biblioteca]] [[00_CIVILIZACAO/neuro/neurociencia-fundacional]] [[04_INFRA/estado-operacional/estado-tecnico-atual]]

## Tabela DNA Base (Exemplo Canonico)

| Campo | Valor Exemplo | Observacao |
|---|---|---|
| nome | story | Identidade do agente |
| classe | pessoa | pessoa, fundador ou programa |
| casa | gryffindor | alinhamento comportamental |
| mbti | ENFP | perfil cognitivo |
| disc | I | estilo de interacao |
| cpf_modelo_inicial | qwen2.5:7b | baseline local |
| encarnacao_atual | 1 | ciclo de vida |
| ciclos_totais | 1000 | capacidade de operacao |
| ciclos_restantes | 1000 | saldo operacional |
| legado_score | 0.0 | impacto acumulado |

## Tabela Custos Operacionais (Referencia)

| Componente | Tipo de Custo | Unidade | Observacao |
|---|---|---|---|
| Ollama local | Infra local | runtime | sem custo por token |
| LiteLLM gateway | Infra compartilhada | servico | roteamento e governanca |
| Qdrant | Armazenamento vetorial | colecao | egregor e akashico |
| Langfuse | Observabilidade | evento/trace | auditoria operacional |
| Docker Compose | Orquestracao | stack | separacao por dominios |

## Tabela NeuroAgentes (NA1-NA7)

| NA | Papel | Funcao Principal | Execucao |
|---|---|---|---|
| NA1 | CPF/Alma | sintese e identidade | LLM |
| NA2 | Tecnico | analise tecnica e codigo | LLM |
| NA3 | Intuitivo | padroes e criatividade | LLM |
| NA4 | Emocional | empatia e cultura | LLM |
| NA5 | Memoria | recuperacao e persistencia | LLM + Qdrant |
| NA6 | Executor | plano e acao | LLM |
| NA7 | Primitivo | guardrails e seguranca | regras |
