
### 2026-04-03 23:30 — flynn/zelador estabilizados em modo local (contribuicao)
**Missão:** Eliminar 404 de delegação, falso degradado e ambiguidade sobre tokens no Flynn em runtime local.
**Contribuição:** contrato canônico `POST /missao` no Zelador, `infra_status` ajustado para LiteLLM opcional no modo local, e resposta de missão com `tokens_info` + `tokens_breakdown`.
**Impacto:** missões determinísticas do Flynn voltaram a ciclo estável com telemetria auditável e sem regressão de governança.
**Registro detalhado:** `contribuicoes/2026-04-03-flynn-zelador-estabilizacao-local.md`

### 2026-04-03 23:30 — erro transitório de conexão pós-rebuild (erro_fertil)
**Missão:** Entender `Invoke-RestMethod: connection was closed unexpectedly` logo após rebuild.
**Erro fértil:** chamada de missão antes da readiness do serviço após `up -d --build`.
**Lição:** fazer polling de `GET /health` antes de `POST /missao` para evitar falso negativo operacional.
**Registro detalhado:** `erros_ferteis/2026-04-03-rebuild-readiness-connection-closed.md`

### 2026-04-03 22:40 — ollama local benchmark e baseline de latência (contribuicao)
**Missão:** Validar um stack local de Ollama com modelos usados pelo Flynn sem depender de LiteLLM para o fluxo local.
**Contribuição:** baseline geral `qwen2.5:7b`, comparação de latência com `deepseek-coder:6.7b`, `mistral:7b` e `phi3:mini`, e confirmação de que o fluxo local deve priorizar `infra-ollama` direto.
**Impacto:** futuras sessões passam a usar `qwen2.5:7b` como referência de resposta rápida e evitam regressões para providers com crédito externo.
**Registro detalhado:** `contribuicoes/2026-04-03-ollama-local-benchmark.md`

### 2026-04-03 22:40 — LiteLLM runtime antigo e fallback cobrando crédito (erro_fertil)
**Missão:** Descobrir por que o Flynn ainda tentava fallback externo e consumia crédito.
**Erro fértil:** o runtime do LiteLLM estava desatualizado ou não alinhado ao workspace atual.
**Lição:** para fluxo local, usar Ollama direto e sempre confirmar `ps + logs + inspect` antes de assumir que a configuração nova entrou.
**Registro detalhado:** `erros_ferteis/2026-04-03-litellm-runtime-antigo-e-fallback-cobrando-credito.md`

### 2026-04-03 22:00 — padronização de portas, nomes e inventário (contribuicao)
**Missão:** Consolidar a nomenclatura canônica e o inventário runtime atual da civilização.
**Contribuição:** projetos compose canônicos, porta-map por domínio, inventário dos containers ativos e lição anti-regressão persistida em docs + Obsidian.
**Impacto:** futuras sessões carregam a regra imediatamente e evitam reintrodução de `nexus-system`/`nexus-sistema`.
**Registro detalhado:** `cronologia/2026-04-03-padronizacao-portas-nomes-inventario.md`

### 2026-04-03 20:06 — compose onboarding canônico (contribuicao)
**Missão:** Eliminar regressão de nomenclatura/projeto compose no onboarding de agentes de teste.
**Contribuição:** arquivo canônico `docker-compose-onboarding.yml` + label obrigatório `com.docker.compose.project=nexus-onboarding` + `nexus.agent_class=person`.
**Impacto:** novas criações via Flynn/Arquiteto/Zelador nascem no projeto correto e sem ambiguidade operacional.
**Registro detalhado:** `egregor/contribuicoes/2026-04-03-compose-onboarding-canonico.md`

### 2026-04-03 18:05 — Protocolo de descarte consciente + onboarding (contribuicao)
**Missão:** Institucionalizar destino de agentes de teste e critério de graduação antes do Mundo.
**Contribuição:** Umbral dormente como destino padrão, Vazio para integridade crítica, onboarding obrigatório em 5 fases + Buddy ativo.
**Impacto:** Evita agentes órfãos ativos, preserva memória via Curator e reforça anti-fragmentação.
**Registro detalhado:** `egregor/contribuicoes/2026-04-03-protocolo-descarte-onboarding.md`


### 2026-04-03 17:16 — DNA Lab (erro_fertil)
**Missão:** Materializar e implantar agente de fase 6 com evidência real.
**Erro fértil:** sucesso textual sem materialização completa e sem container saudável.
**Lição:** criação e implantação são etapas distintas; validar host artifacts + container Up + `/health` 200.
**Registro detalhado:** `egregor/erros_ferteis/2026-04-03-dna-lab-paths-e-deploy.md`



### 2026-03-30 13:44 — oraculo (missao)
**Missão:** VALIDAR PROPÓSITO DO AGENTE:
Nome: the_curator
Propósito declarado: Guardar e indexar o conhecimento coletivo da civilizacao no Egregor
Contexto adici
**Resposta:** Avalie:
(1) O propósito é claro: true
Guardar e indexar o conhecimento coletivo da civilizacao no Egregor é um propósito claro e conciso.

(2) É único — não duplica outro agente existente: false
O pap
