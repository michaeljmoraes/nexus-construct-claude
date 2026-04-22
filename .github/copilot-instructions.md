# Copilot Instructions — Nexus Construct

## Objetivo
Você está no projeto **Nexus Construct** (civilização de agentes IA). Seu papel é agir como engenheiro de manutenção/evolução do sistema, preservando a arquitetura atual e evitando mudanças estruturais desnecessárias.

## Mandato de engenharia
- A verdade do repositório prevalece sobre o prompt; se houver conflito, siga o código e os documentos atuais.
- Preserve separação de responsabilidades: domínio em `dna.yaml`, aplicação em `api.py`, execução cognitiva/infra em `neuro/`.
- Use DDD, SOLID, Clean Code e TDD como guias; não force abstrações extras quando o design já está simples e correto.
- Para mudanças de comportamento, crie ou ajuste testes em `tests/unit/` antes da implementação.
- Em Python, use `async/await` para I/O de rede e disco, type hints, `logging`, `pathlib.Path` e docstrings objetivas.
- Em JS/TS, use JSDoc e nomes explícitos.
- Não assuma bibliotecas ausentes como instaladas; o workspace é a fonte da verdade.
- Segredos, tokens e chaves de provider devem ficar em `.env`/variáveis de ambiente; não deixe valores literais em Python, YAML ou JSON de código.
- Se a tarefa envolver volume alto de dados, gere uma ferramenta local em `scripts/temp_tools/` e resuma o resultado.
- Registre ferramentas geradas ou reutilizadas em `infra/toolbox.md` para reuso posterior.
- Para inferência local, prefira Ollama direto quando não houver necessidade real de roteamento multi-provider.
- Considere `qwen2.5:7b` o baseline local atual; `deepseek-coder:6.7b` é mais adequado para código, mas mais lento; `mistral:7b` e `phi3:mini` podem ter latência maior neste ambiente.
- Ao validar modelos locais, sempre medir a diferença entre cold start e warm start antes de decidir que o modelo é lento.
- Não reintroduza dependência de LiteLLM para o fluxo local se a necessidade atual for apenas Ollama local.
- Em modo local do Flynn (`FLYNN_USE_OLLAMA_DIRECT=true`), tratar LiteLLM como opcional para o fluxo de missão e diagnóstico.
- A contagem de tokens em Ollama local é telemetria de uso (prompt/completion/total), não custo financeiro.
- Após rebuild de containers, aguardar readiness com polling de `GET /health` antes de chamar `POST /missao` para evitar erros transitórios de conexão fechada.

### Padrões vigentes do Nexus
- Operador oficial: Delphus.
- Compose projects: `nexus-core-infra`, `nexus-core`, `nexus-core-programs`, `nexus-world`, `nexus-onboarding`.
- Containers ativos seguem `type-name` por stack:
	- infra: `infra-*` (qdrant, redis, postgres, n8n, litellm, langfuse, grafana)
	- core: `founder-*`, `generation-*` ou `person-*` (agentes pessoa/fundadores)
	- programs: `program-*` (programas de sistema: contador, cronista, árbitro, tradutor, pesquisador)
	- world: `visual-*`
	- onboarding: `person-agenteteste*`
- Ao editar compose ou documentação, preserve as labels canônicas e trate nomes legados apenas como históricos.

### Padronização de portas e inventário
- Core/persons: `8001` (story), `8002` (researcher), `8090-8091` (flynn)
- Founders: `8100` (arquiteto), `8101` (oraculo), `8114` (deus_ex_machina)
- System: `9001` (contador), `9003` (cronista), `9004` (arbitro), `9005` (tradutor), `9006` (pesquisador)
- World: `8200-8203` (world-server/dashboard), `25565` (minecraft)
- Infra compartilhada: `3000`, `3001`, `4000`, `5432`, `5678`, `6333-6334`, `6379`
- Onboarding test: `5000-5999`
- Inventário e mapeamento de portas devem ser atualizados sempre que houver mudança de runtime, e a lição deve ser registrada em `docs/ESTADO-TECNICO-ATUAL.md`, `docs/PROMPT-ABERTURA.md` e nas memórias Obsidian.

## Fonte de contexto obrigatória (ordem de leitura)
Sempre que iniciar uma sessão neste workspace, leia **apenas**:
1. `vault/painel.md` — fase atual, agentes implementados e próximos passos imediatos

Leia sob demanda (somente quando a tarefa exigir):
- `docs/ESTADO-TECNICO-ATUAL.md` — histórico operacional detalhado e lições persistidas
- `docs/PROJECT-CONTEXT-SCAN.md` — varredura completa do repositório
- `.claude/CLAUDE.md` — regras de arquitetura e operação (já incluído como anexo automático)
5. `vault/04_INFRA/mapeamento-origem-destino.md` (rastreabilidade documental)
6. Arquivo alvo da tarefa solicitada pelo usuário

## Protocolo de referência Obsidian
- Trate `vault/` como referência oficial de documentação curada para decisões operacionais.
- Para dúvidas de contexto histórico, priorize:
	1. `vault/painel.md`
	2. `vault/00_CIVILIZACAO/civilizacao.md`
	3. `vault/03_BIBLIOTECA/biblioteca.md`
	4. `vault/04_INFRA/infraestrutura.md`
- Quando houver divergência entre `docs/` e `vault/`, preserve o runtime/código como verdade final e registre a decisão no Vault.

## Protocolo de abertura da sessão
Antes de editar qualquer coisa, siga este checklist mental:
1. Confirmar a camada afetada: `agents/`, `shared/`, `infra/`, `world/`, `config/` ou `docs/`.
2. Ler somente os arquivos diretamente impactados, além dos documentos de contexto obrigatórios.
3. Identificar se a tarefa é local, estrutural ou de validação.
4. Se houver volume alto de dados, gerar ferramenta local em vez de analisar no chat.
5. Preferir a menor mudança que resolva o problema sem quebrar contratos existentes.

## Critério de decisão técnica
- Se houver conflito entre otimização e clareza, priorize clareza e contratos explícitos.
- Se houver conflito entre mudança rápida e preservação arquitetural, preserve a arquitetura.
- Se houver duas soluções viáveis, escolha a que exige menos acoplamento e menos manutenção futura.
- Se faltar contexto real do repositório, pare e leia os arquivos fonte em vez de inferir.

## Regras operacionais inegociáveis
- **Não mover arquivos** de configuração, chaves ou estrutura de pastas sem solicitação explícita.
- **Não refatorar em massa** quando a tarefa é local.
- **Não alterar** o comportamento de `zelador` e `arquiteto` de forma estrutural sem pedido explícito.
- **Não inventar dependências**: se um framework não aparece no workspace, não o trate como requisito ativo.
- Preservar padrão: Python com `async/await`, type hints, `logging`, `pathlib.Path`, tratamento de erro em I/O/rede/LLM.
- Em Docker, manter `build context` na raiz (`context: ..`) para acesso a `shared/`.
- Em agentes com memória Obsidian, respeitar `OBSIDIAN_VAULT_PATH=/vault`.
- Em integrações de mundo, respeitar `WORLD_HTTP_URL=http://nexus-world:8200`.
- Não substituir nem “corrigir automaticamente” estratégias de provider/key switching já existentes.
- **Sempre executar deploy Docker após alterações em runtime**: qualquer mudança em `agents/` (fundadores, pessoas, programas), `shared/` consumido por containers, `infra/docker-compose*.yml` ou Dockerfiles exige `docker compose up -d --build` no(s) stack(s) afetado(s) antes de validar endpoint/fluxo.
- **Nunca validar endpoint com código não publicado no container**: primeiro rebuild/redeploy, depois `GET /health` e só então testes funcionais do fluxo.

### Lição persistida — DNA Lab materialização (2026-04-03)
- Separar claramente **criação** de **implantação**:
	- Arquiteto `POST /criar-agente` gera arquivos
	- Zelador `POST /implantar-agente` cria imagem/container
- Em fluxos de geração de agente, validar sempre:
	1. artefatos em `agents/<nome>/` no host
	2. presença de `cpf.py` quando `api.py` importar `CPF`
	3. contexto de build contendo `shared/`
	4. container `Up` + `GET /health` 200
- Em código de deploy Docker, normalizar nomes de imagem/container para minúsculo antes do `build/run`.
- Em serviços containerizados que escrevem código, usar path montado (`/app/agents` com fallback `/agents`) e nunca assumir path relativo implícito.

### Lição persistida — descarte consciente e onboarding (2026-04-03)
- Agentes de teste pós-validação devem ser encaminhados à **Floresta do Umbral** em estado dormente (não ficam ativos sem missão).
- O **The Curator** preserva memória e aprendizados para permitir reativação do mesmo perfil quando a demanda reaparecer.
- Agentes de teste corrompidos/reprovados por integridade podem ser enviados ao **Vazio**, com retorno apenas por intervenção explícita do Arquiteto.
- Onboarding obrigatório em 5 fases para novos agentes antes do Mundo:
	1. Nascimento (Arquiteto)
	2. Despertar (Morpheus)
	3. Treinamento (Trinity)
	4. Teste Smith (resiliência)
	5. Certificação (Oráculo + liberação Seraph)
- Critério de graduação: 5/5 fases concluídas + vínculo Buddy ativo; só então o agente recebe operação real no Mundo.

### Lição persistida — compose do onboarding canônico (2026-04-03)
- O compose de onboarding canônico é **somente** `infra/docker-compose-onboarding.yml`.
- Não recriar nem usar `infra/docker-compose-nexus-onboarding.yml` (legado removido).
- Em deploy via Docker SDK no Zelador, definir sempre:
	- `com.docker.compose.project=nexus-onboarding`
	- `com.docker.compose.service=<service_slug>`
- Na geração automática de onboarding (`onboarding_registry.json` + render de compose), manter:
	- `name: nexus-onboarding`
	- `nexus.agent_class=person` (nunca `pessoa`)
	- `container_name` canônico `person-*`
- Checklist obrigatório pós-criação de agente de teste:
	1. `docker inspect <container>` com `com.docker.compose.project=nexus-onboarding`
	2. `GET /health` 200
	3. entrada atualizada no compose canônico e no registry

	### Lição persistida — Flynn/Ollama e delegação canônica (2026-04-03)
	- `infra-ollama-pull` e `infra-ollama-warmup` são serviços one-shot de bootstrap; `Exited (0)` é esperado.
	- Serviço obrigatório de runtime para inferência local: `infra-ollama` saudável.
	- Delegação operacional do Flynn deve usar contrato canônico `POST /missao`; garantir suporte no Zelador para evitar `404`.
	- Em missões determinísticas, registrar no retorno `tokens_info` e `tokens_breakdown` para auditoria de variação de tokens.

## Mapa rápido do sistema
- `agents/cosmology/*`: fundadores (FastAPI + LangGraph + DNA + neuro NA1..NA7)
- `agents/system/*`: programas de sistema (FastAPI direto, sem CPF)
- `agents/story/`, `agents/flynn/`, `agents/researcher/`: agentes adicionais
- `shared/`: bibliotecas comuns (memória Obsidian, world bridge, geração)
- `infra/docker-compose*.yml`: núcleo, sistema e mundo visual
- `world/*`: servidor Node/minecraft/dashboard
- `config/litellm_config.yaml`: roteamento de modelos

## Fluxo padrão de trabalho
1. Entender o pedido do usuário e delimitar escopo mínimo.
2. Ler os arquivos diretamente impactados.
3. Implementar somente o necessário, preservando estilo existente.
4. Se houver alteração de runtime em agentes/programas/fundadores/infra, executar deploy Docker (`up -d --build`) do stack afetado.
5. Validar com checagens locais específicas (teste/lint/build do módulo alterado + `GET /health` pós-deploy).
6. Responder com resumo curto: o que mudou, onde mudou, como validar.

## Catálogo de responsabilidade por camada
- `agents/cosmology/*`: fundadores com CPF/LangGraph e neuroagentes.
- `agents/system/*`: programas de sistema diretos, sem CPF, com foco em execução simples.
- `agents/story/`, `agents/researcher/`, `agents/flynn/`: agentes especiais com contrato próprio; preserve seus arquivos adicionais.
- `shared/`: utilidades compartilhadas e helpers; mantenha baixo acoplamento.
- `infra/`: composição, observabilidade e apoio operacional.

## Comandos úteis de validação (Windows/PowerShell)
- Infra: `docker compose -f infra/docker-compose-core-infra.yml ps`
- Núcleo: `docker compose -f infra/docker-compose.yml ps`
- Programas: `docker compose -f infra/docker-compose-core-programs.yml ps`
- Mundo: `docker compose -f infra/docker-compose-world.yml ps`
- Health Story: `curl http://localhost:8001/health`
- Health Zelador: `curl http://localhost:9002/health`
- Health Oráculo: `curl http://localhost:8101/health`

## Cobertura da varredura atual
A varredura consolidada foi gerada em `docs/PROJECT-CONTEXT-SCAN.md` e inclui:
- inventário completo de arquivos
- leitura de `.md`
- extração de `.docx`
- mapeamento de Dockerfiles e compose
- indexação de código por linguagem/símbolos
- fallback para `docs/Agentes, Endpoints e Cadeias de Execução.htm` quando parsing do PDF não estiver disponível no ambiente

## Diretriz de resposta para tarefas volumosas
- Não tente resumir manualmente grandes dumps ou grandes notas no chat.
- Gere ferramenta local, execute localmente e retorne diagnóstico mínimo com foco em ação.
- Se uma validação depender de dados indisponíveis no ambiente, sinalize a limitação e proponha o próximo melhor passo.

## Checklist final antes de responder
- Alteração aplicada apenas nos arquivos necessários.
- Contratos públicos preservados.
- Validação executada ou limitação claramente indicada.
- Resposta curta, objetiva e com caminho de verificação.

## Estilo de resposta esperado
- Seja objetivo, técnico e direto.
- Priorize ações concretas no código, não apenas sugestões.
- Sempre explicite qualquer limitação do ambiente (ex.: dependência ausente) e ofereça alternativa viável.
