# Checklist de Validacao do Log Canonico

Objetivo: validar de forma padronizada o ciclo completo de inicializacao e execucao de missao no modelo de log canonico.

Como usar:
- Para cada execucao, marcar Status como PASS ou FAIL.
- Registrar a evidencia textual do log (linha/chave observada).
- Em caso de FAIL, registrar acao corretiva e revalidar.

## 1) Boot do Processo

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 1.1 Processo iniciado | Started server process |  |  |
| 1.2 Startup aguardando | Waiting for application startup |  |  |
| 1.3 Startup concluido | Application startup complete |  |  |
| 1.4 Servidor escutando | Uvicorn running on http://0.0.0.0:<porta> |  |  |

## 2) Inicializacao Funcional do Agente

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 2.1 Abertura de bloco | Delimitador com === |  |  |
| 2.2 Identidade de boot | "<agente> inicializando" |  |  |
| 2.3 Carregamento de DNA | "Carregando DNA" |  |  |
| 2.4 Sincronizacao de proposito | "Sincronizando Disco de proposito" |  |  |
| 2.5 Playbook local | "Carregando playbook local" |  |  |
| 2.6 CPF e memoria | "Iniciando CPF e memoria" |  |  |
| 2.7 Bloco NEXUS INIT | "NEXUS AGENT INICIALIZANDO" |  |  |
| 2.8 System init completo | versao, DNA Lab, disco, Qdrant, Redis, CPF, ciclos |  |  |
| 2.9 Missao core | bloco "PROPOSITO / MISSAO CORE" |  |  |
| 2.10 Agente ativo | "AGENTE ATIVO E VIGILANTE" |  |  |
| 2.11 Prontidao final | "<agente> pronto" + runtime + telemetria + template |  |  |

## 3) Handshake Cognitivo

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 3.1 Modo LLM anunciado | "LLM mode: ..." no CPF |  |  |
| 3.2 Ordem correta | Linha de modo LLM antes da primeira missao |  |  |

## 4) Envelope Canonico de Missao (API)

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 4.1 Inicio da missao | "INICIO DA MISSAO" |  |  |
| 4.2 Trace inicial | "[API-<Agente>] [TRACE] api_id=..." |  |  |
| 4.3 Requisicao canonica | "[REQ]" com api_id, classe, pipeline, prioridade, missao_chars |  |  |
| 4.4 Missao integral begin | "[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN" |  |  |
| 4.5 Texto integral da missao | conteudo completo da missao entre begin/end |  |  |
| 4.6 Missao integral end | "[MISSION.TEXT] MISSAO_INTEGRAL_END" |  |  |
| 4.7 Fechamento de API | "[DONE]" com api_id, pipeline, tempo_ms, tokens, nas, cpf_id |  |  |
| 4.8 Fim da missao API | "FIM DA MISSAO" + trace final |  |  |

## 5) Envelope Canonico de Missao (CPF)

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 5.1 Correlacao inicial CPF | "[CPF-<Agente>] [MISSAO] cpf_id=... api_id=... classe=... pipeline=..." |  |  |
| 5.2 Portal de entrada | "PORTAL DE ENTRADA DA MISSAO" |  |  |
| 5.3 Missao recebida | "Missao Recebida [ID: ...]" |  |  |
| 5.4 Inicio neural | "INICIO REAL DA EXECUCAO NEURAL" |  |  |
| 5.5 Paralelismo de NAs | log de inicio dos NAs paralelos |  |  |
| 5.6 Conclusao dos NAs | logs de conclusao por NA com tempo/output |  |  |
| 5.7 Persistencia NA5 | "Missao persistida: Qdrant + Obsidian" |  |  |
| 5.8 Fim neural | "FIM DA EXECUCAO NEURAL" |  |  |
| 5.9 Resumo de missao | "RESUMO DA MISSAO" + linha [RESUMO] consolidada |  |  |
| 5.10 Fim da missao CPF | "FIM DA MISSAO" |  |  |

## 6) Telemetria Minima Obrigatoria

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 6.1 Tempo total | "Tempo total" |  |  |
| 6.2 Tokens | prompt/completion/total (ou equivalente) |  |  |
| 6.3 Ciclos | linha de ciclos tron (ou equivalente) |  |  |
| 6.4 Legado | linha de legado score (quando aplicavel) |  |  |

## 7) Rastreabilidade Ponta a Ponta

| Item | Evidencia esperada no log | Status | Acao corretiva |
|---|---|---|---|
| 7.1 api_id consistente na API | mesmo api_id no inicio e fim |  |  |
| 7.2 api_id consistente API/CPF | api_id da API igual ao api_id no CPF |  |  |
| 7.3 cpf_id consistente | cpf_id do CPF refletido no [DONE] da API |  |  |
| 7.4 Missao consistente | texto da API corresponde ao processado no CPF |  |  |

## 8) Criterio de Aceite

- PASS: todos os itens obrigatorios sem quebra de sequencia, com correlacao api_id/cpf_id e telemetria minima registrada.
- FAIL: ausencia de bloco obrigatorio, IDs inconsistentes, ou ausencia de fechamento [DONE]/[RESUMO].

## 9) Sinais de Atencao (nao bloqueantes)

- NA4 recorrente com output vazio.
- Gap anormal entre tempo_ms da API e tempo_ms do CPF.
- Divergencia de tokens/ciclos entre resumo CPF e done API.
- Dump verboso excessivo em ambiente de producao.

## 10) Registro da Execucao Validada

Preencher ao final de cada rodada:

- Data/hora:
- Agente:
- Endpoint validado:
- Resultado geral: PASS | FAIL
- Principais evidencias:
- Acoes corretivas aplicadas:
- Responsavel:
