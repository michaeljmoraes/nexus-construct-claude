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

## Fonte de contexto obrigatória (ordem de leitura)
Sempre que iniciar uma sessão neste workspace, leia nesta ordem:
1. `docs/PROJECT-CONTEXT-SCAN.md` (varredura consolidada do estado atual)
2. `docs/ESTADO-TECNICO-ATUAL.md` (status real operacional)
3. `.claude/CLAUDE.md` (regras de arquitetura e operação)
4. Arquivo alvo da tarefa solicitada pelo usuário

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
4. Validar com checagens locais específicas (teste/lint/build do módulo alterado).
5. Responder com resumo curto: o que mudou, onde mudou, como validar.

## Catálogo de responsabilidade por camada
- `agents/cosmology/*`: fundadores com CPF/LangGraph e neuroagentes.
- `agents/system/*`: programas de sistema diretos, sem CPF, com foco em execução simples.
- `agents/story/`, `agents/researcher/`, `agents/flynn/`: agentes especiais com contrato próprio; preserve seus arquivos adicionais.
- `shared/`: utilidades compartilhadas e helpers; mantenha baixo acoplamento.
- `infra/`: composição, observabilidade e apoio operacional.

## Comandos úteis de validação (Windows/PowerShell)
- Núcleo: `docker compose -f infra/docker-compose.yml ps`
- Sistema: `docker compose -f infra/docker-compose-sistema.yml ps`
- Mundo: `docker compose -f infra/docker-compose-mundo.yml ps`
- Health Story: `curl http://localhost:8001/health`
- Health Zelador: `curl http://localhost:9002/saude`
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
