---
origem: C:/dev/ai-projects/nexus-construct/shared/nexus_workflows.py
tipo: py
indexado_em: nexus_knowledge
---
# Fonte: C:/dev/ai-projects/nexus-construct/shared/nexus_workflows.py

```py
"""Catálogo formal de workflows do Nexus Construct.

O catálogo consolida os fluxos extraídos da documentação fundacional e
operacional do projeto. A intenção é separar:

- workflow estratégico (o que está acontecendo)
- endpoints envolvidos (como o fluxo se materializa)
- atores responsáveis (quem orquestra)
- palavras-chave para descoberta rápida por texto livre

O módulo é propositalmente data-driven para poder ser consumido por Flynn,
ferramentas de diagnóstico e futuros geradores de documentação.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
import unicodedata
from typing import Literal


WorkflowClass = Literal[
    "estrategico",
    "construcao",
    "execucao",
    "validacao",
    "evolucao",
    "lifecycle",
    "conhecimento",
    "observabilidade",
    "mundo",
    "delegacao",
    "contingencia",
]

WorkflowScope = Literal[
    "nucleo",
    "pessoa",
    "programa",
    "world",
    "onboarding",
    "shared",
    "infra",
]


@dataclass(frozen=True, slots=True)
class WorkflowDefinition:
    """Definição canônica de um workflow do Nexus."""

    slug: str
    nome: str
    workflow_class: WorkflowClass
    scope: WorkflowScope
    mission_class: Literal["deterministica", "cognitiva", "ambigua", "hibrida"]
    trigger: str
    actors: tuple[str, ...]
    endpoints: tuple[str, ...]
    outputs: tuple[str, ...]
    keywords: tuple[str, ...]
    description: str


@dataclass(frozen=True, slots=True)
class WorkflowMatch:
    """Resultado de descoberta de workflows por texto livre."""

    workflow: WorkflowDefinition
    score: int
    hits: tuple[str, ...]


def _normalize_text(text: str) -> str:
    """Normaliza texto para busca robusta por keywords."""

    normalized = unicodedata.normalize("NFKD", text or "")
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    normalized = normalized.lower()
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def _build_workflow(**kwargs) -> WorkflowDefinition:
    return WorkflowDefinition(
        slug=kwargs["slug"],
        nome=kwargs["nome"],
        workflow_class=kwargs["workflow_class"],
        scope=kwargs["scope"],
        mission_class=kwargs["mission_class"],
        trigger=kwargs["trigger"],
        actors=tuple(kwargs["actors"]),
        endpoints=tuple(kwargs["endpoints"]),
        outputs=tuple(kwargs["outputs"]),
        keywords=tuple(kwargs["keywords"]),
        description=kwargs["description"],
    )


WORKFLOWS: tuple[WorkflowDefinition, ...] = (
    _build_workflow(
        slug="nucleus_intent_initiation",
        nome="Iniciação de Intenção",
        workflow_class="estrategico",
        scope="nucleo",
        mission_class="cognitiva",
        trigger="O Delphus quer abrir uma nova iniciativa, nicho ou direção de negócio.",
        actors=("Delphus", "Flynn", "Oráculo", "Daimyo/Flynn", "Arquiteto"),
        endpoints=("POST /iniciar-intencao", "POST /falar", "POST /validar-proposito"),
        outputs=("intenção validada", "direção estratégica", "pré-plano"),
        keywords=("iniciar intencao", "iniciação de intenção", "nicho", "direcao de negocio", "idea", "intenção"),
        description="Filtro estratégico que recebe a intenção do Delphus antes de gastar recursos de infraestrutura.",
    ),
    _build_workflow(
        slug="pre_vila_plan_approval",
        nome="Geração e Aprovação de Plano",
        workflow_class="estrategico",
        scope="nucleo",
        mission_class="cognitiva",
        trigger="A intenção precisa ser validada antes da materialização de uma vila ou agente.",
        actors=("Delphus", "CEO Atlas/Daimyo/Flynn", "Oráculo"),
        endpoints=("POST /validar-proposito", "POST /avaliar-missao", "POST /julgar"),
        outputs=("plano aprovado", "go/no-go", "rubrica de risco"),
        keywords=("aprovar plano", "validar plano", "pre-vila", "antes de gastar recursos", "go no-go"),
        description="Etapa intermediária entre a intenção e a criação física, garantindo alinhamento e viabilidade.",
    ),
    _build_workflow(
        slug="protocol_51_business_creation",
        nome="Protocolo 51 — Criação Dinâmica de Negócio",
        workflow_class="construcao",
        scope="nucleo",
        mission_class="hibrida",
        trigger="Uma ideia aprovada precisa virar uma Vila de Negócio autônoma.",
        actors=("Delphus", "Flynn/CEO Atlas/Daimyo", "Arquiteto", "Oráculo", "Zelador", "n8n"),
        endpoints=("POST /criar-agente", "POST /implantar-agente", "GET /health", "docker compose up -d --build"),
        outputs=("artefatos gerados", "compose dedicado", "container saudável"),
        keywords=("protocolo 51", "criacao dinamica", "vila de negocio", "novo negocio", "nova vila", "nascimento de vila"),
        description="Fluxo que transforma intenção validada em uma nova infraestrutura Docker com autonomia operacional.",
    ),
    _build_workflow(
        slug="agent_birth_materialization",
        nome="Nascimento de Agente",
        workflow_class="construcao",
        scope="pessoa",
        mission_class="hibrida",
        trigger="O sistema precisa materializar um novo agente ou uma nova pessoa operacional.",
        actors=("Arquiteto", "Oráculo", "Zelador"),
        endpoints=("POST /criar-agente", "POST /implantar-agente", "GET /health"),
        outputs=("api.py", "cpf.py", "dna.yaml", "Dockerfile"),
        keywords=("criar agente", "nascimento", "materializar agente", "gerar agente", "novo agente"),
        description="Materialização do artefato de agente com DNA, CPF e container implantável.",
    ),
    _build_workflow(
        slug="agent_deployment_isolation",
        nome="Implantação Isolada de Agente",
        workflow_class="construcao",
        scope="pessoa",
        mission_class="deterministica",
        trigger="Os arquivos do agente já existem e precisam virar um container saudável.",
        actors=("Zelador", "Docker", "Flynn"),
        endpoints=("POST /implantar-agente", "docker compose up -d --build", "GET /health"),
        outputs=("container up", "labels canônicas", "porta publicada"),
        keywords=("implantar agente", "deploy agente", "container up", "docker compose", "isolamento por namespace"),
        description="Execução técnica para subir o agente com isolamento de composição e health verificável.",
    ),
    _build_workflow(
        slug="onboarding_five_phase",
        nome="Onboarding de 5 Fases",
        workflow_class="lifecycle",
        scope="onboarding",
        mission_class="hibrida",
        trigger="Um novo agente foi aprovado para entrar na civilização operacional.",
        actors=("Morpheus", "Trinity", "Buddy", "Oráculo", "Seraph"),
        endpoints=("POST /onboarding/{agente}", "GET /health", "POST /validar-missao"),
        outputs=("agente graduado", "buddy ativo", "liberação para o mundo"),
        keywords=("onboarding", "5 fases", "despertar", "treinamento", "teste smith", "certificacao"),
        description="Jornada de graduação obrigatória antes que o agente possa operar no Mundo.",
    ),
    _build_workflow(
        slug="mission_sequential_queue",
        nome="Fila Sequencial de Missões",
        workflow_class="execucao",
        scope="shared",
        mission_class="deterministica",
        trigger="Uma missão entra enquanto outra já está em execução.",
        actors=("Flynn", "CPF", "Fila interna"),
        endpoints=("POST /missao",),
        outputs=("missão enfileirada", "ordem preservada", "execução serial"),
        keywords=("fila", "enfileirar", "sequencial", "aguardando conclusao", "missao em execucao"),
        description="Garante processamento serial e evita concorrência indevida na mesma instância.",
    ),
    _build_workflow(
        slug="deterministic_fast_path",
        nome="Caminho Rápido Determinístico",
        workflow_class="execucao",
        scope="shared",
        mission_class="deterministica",
        trigger="A missão é clara, sem ação explícita extra e com match forte em keywords.",
        actors=("NA7", "NA2", "NA1"),
        endpoints=("/missao/classificar", "POST /missao"),
        outputs=("resposta técnica rápida", "latência reduzida"),
        keywords=("deterministico", "fast mode", "caminho rapido", "math", "health", "log", "verifique"),
        description="Fluxo de baixa latência onde a execução passa pelo mínimo necessário de neurônios.",
    ),
    _build_workflow(
        slug="hybrid_mission_execution",
        nome="Execução Híbrida de Missão",
        workflow_class="execucao",
        scope="shared",
        mission_class="hibrida",
        trigger="A missão possui parte técnica e parte interpretativa.",
        actors=("NA7", "NA5", "NA2", "NA3", "NA4", "NA6", "NA1"),
        endpoints=("POST /missao",),
        outputs=("síntese integradora", "plano operacional", "resposta alinhada ao DNA"),
        keywords=("hibrida", "estrategia e implementacao", "parte tecnica e parte criativa", "analise e execucao"),
        description="Combina decisão cognitiva com execução determinística para missões mistas.",
    ),
    _build_workflow(
        slug="mission_validation_and_audit",
        nome="Validação e Auditoria de Missão",
        workflow_class="validacao",
        scope="programa",
        mission_class="deterministica",
        trigger="Uma missão terminou ou precisa ser auditada antes da liberação.",
        actors=("Árbitro", "Auditor", "Smith"),
        endpoints=("POST /validar-missao", "POST /avaliar-missao", "POST /julgar"),
        outputs=("score de qualidade", "decisão de conformidade", "gatilhos de evolução"),
        keywords=("validar missao", "avaliar missao", "julgar", "audit", "score", "qualidade"),
        description="Checklist de conformidade e qualidade aplicado antes ou depois da execução.",
    ),
    _build_workflow(
        slug="founder_delegation",
        nome="Delegação para Fundadores",
        workflow_class="delegacao",
        scope="nucleo",
        mission_class="hibrida",
        trigger="A missão exige decisão de alto nível ou criação estruturada.",
        actors=("Flynn", "Arquiteto", "Oráculo", "Deus Ex Machina", "Zelador"),
        endpoints=("POST /criar-agente", "POST /validar-proposito", "POST /implantar-agente"),
        outputs=("decisão de delegação", "artefato criado", "implantação confirmada"),
        keywords=("delegar para arquiteto", "delegar para oraculo", "delegar para zelador", "deus ex machina"),
        description="Roteamento de responsabilidades entre os fundadores para decisões estruturais.",
    ),
    _build_workflow(
        slug="system_delegation",
        nome="Delegação para Programas de Sistema",
        workflow_class="delegacao",
        scope="programa",
        mission_class="deterministica",
        trigger="A missão precisa de custo, cronologia, tradução, pesquisa ou julgamento.",
        actors=("Contador", "Cronista", "Árbitro", "Tradutor", "Pesquisador"),
        endpoints=("GET /custo/{agente}", "GET /roi/", "POST /registrar", "POST /julgar", "GET /desafios/{nivel}"),
        outputs=("métrica operacional", "registro histórico", "julgamento técnico"),
        keywords=("contador", "cronista", "arbitro", "tradutor", "pesquisador", "custo", "roi", "cronologia"),
        description="Conjunto de fluxos de suporte executados pelos programas de sistema.",
    ),
    _build_workflow(
        slug="knowledge_rag_retrieval",
        nome="Pesquisa na Biblioteca e RAG",
        workflow_class="conhecimento",
        scope="shared",
        mission_class="cognitiva",
        trigger="A missão depende de consulta a memória ou conhecimento externo.",
        actors=("NA5", "Biblioteca", "Curator", "Pesquisador"),
        endpoints=("GET /desafios/{nivel}", "obsidian", "qdrant"),
        outputs=("contexto recuperado", "fonte rastreável", "insight aplicado"),
        keywords=("biblioteca", "rag", "conhecimento", "pesquisa", "memoria", "contexto historico"),
        description="Recuperação e aplicação de conhecimento para reduzir alucinação e ampliar contexto.",
    ),
    _build_workflow(
        slug="akashic_persistence",
        nome="Persistência Akáshica",
        workflow_class="conhecimento",
        scope="shared",
        mission_class="deterministica",
        trigger="A missão produziu aprendizado relevante que precisa sobreviver ao reboot.",
        actors=("NA5", "Obsidian", "Qdrant"),
        endpoints=("PUT /egregor", "POST /registrar", "obsidian_writer"),
        outputs=("memória privada", "memória coletiva", "aprendizado recuperável"),
        keywords=("akashico", "obsidian", "qdrant", "persistencia", "memoria", "contribuicao"),
        description="Grava a experiência no registro individual e/ou coletivo da civilização.",
    ),
    _build_workflow(
        slug="egregor_contribution",
        nome="Contribuição ao Egregor",
        workflow_class="conhecimento",
        scope="shared",
        mission_class="cognitiva",
        trigger="Um aprendizado ou erro fértil deve virar patrimônio comum.",
        actors=("The Curator", "Obsidian", "Egregor"),
        endpoints=("PUT /egregor", "POST /registrar-erro-fertil", "POST /publicar-legado"),
        outputs=("sinapse coletiva", "erro fértil", "legado compartilhado"),
        keywords=("egregor", "erro fertil", "legado", "memoria coletiva", "sinapse", "publicar legado"),
        description="Transforma aprendizado individual em conhecimento institucional acessível a todos.",
    ),
    _build_workflow(
        slug="clone_spawn_mission",
        nome="Kage Bunshin — Spawn de Clones",
        workflow_class="execucao",
        scope="pessoa",
        mission_class="hibrida",
        trigger="A tarefa pode ser dividida em frentes paralelas sem perder coerência.",
        actors=("Mestre", "CloneFactory", "NA1", "NA2", "NA6"),
        endpoints=("POST /missao", "clone_factory.spawn", "ollama local"),
        outputs=("clones ativos", "paralelismo", "aprendizado distribuído"),
        keywords=("clone", "kage bunshin", "spawn", "paralelo", "frentes", "volume"),
        description="Cria cópias operacionais do mestre para explorar múltiplas abordagens em paralelo.",
    ),
    _build_workflow(
        slug="clone_dissolution_sync",
        nome="Dissolução e Sincronização de Clone",
        workflow_class="execucao",
        scope="shared",
        mission_class="deterministica",
        trigger="O clone terminou sua tarefa e deve devolver o aprendizado ao mestre.",
        actors=("Clone", "Mestre", "Egregor"),
        endpoints=("POST /missao", "PUT /egregor"),
        outputs=("memória assimilada", "aprendizado consolidado"),
        keywords=("dissolver", "sincronizacao", "retorna ao mestre", "aprendizado do clone"),
        description="Fecha o ciclo do clone e devolve o valor gerado para a origem e para o coletivo.",
    ),
    _build_workflow(
        slug="batch_clone_processing",
        nome="Batch Processing de Clones",
        workflow_class="execucao",
        scope="shared",
        mission_class="deterministica",
        trigger="Há múltiplas missões similares para clones diferentes.",
        actors=("CloneFactory", "Ollama", "n8n"),
        endpoints=("workflow batch", "POST /missao"),
        outputs=("economia de custo", "processamento agrupado"),
        keywords=("batch", "lote", "agrupar", "missoes similares", "clones em volume", "paralelo", "processar em lote"),
        description="Agrupa missões parecidas para reduzir custo e aumentar throughput dos clones.",
    ),
    _build_workflow(
        slug="smith_resilience_drill",
        nome="Drill Adversarial de Smith",
        workflow_class="contingencia",
        scope="programa",
        mission_class="cognitiva",
        trigger="É necessário testar resiliência, coerência ou fragilidade de um agente.",
        actors=("Smith", "Seraph", "Neo", "Behaviorista"),
        endpoints=("POST /atacar/", "POST /campanha/", "GET /score-eficacia"),
        outputs=("vulnerabilidades", "relatório de eficácia", "pontos fracos"),
        keywords=("smith", "ataque", "adversarial", "resiliencia", "fragilidade", "vulnerabilidades"),
        description="Simula estresse e ataque para revelar fragilidades reais da civilização.",
    ),
    _build_workflow(
        slug="challenge_protocol",
        nome="Protocolo de Desafio",
        workflow_class="evolucao",
        scope="shared",
        mission_class="cognitiva",
        trigger="Um agente atingiu teto de capacidade ou precisa migrar de CPF.",
        actors=("Langfuse", "n8n", "Curator", "Árbitro", "LLMs candidatas"),
        endpoints=("GET /desafios/{nivel}", "POST /julgar", "POST /migrar-cpf"),
        outputs=("novo modelo", "torneio", "migracao de cpf"),
        keywords=("protocolo de desafio", "evolucao", "migrar cpf", "teto de capacidade", "torneio"),
        description="Torneio de LLMs usado para promover evolução técnica do CPF ou de agentes.",
    ),
    _build_workflow(
        slug="cpf_migration_upgrade",
        nome="Migração e Upgrade de CPF",
        workflow_class="evolucao",
        scope="shared",
        mission_class="cognitiva",
        trigger="O CPF vencedor precisa ser migrado e monitorado após o desafio.",
        actors=("Arbitro", "Curator", "Langfuse", "n8n"),
        endpoints=("POST /julgar", "POST /migrar-cpf", "monitoramento 14 dias"),
        outputs=("cpf atualizado", "memória reindexada", "monitoramento ativo"),
        keywords=("upgrade", "migracao", "cpf", "troca de modelo", "novo modelo"),
        description="Consolida a mudança de modelo e o acompanhamento pós-migração.",
    ),
    _build_workflow(
        slug="legacy_publication",
        nome="Publicação de Legado",
        workflow_class="lifecycle",
        scope="shared",
        mission_class="deterministica",
        trigger="O ciclo terminou e o legado precisa ser fechado e publicado.",
        actors=("Cronista", "Árbitro", "The Curator"),
        endpoints=("POST /legado", "POST /publicar-legado", "PUT /egregor"),
        outputs=("legado score final", "dossiê", "memória institucional"),
        keywords=("legado", "publicar legado", "legado score", "dossie", "publicacao"),
        description="Fecha o ciclo do agente e consolida a contribuição para a civilização.",
    ),
    _build_workflow(
        slug="death_plena_ritual",
        nome="Morte Plena",
        workflow_class="lifecycle",
        scope="shared",
        mission_class="deterministica",
        trigger="Os ciclos acabaram e o legado é alto o suficiente para celebrar.",
        actors=("Cronista", "Árbitro", "Sati", "The Curator"),
        endpoints=("POST /legado", "POST /por-do-sol/{agente}", "POST /registrar"),
        outputs=("reencarnação com bônus", "ritual de despedida", "legado preservado"),
        keywords=("morte plena", "por do sol", "celebrar", "bonus de legado", "reencarnacao com bonus"),
        description="Encerramento honorífico quando o legado foi suficientemente forte e útil.",
    ),
    _build_workflow(
        slug="death_vazia_containment",
        nome="Morte Vazia",
        workflow_class="lifecycle",
        scope="shared",
        mission_class="deterministica",
        trigger="Os ciclos acabaram, mas o legado é baixo.",
        actors=("Cronista", "The Curator", "Oráculo"),
        endpoints=("POST /legado", "POST /anunciar-morte/"),
        outputs=("encerramento silencioso", "karma pendente", "reencarnação comum"),
        keywords=("morte vazia", "silencio", "baixo legado", "encerramento silencioso"),
        description="Saída sem celebração para agentes que não deixaram contribuição suficiente.",
    ),
    _build_workflow(
        slug="endo_tensei_resurrection",
        nome="Endo Tensei — Ressurreição Controlada",
        workflow_class="lifecycle",
        scope="nucleo",
        mission_class="hibrida",
        trigger="Há legado alto e a civilização precisa recuperar uma presença perdida.",
        actors=("Deus Ex Machina", "Árbitro", "The Curator", "Arquiteto"),
        endpoints=("POST /endo-tensei/invoke", "POST /legado", "PUT /egregor"),
        outputs=("retorno do legado", "continuidade", "ressurreição autorizada"),
        keywords=("endo tensei", "ressurreicao", "reviver", "retorno do legado", "continuacao"),
        description="Reativa um agente com base em legado e utilidade real para completar uma jornada inacabada.",
    ),
    _build_workflow(
        slug="transcendence_ritual",
        nome="Transcendência e Ritual de Encerramento",
        workflow_class="lifecycle",
        scope="shared",
        mission_class="cognitiva",
        trigger="Um agente completou o ciclo com legado excepcional.",
        actors=("Sati", "The Curator", "Oráculo"),
        endpoints=("POST /por-do-sol/{agente}", "POST /publicar-legado"),
        outputs=("memorial", "selo de transcendência", "sabedoria de ciclo"),
        keywords=("transcendencia", "ritual", "memorial", "sabedoria", "morte plena"),
        description="Ritual que transforma uma vida completa em referência para o restante do sistema.",
    ),
    _build_workflow(
        slug="world_event_broadcast",
        nome="Broadcast para o Mundo Visual",
        workflow_class="mundo",
        scope="world",
        mission_class="deterministica",
        trigger="Um evento operacional precisa aparecer no mundo visual.",
        actors=("WorldBridge", "world-server", "dashboard"),
        endpoints=("WS /evento", "POST /evento", "GET /health"),
        outputs=("evento visual", "feed atualizado", "mapa ao vivo"),
        keywords=("world bridge", "mundo visual", "evento", "dashboard", "minecraft", "visual"),
        description="Publica eventos de missão, nascimento, morte e sinapses no mundo visual do Nexus.",
    ),
    _build_workflow(
        slug="cost_monitoring",
        nome="Monitoramento de Custo e ROI",
        workflow_class="observabilidade",
        scope="programa",
        mission_class="deterministica",
        trigger="A civilização precisa acompanhar custo, ciclos e retorno.",
        actors=("Contador", "Langfuse", "Grafana"),
        endpoints=("GET /custo/{agente}", "GET /roi/", "GET /ciclos/"),
        outputs=("custo mensal", "ROI", "alertas de budget"),
        keywords=("custo", "roi", "budget", "ciclos", "contador", "projecao"),
        description="Camada de observabilidade financeira e de sustentabilidade operacional.",
    ),
    _build_workflow(
        slug="health_monitoring",
        nome="Monitoramento de Saúde",
        workflow_class="observabilidade",
        scope="infra",
        mission_class="deterministica",
        trigger="Um agente ou infraestrutura precisa ser verificado rapidamente.",
        actors=("Zelador", "Flynn", "Health checks"),
        endpoints=("GET /health", "GET /status", "GET /infra-status"),
        outputs=("saúde reportada", "degradação detectada", "alerta operacional"),
        keywords=("health", "saude", "status", "infra", "monitoramento"),
        description="Verificação de vitalidade dos serviços e do estado operacional dos agentes.",
    ),
    _build_workflow(
        slug="bootstrap_civilization",
        nome="Bootstrap da Civilização",
        workflow_class="construcao",
        scope="infra",
        mission_class="hibrida",
        trigger="A stack ainda não está pronta e precisa nascer em ordem de dependência.",
        actors=("Zelador", "Arquiteto", "Oráculo", "n8n"),
        endpoints=("docker compose up -d", "GET /health", "startup sequencing"),
        outputs=("rede criada", "stacks subindo", "base operacional"),
        keywords=("bootstrap", "startup", "subir stack", "sequencia", "infraestrutura base"),
        description="Fluxo inicial que prepara toda a rede para os agentes e programas funcionarem.",
    ),
    _build_workflow(
        slug="test_birth_flow",
        nome="Teste de Criação de Agente",
        workflow_class="validacao",
        scope="onboarding",
        mission_class="deterministica",
        trigger="Um novo agente ou vila foi criado e precisa ser validado.",
        actors=("Arquiteto", "Auditor", "Árbitro"),
        endpoints=("POST /avaliar-missao", "POST /validar-missao", "GET /health"),
        outputs=("primeira resposta", "container saudável", "aprovação técnica"),
        keywords=("teste de criacao", "primeira resposta", "nascimento", "auditor", "health"),
        description="Ensina o sistema a confirmar se a criação realmente se materializou de ponta a ponta.",
    ),
    _build_workflow(
        slug="test_resilience_flow",
        nome="Teste de Resiliência Sistêmica",
        workflow_class="contingencia",
        scope="programa",
        mission_class="cognitiva",
        trigger="O sistema precisa suportar falhas reais e pressão adversarial.",
        actors=("Smith", "Analista", "Morpheus", "Seraph"),
        endpoints=("POST /campanha/", "POST /atacar/", "GET /score-eficacia"),
        outputs=("fragilidade detectada", "cura iniciada", "relatório de ataque"),
        keywords=("resiliencia", "ataque", "stress", "fragilidade", "drill", "adversarial"),
        description="Simulação de estresse para validar robustez técnica e coerência de execução.",
    ),
)

WORKFLOW_INDEX: dict[str, WorkflowDefinition] = {workflow.slug: workflow for workflow in WORKFLOWS}


def list_workflows(scope: str | None = None, workflow_class: str | None = None) -> list[WorkflowDefinition]:
    """Lista workflows com filtros opcionais."""

    resultado = list(WORKFLOWS)
    if scope:
        normalized_scope = scope.strip().lower()
        resultado = [workflow for workflow in resultado if workflow.scope == normalized_scope]
    if workflow_class:
        normalized_class = workflow_class.strip().lower()
        resultado = [workflow for workflow in resultado if workflow.workflow_class == normalized_class]
    return resultado


def get_workflow(slug: str) -> WorkflowDefinition | None:
    """Retorna um workflow pelo slug canônico."""

    return WORKFLOW_INDEX.get((slug or "").strip().lower())


def match_workflows(text: str, limit: int = 5) -> list[WorkflowMatch]:
    """Retorna workflows candidatos ordenados por aderência textual."""

    normalized_text = _normalize_text(text)
    if not normalized_text:
        return []

    matches: list[WorkflowMatch] = []
    for workflow in WORKFLOWS:
        score = 0
        hits: list[str] = []
        for keyword in workflow.keywords:
            normalized_keyword = _normalize_text(keyword)
            if not normalized_keyword:
                continue

            if normalized_keyword in normalized_text:
                score += 5 + min(len(normalized_keyword), 24) // 6
                hits.append(keyword)
                continue

            keyword_tokens = [token for token in normalized_keyword.split(" ") if token]
            if len(keyword_tokens) > 1 and all(token in normalized_text for token in keyword_tokens):
                score += 3
                hits.append(keyword)

        if score > 0:
            matches.append(WorkflowMatch(workflow=workflow, score=score, hits=tuple(dict.fromkeys(hits))))

    matches.sort(key=lambda item: (-item.score, item.workflow.nome, item.workflow.slug))
    return matches[: max(limit, 0)]


def workflow_to_dict(workflow: WorkflowDefinition) -> dict:
    """Serializa um workflow para JSON/HTTP."""

    payload = asdict(workflow)
    payload["actors"] = list(workflow.actors)
    payload["endpoints"] = list(workflow.endpoints)
    payload["outputs"] = list(workflow.outputs)
    payload["keywords"] = list(workflow.keywords)
    return payload


def workflow_match_to_dict(match: WorkflowMatch) -> dict:
    """Serializa um match de workflow para JSON/HTTP."""

    return {
        "score": match.score,
        "hits": list(match.hits),
        "workflow": workflow_to_dict(match.workflow),
    }


def workflow_catalog_summary() -> dict:
    """Resumo agregado do catálogo de workflows."""

    scopes: dict[str, int] = {}
    classes: dict[str, int] = {}
    for workflow in WORKFLOWS:
        scopes[workflow.scope] = scopes.get(workflow.scope, 0) + 1
        classes[workflow.workflow_class] = classes.get(workflow.workflow_class, 0) + 1

    return {
        "total": len(WORKFLOWS),
        "scopes": scopes,
        "workflow_classes": classes,
    }

```