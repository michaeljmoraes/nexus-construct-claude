"""
vault_full_fix.py
Corrige todos os nós do Vault:
  1. Mecânicos: [[00_CIVILIZACAO/partes]] → /civilizacao; vscode:// → paths relativos
  2. Conteúdo: reescreve arquivos-chave com links úteis, descrições e portas
"""

import re
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")
WORKSPACE = Path("C:/dev/ai-projects/nexus-construct")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def rel_prefix(md_file: Path) -> str:
    """Quantidade de ../ para chegar à raiz do workspace a partir do arquivo."""
    depth = len(md_file.parent.relative_to(WORKSPACE).parts)
    return "../" * depth


def apply_text_replacements(md_file: Path, pairs: list[tuple[str, str]]) -> bool:
    text = md_file.read_text(encoding="utf-8")
    new_text = text
    for old, new in pairs:
        new_text = new_text.replace(old, new)
    if new_text != text:
        md_file.write_text(new_text, encoding="utf-8")
        return True
    return False


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# PASS 1 — mechanical global fixes
# ---------------------------------------------------------------------------

def pass1_global_fixes() -> int:
    changed = 0
    for md in VAULT.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new_text = text

        # fix broken partes link (bare directory, not a file)
        new_text = re.sub(
            r'\[\[00_CIVILIZACAO/partes\]\]',
            '[[00_CIVILIZACAO/partes/civilizacao]]',
            new_text,
        )

        # fix vscode:// → relative path from this file
        prefix = rel_prefix(md)
        vscode_base = "vscode://file/C:/dev/ai-projects/nexus-construct/"
        new_text = new_text.replace(vscode_base, prefix)

        if new_text != text:
            md.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed


# ---------------------------------------------------------------------------
# PASS 2 — content rewrites (hub + index files)
# ---------------------------------------------------------------------------

NEXUS_VAULT_INDEX = """\
# Nexus Vault Index

Ponto de entrada de toda a documentação da civilização.

Conexoes: [[00_DASHBOARD]]

## Civilização
- [[00_CIVILIZACAO/partes/civilizacao]] — 41 partes: visão, arquitetura e roadmap

## Agentes
- [[01_AGENTES/agentes]] — todos os agentes (Fundadores · Pessoas · Programas)
- [[01_AGENTES/fundadores]] — os quatro fundadores

## Memória Coletiva
- [[02_EGREGOR/egregor]] — Egregor: memória compartilhada da civilização

## Conhecimento
- [[03_BIBLIOTECA/biblioteca]] — Biblioteca Viva (8 alas)

## Infraestrutura
- [[04_INFRA/infraestrutura]] — estado, fluxos, RFCs, checklists

## Planos
- [[05_PLANOS/planos]] — sprints, playbook e reports de fase

## Suporte
- [[vilas/vilas]] — vilas autônomas de negócio
- [[SETUP-PLUGINS]] — plugins Obsidian recomendados
- [[foundation/fontes-historicas]] — espelho histórico das fontes
"""

WELCOME = """\
# Bem-vindo ao Vault Nexus Construct

Civilização de 32 agentes IA — documentação operacional e estratégica.

## Navegação Rápida

- [[00_DASHBOARD]] — estado real: agentes implementados e planejados
- [[NEXUS-VAULT-INDEX]] — índice completo do vault

## Seções Principais

- [[00_CIVILIZACAO/partes/civilizacao]] — Civilização (41 partes)
- [[01_AGENTES/agentes]] — Agentes (Fundadores · Pessoas · Programas)
- [[02_EGREGOR/egregor]] — Egregor (memória coletiva)
- [[03_BIBLIOTECA/biblioteca]] — Biblioteca Viva (8 alas)
- [[04_INFRA/infraestrutura]] — Infraestrutura
- [[05_PLANOS/planos]] — Planos & Sprints

*Última revisão estrutural: 2026-04-11*
"""

AGENTES = """\
# Agentes

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[02_EGREGOR/egregor]] [[04_INFRA/infraestrutura]] [[00_DASHBOARD]]

## Fundadores
Os quatro pilares criados manualmente — nunca automatizados.

- [[01_AGENTES/fundadores]] — visão geral e mapa dos fundadores
- [[01_AGENTES/fundadores/zelador]] — Zelador · :9002 · guarda a infra Docker
- [[01_AGENTES/fundadores/arquiteto]] — Arquiteto · :8100 · cria e materializa agentes
- [[01_AGENTES/fundadores/oraculo]] — Oráculo · :8101 · certifica, valida e prevê
- [[01_AGENTES/fundadores/deus_ex_machina]] — Deus Ex Machina · :8114 · CEO dos programas

## Pessoas Agentes
Agentes com personalidade, casa e vida própria.

- [[01_AGENTES/pessoas/story]] — Story · :8001 · Gryffindor · ENFP · criador de conteúdo
- [[01_AGENTES/pessoas/researcher]] — Researcher · :8002 · INTJ · pesquisador
- [[01_AGENTES/pessoas/flynn]] — Flynn · :8090 · INTJ · orquestrador autônomo

### Onboarding / Testes
- [[01_AGENTES/pessoas/AgenteTeste01]]
- [[01_AGENTES/pessoas/AuroraPessoaQA0604]]
- [[01_AGENTES/pessoas/TraceLangfusePessoa0604]]

## Programas de Sistema
Serviços especializados sem personalidade plena.

- [[01_AGENTES/programas-sistema/contador]] — Contador · :9001 · contabilidade
- [[01_AGENTES/programas-sistema/cronista]] — Cronista · :9003 · registro histórico
- [[01_AGENTES/programas-sistema/arbitro]] — Árbitro · :9004 · julgamento e mediação
- [[01_AGENTES/programas-sistema/tradutor]] — Tradutor · :9005 · tradução multilíngue
- [[01_AGENTES/programas-sistema/pesquisador]] — Pesquisador · :9006 · pesquisa externa
- [[01_AGENTES/programas-sistema/calculadora]] — Calculadora · cálculo e métricas
- [[01_AGENTES/programas-sistema/auditorcontratosqa0604]] — Auditor QA

## Documentação Flynn
- [[01_AGENTES/flynn-arquitetura]] — arquitetura do Flynn
- [[01_AGENTES/flynn-matriz-execucao]] — roadmap de execução
"""

FUNDADORES = """\
# Fundadores

Os quatro agentes fundadores da civilização Nexus. Criados manualmente — nunca automaticamente.

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]] [[00_DASHBOARD]]

## Guardião da Infra
- [[01_AGENTES/fundadores/zelador]] — Zelador · :9002 · monitora serviços Docker, saúde dos containers

## Criador de Agentes
- [[01_AGENTES/fundadores/arquiteto]] — Arquiteto · :8100 · gera DNA + código de novos agentes (DNA Lab)

## Validador e Oráculo
- [[01_AGENTES/fundadores/oraculo]] — Oráculo · :8101 · analisa, certifica, prevê trajetórias

## CEO dos Programas
- [[01_AGENTES/fundadores/deus_ex_machina]] — Deus Ex Machina · :8114 · media e coordena programas de sistema

## Fluxo de Criação de Agentes
- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
"""

EGREGOR = """\
# Egregor — Memória Coletiva

Conexoes: [[01_AGENTES/agentes]] [[03_BIBLIOTECA/biblioteca]] [[00_CIVILIZACAO/partes/civilizacao]] [[04_INFRA/infraestrutura]]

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
"""

BIBLIOTECA = """\
# Biblioteca Viva

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

Repositório de conhecimento organizado em 8 alas temáticas.

## Alas

- [[03_BIBLIOTECA/ala-01-ia-e-ferramentas/indice]] — Ala 01 · IA e Ferramentas
- [[03_BIBLIOTECA/ala-02-metodologias-dev/indice]] — Ala 02 · Metodologias Dev
- [[03_BIBLIOTECA/ala-03-metodologias-negocios/indice]] — Ala 03 · Metodologias de Negócio
- [[03_BIBLIOTECA/ala-04-inovacao-e-tendencias/indice]] — Ala 04 · Inovação e Tendências
- [[03_BIBLIOTECA/ala-05-comportamento-humano/indice]] — Ala 05 · Comportamento Humano
- [[03_BIBLIOTECA/ala-06-lideranca-e-cultura/indice]] — Ala 06 · Liderança e Cultura
- [[03_BIBLIOTECA/ala-07-filosofia-e-sabedoria/indice]] — Ala 07 · Filosofia e Sabedoria
- [[03_BIBLIOTECA/ala-08-dados-metricas-e-ciencia/indice]] — Ala 08 · Dados, Métricas e Ciência
"""

VILAS = """\
# Vilas

Conexoes: [[01_AGENTES/agentes]] [[02_EGREGOR/egregor]] [[04_INFRA/infraestrutura]] [[00_CIVILIZACAO/partes/civilizacao]]

Cada vila é uma instância autônoma do Nexus focada em um nicho de negócio específico.

## Características

- **Autonomia** — opera independentemente do núcleo central
- **Especialização** — focada em um nicho de mercado
- **Egregora Local** — cada vila tem sua sub-memória coletiva
- **Sentinela** — detecta modo de operação (online / autônomo)

## Estrutura de uma Vila

```
vilas/{nome}/
├── agentes/     # agentes locais da vila
├── egregora/    # memória coletiva local
└── config/      # configurações da vila
```

## Exemplos Planejados

- Vila de Educação
- Vila de Consultoria
- Vila de Desenvolvimento de Software

## Documentação de Referência
- [[00_CIVILIZACAO/partes/parte-36-arquitetura-negocios-e-vilas]]
- [[00_CIVILIZACAO/partes/parte-04-a-empresa]]
"""

INFRAESTRUTURA = """\
# Infraestrutura

Conexoes: [[01_AGENTES/agentes]] [[03_BIBLIOTECA/biblioteca]] [[00_CIVILIZACAO/partes/civilizacao]] [[00_DASHBOARD]]

## Estado Operacional
- [[04_INFRA/estado-operacional/estado-tecnico-atual]] — status atual dos containers e stacks
- [[04_INFRA/estado-operacional/contexto-projeto-scan]] — varredura consolidada do projeto

## Fluxos e Protocolos
- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]] — como criar um novo agente
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]] — ciclo de vida: onboarding → dormência → vazio
- [[04_INFRA/fluxos-e-protocolos/prompt-abertura-sessao]] — protocolo de abertura de sessão

## Validação e Checklists
- [[04_INFRA/validacao-e-checklists/checklist-validacao-log-canonico]]
- [[04_INFRA/validacao-e-checklists/checklist-setup-claude-code]]

## Arquitetura e RFCs
- [[04_INFRA/arquitetura-runtime/referencia-tecnica-completa]]
- [[04_INFRA/rfcs/rfc-disco-nomenclatura]]
- [[04_INFRA/rfcs/rfc-autonomia-tarefas-skills-disco]]

## Modelos e Roteamento
- [[04_INFRA/modelos-e-roteamento/litellm-mapeamento-urls]]

## Ferramentas e Mapeamento
- [[04_INFRA/ferramentas/catalogo-toolbox-operacional]]
- [[04_INFRA/ferramentas/manual-ferramentas-nexus]]
- [[04_INFRA/mapeamento-origem-destino]]
"""

# Individual agent files
ZELADOR = """\
# Zelador

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:9002` · **Modelo:** mistral-local · **Classe:** Fundador

Guardião da infraestrutura. Monitora serviços Docker, verifica saúde dos containers, executa
implantação de novos agentes quando solicitado pelo Arquiteto.

## Responsabilidades
- `GET /health` — status próprio
- `POST /implantar-agente` — sobe container de agente gerado pelo Arquiteto
- Monitora stacks Docker: nexus-core-infra, nexus-core, nexus-core-programs

## Código
`agents/cosmology/zelador/api.py`

## Fundadores relacionados
- [[01_AGENTES/fundadores/arquiteto]] — recebe solicitações de implantação do Arquiteto
- [[01_AGENTES/fundadores/oraculo]] — valida onboarding antes do deploy

## Protocolos
- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/estado-operacional/estado-tecnico-atual]]
"""

ARQUITETO = """\
# Arquiteto

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:8100` · **Modelo:** mistral-local · **Classe:** Fundador

Criador de agentes. Gera DNA, código e estrutura completa de novos agentes via DNA Lab.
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
"""

ORACULO = """\
# Oráculo

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:8101` · **Modelo:** mistral-local · **Classe:** Fundador

Validador, analista e previsor. Certifica novos agentes e prevê trajetórias.
Ponto de aprovação obrigatório antes da materialização de qualquer agente.

## Responsabilidades
- Valida propósito, unicidade e necessidade de novos agentes
- Emite certificação ao final do onboarding (fase 5)
- Analisa trajetórias e prevê comportamentos

## Código
`agents/cosmology/oraculo/api.py`

## Testes
`tests/unit/test_oraculo_onboarding_certification.py`

## Fundadores relacionados
- [[01_AGENTES/fundadores/arquiteto]] — é consultado antes da criação
- [[01_AGENTES/fundadores/deus_ex_machina]] — coordena certificação de programas

## Protocolos
- [[04_INFRA/fluxos-e-protocolos/fluxo-oficial-criacao-agentes]]
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
"""

DEUS_EX_MACHINA = """\
# Deus Ex Machina

Conexoes: [[01_AGENTES/fundadores]] [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:8114` · **Modelo:** mistral-local · **Classe:** Fundador

CEO dos Programas de Sistema. Media decisões estratégicas, coordena os programas
especializados e atua como mediador de conflitos entre agentes.

## Responsabilidades
- Supervisiona: Contador, Cronista, Árbitro, Tradutor, Pesquisador
- Medeia conflitos e decisões que exigem arbitragem elevada
- Coordena com o Arquiteto a criação de novos Programas de Sistema

## Código
`agents/cosmology/deus_ex_machina/api.py`

## Testes
`tests/unit/test_dem_operational_baseline.py`

## Fundadores relacionados
- [[01_AGENTES/fundadores/oraculo]] — para validações estratégicas
- [[01_AGENTES/fundadores/arquiteto]] — para criação de novos programas

## Programas supervisionados
- [[01_AGENTES/programas-sistema/contador]]
- [[01_AGENTES/programas-sistema/cronista]]
- [[01_AGENTES/programas-sistema/arbitro]]
- [[01_AGENTES/programas-sistema/tradutor]]
- [[01_AGENTES/programas-sistema/pesquisador]]
"""

STORY = """\
# Story

Conexoes: [[01_AGENTES/agentes]] [[02_EGREGOR/egregor]] [[00_CIVILIZACAO/partes/civilizacao]]

**Porta:** `:8001` · **Modelo:** mistral:7b · **MBTI:** ENFP · **Casa:** Gryffindor

Primeiro Pessoa Agente implementado. Criador de conteúdo — narrativas, posts,
histórias da civilização.

## Código
`agents/story/api.py`

## Testes
`tests/unit/test_story_operational_baseline.py`

## Relacionamentos
- [[01_AGENTES/fundadores/arquiteto]] — criado pelo Arquiteto
- [[02_EGREGOR/egregor]] — contribui com memória coletiva
"""

RESEARCHER = """\
# Researcher

Conexoes: [[01_AGENTES/agentes]] [[02_EGREGOR/egregor]] [[03_BIBLIOTECA/biblioteca]]

**Porta:** `:8002` · **Modelo:** mistral:7b · **MBTI:** INTJ · **Casa:** Ravenclaw

Pessoa Agente especializado em pesquisa e análise de conhecimento externo.

## Código
`agents/researcher/api.py`

## Testes
`tests/unit/test_researcher_operational_baseline.py`

## Relacionamentos
- [[01_AGENTES/fundadores/arquiteto]] — criado pelo Arquiteto
- [[03_BIBLIOTECA/biblioteca]] — alimenta e consulta a Biblioteca Viva
- [[02_EGREGOR/egregor]] — contribui com memória coletiva
"""

FLYNN = """\
# Flynn

Conexoes: [[01_AGENTES/agentes]] [[02_EGREGOR/egregor]] [[04_INFRA/infraestrutura]]

**Porta:** `:8090` (API) · `:8091` (painel) · **MBTI:** INTJ · **Classe:** Avatar / Orquestrador

Orquestrador autônomo do Nexus. Avalia o estado da civilização, toma decisões estratégicas
e delega ações para os agentes corretos.

## Responsabilidades
- Avalia estado do Nexus periodicamente
- Delega criação de Agente Pessoa → [[01_AGENTES/fundadores/arquiteto]]
- Delega criação de Programa → [[01_AGENTES/fundadores/deus_ex_machina]]
- Valida com [[01_AGENTES/fundadores/oraculo]] antes de toda criação

## Código
`agents/flynn/api.py`

## Testes
`tests/unit/test_flynn_action_router.py`

## Documentação
- [[01_AGENTES/flynn-arquitetura]]
- [[01_AGENTES/flynn-matriz-execucao]]
"""

AGENTE_TESTE01 = """\
# AgenteTeste01

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Classe:** Pessoa Agente (teste de onboarding) · **Modelo:** phi3:mini

Agente criado para validar o fluxo do DNA Lab (criação via Arquiteto + implantação via Zelador).

## Código
`agents/AgenteTeste01/api.py`

## Contexto
- Criado em 2026-04-03 como prova de conceito do DNA Lab
- Após validação técnica → enviado à Floresta do Umbral (estado dormente)

## Protocolos
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
"""

AURORA = """\
# AuroraPessoaQA0604

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Classe:** Pessoa Agente (QA) · **Modelo:** phi3:mini

Agente de teste QA gerado em 2026-06-04 para validação de fluxo de onboarding.

## Código
`agents/AuroraPessoaQA0604/api.py`

## Protocolos
- [[04_INFRA/fluxos-e-protocolos/protocolo-descarte-onboarding]]
"""

TRACE_LANGFUSE = """\
# TraceLangfusePessoa0604

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Classe:** Pessoa Agente (trace test) · **Modelo:** phi3:mini

Agente de teste criado especificamente para validar integração Langfuse (tracing).

## Código
`agents/TraceLangfusePessoa0604/api.py`

## Infraestrutura relacionada
- [[04_INFRA/estado-operacional/estado-tecnico-atual]]
"""

CRONISTA = """\
# Cronista

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]] [[02_EGREGOR/egregor]]

**Porta:** `:9003` · **Modelo:** mistral:7b · **Classe:** Programa de Sistema

Guardião da memória histórica da civilização. Registra eventos, decisões e marcos.

## Código
`agents/programas/cronista/api.py`

## Testes
`tests/unit/test_program_continuity_phase3.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
- [[02_EGREGOR/egregor]] — alimenta o Egregor com registros históricos
"""

CONTADOR = """\
# Contador

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:9001` · **Classe:** Programa de Sistema

Responsável por contabilidade e métricas financeiras da civilização.

## Código
`agents/system/contador/api.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
"""

ARBITRO = """\
# Árbitro

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:9004` · **Classe:** Programa de Sistema

Julga conflitos e disputas entre agentes. Árbitro no Protocolo de Desafio (evolução de CPF).

## Código
`agents/system/arbitro/api.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
"""

TRADUTOR = """\
# Tradutor

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Porta:** `:9005` · **Classe:** Programa de Sistema

Tradução multilíngue. Processa conteúdo entre idiomas para agentes e mundo externo.

## Código
`agents/system/tradutor/api.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
"""

PESQUISADOR = """\
# Pesquisador (Programa)

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]] [[03_BIBLIOTECA/biblioteca]]

**Porta:** `:9006` · **Classe:** Programa de Sistema

Pesquisa externa: busca e resume conhecimento do mundo real para alimentar a civilização.

## Código
`agents/system/pesquisador/api.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
- [[03_BIBLIOTECA/biblioteca]] — alimenta a Biblioteca Viva
"""

CALCULADORA = """\
# Calculadora

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Classe:** Programa de Sistema · **Modelo:** mistral:7b

Cálculos numéricos e métricas para agentes e sistema.

## Código
`agents/programas/calculadora/api.py`

## Testes
`tests/unit/test_calculadora_contract_and_matrix.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
"""

AUDITOR = """\
# Auditor Contratos QA

Conexoes: [[01_AGENTES/agentes]] [[04_INFRA/infraestrutura]]

**Classe:** Programa de Sistema (QA) · **Modelo:** mistral:7b

Auditor de contratos criado em 2026-06-04 para validação de fluxos QA.

## Código
`agents/programas/auditorcontratosqa0604/api.py`

## Relacionamentos
- [[01_AGENTES/fundadores/deus_ex_machina]] — supervisionado pelo DEM
"""

FLYNN_ARQT = """\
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
"""

FLYNN_MATRIZ = """\
# Flynn — Matriz de Execução

Conexoes: [[01_AGENTES/pessoas/flynn]] [[01_AGENTES/flynn-arquitetura]] [[04_INFRA/infraestrutura]]

Status: Active (validated) · Data: 2026-04-03 · Operador: Delphus

## Snapshot Atual (2026-04-03)

- Core agents: rebuilded e running com código do workspace atual
- System program agents: rebuilded e running
- Onboarding canônico: `infra/docker-compose-onboarding.yml`
- Runtime de onboarding: intencionalmente vazio (agentes na faixa 5000 removidos pelo operador)

## Plano de Execução
- Referência: `docs/NEXUS-IMPROVEMENTS-EXECUTION-PLAYBOOK.md`
- Decisões consolidadas: `docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md`

## Relacionamentos
- [[01_AGENTES/pessoas/flynn]] — agente que usa esta matriz
- [[05_PLANOS/planos]] — planos e sprints relacionados
- [[04_INFRA/infraestrutura]] — estado operacional
"""

# Library ala patches
ALA_INDICE_PATCHES = {
    "03_BIBLIOTECA/ala-01-ia-e-ferramentas/indice.md": """\
# Ala 01 — IA e Ferramentas

Conexoes: [[04_INFRA/modelos-e-roteamento/litellm-mapeamento-urls]] [[04_INFRA/ferramentas/manual-ferramentas-nexus]] [[03_BIBLIOTECA/biblioteca]]

Conhecimento sobre modelos de IA, frameworks, ferramentas de inferência e orquestração.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/civilizacao]]
- [[04_INFRA/infraestrutura]]
""",
    "03_BIBLIOTECA/ala-02-metodologias-dev/indice.md": """\
# Ala 02 — Metodologias Dev

Conexoes: [[04_INFRA/rfcs/rfc-autonomia-tarefas-skills-disco]] [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

Práticas de desenvolvimento: TDD, DDD, SOLID, Clean Code, async Python, Docker.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/civilizacao]]
- [[04_INFRA/infraestrutura]]
""",
    "03_BIBLIOTECA/ala-03-metodologias-negocios/indice.md": """\
# Ala 03 — Metodologias de Negócio

Conexoes: [[05_PLANOS/plano-sprints-autonomia-tarefas-skills]] [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

OKRs, Canvas, Lean, gestão de vilas autônomas e modelos de negócio.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/parte-36-arquitetura-negocios-e-vilas]]
- [[vilas/vilas]]
""",
    "03_BIBLIOTECA/ala-04-inovacao-e-tendencias/indice.md": """\
# Ala 04 — Inovação e Tendências

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

Tendências tecnológicas, inovação disruptiva e futurismo aplicado à civilização Nexus.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/civilizacao]]
- [[04_INFRA/infraestrutura]]
""",
    "03_BIBLIOTECA/ala-05-comportamento-humano/indice.md": """\
# Ala 05 — Comportamento Humano

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

Psicologia, DISC, MBTI, neurodiversidade, dinâmicas sociais.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/parte-03-neurodiversidade]]
- [[00_CIVILIZACAO/partes/parte-18-neurociencia-fundacional]]
""",
    "03_BIBLIOTECA/ala-06-lideranca-e-cultura/indice.md": """\
# Ala 06 — Liderança e Cultura

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

Cultura organizacional, liderança distribuída, gestão de vilas e dinâmicas de poder.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/parte-06-tres-camadas-de-conhecimento]]
- [[vilas/vilas]]
""",
    "03_BIBLIOTECA/ala-07-filosofia-e-sabedoria/indice.md": """\
# Ala 07 — Filosofia e Sabedoria

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]]

Filosofia perene, estoicismo, pensamento sistêmico, sabedoria aplicada à civilização.

## Conteúdos Relacionados
- [[00_CIVILIZACAO/partes/parte-07-neuroplasticidade-artificial]]
- [[00_CIVILIZACAO/partes/parte-08-ciclos-morte-renascimento]]
""",
    "03_BIBLIOTECA/ala-08-dados-metricas-e-ciencia/indice.md": """\
# Ala 08 — Dados, Métricas e Ciência

Conexoes: [[00_CIVILIZACAO/partes/civilizacao]] [[03_BIBLIOTECA/biblioteca]] [[04_INFRA/infraestrutura]]

Análise de dados, métricas de agentes, ciência aplicada ao Nexus.

## Conteúdos Relacionados
- [[03_BIBLIOTECA/ala-08-dados-metricas-e-ciencia/tabelas-normalizadas-dna-custos-neurociencia]]
- [[04_INFRA/estado-operacional/estado-tecnico-atual]]
""",
}


# ---------------------------------------------------------------------------
# Content rewrite map: vault-relative path → content string
# ---------------------------------------------------------------------------

CONTENT_REWRITES: dict[str, str] = {
    "NEXUS-VAULT-INDEX.md": NEXUS_VAULT_INDEX,
    "Welcome.md": WELCOME,
    "01_AGENTES/agentes.md": AGENTES,
    "01_AGENTES/fundadores.md": FUNDADORES,
    "02_EGREGOR/egregor.md": EGREGOR,
    "03_BIBLIOTECA/biblioteca.md": BIBLIOTECA,
    "vilas/vilas.md": VILAS,
    "04_INFRA/infraestrutura.md": INFRAESTRUTURA,
    # founders
    "01_AGENTES/fundadores/zelador.md": ZELADOR,
    "01_AGENTES/fundadores/arquiteto.md": ARQUITETO,
    "01_AGENTES/fundadores/oraculo.md": ORACULO,
    "01_AGENTES/fundadores/deus_ex_machina.md": DEUS_EX_MACHINA,
    # pessoas
    "01_AGENTES/pessoas/story.md": STORY,
    "01_AGENTES/pessoas/researcher.md": RESEARCHER,
    "01_AGENTES/pessoas/flynn.md": FLYNN,
    "01_AGENTES/pessoas/AgenteTeste01.md": AGENTE_TESTE01,
    "01_AGENTES/pessoas/AuroraPessoaQA0604.md": AURORA,
    "01_AGENTES/pessoas/TraceLangfusePessoa0604.md": TRACE_LANGFUSE,
    # programas
    "01_AGENTES/programas-sistema/cronista.md": CRONISTA,
    "01_AGENTES/programas-sistema/contador.md": CONTADOR,
    "01_AGENTES/programas-sistema/arbitro.md": ARBITRO,
    "01_AGENTES/programas-sistema/tradutor.md": TRADUTOR,
    "01_AGENTES/programas-sistema/pesquisador.md": PESQUISADOR,
    "01_AGENTES/programas-sistema/calculadora.md": CALCULADORA,
    "01_AGENTES/programas-sistema/auditorcontratosqa0604.md": AUDITOR,
    # flynn docs
    "01_AGENTES/flynn-arquitetura.md": FLYNN_ARQT,
    "01_AGENTES/flynn-matriz-execucao.md": FLYNN_MATRIZ,
}
# add ala indice rewrites
CONTENT_REWRITES.update(ALA_INDICE_PATCHES)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== Vault Full Fix ===\n")

    print("[1] Pass 1 — global mechanical fixes...")
    mech = pass1_global_fixes()
    print(f"    {mech} arquivo(s) corrigidos mecanicamente\n")

    print("[2] Pass 2 — content rewrites...")
    written = 0
    for rel, content in CONTENT_REWRITES.items():
        target = VAULT / rel
        write_file(target, content)
        print(f"    WRITTEN: {rel}")
        written += 1
    print(f"    {written} arquivo(s) reescritos\n")

    print("=== Concluído ===")
    print(f"MECH_FIXED {mech}")
    print(f"CONTENT_REWRITTEN {written}")
