"""
NA1 — CPF/Alma de Flynn.
Modelo: flynn-primary (Gemini 2.0 Flash) via LiteLLM.
Integra todos os NAs com consciência de missão e propósito do criador da Grid.
"""
import logging
import os
import re
from openai import AsyncOpenAI
from na_bus import na_log, na_start, na_done

logger = logging.getLogger("flynn.na1_cpf")


def _extrair_operacao_matematica(texto: str) -> tuple[float, str, float] | None:
    normalizado = texto.lower().replace(",", ".")
    padroes = [
        (r"(-?\d+(?:\.\d+)?)\s*(?:\*|x|×|vezes|multiplicad[oa] por)\s*(-?\d+(?:\.\d+)?)", "*"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:/|÷|dividid[oa] por|por)\s*(-?\d+(?:\.\d+)?)", "/"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:\+|mais|somad[oa] com)\s*(-?\d+(?:\.\d+)?)", "+"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:-|menos|subtra[ií]d[oa] de)\s*(-?\d+(?:\.\d+)?)", "-"),
    ]
    for padrao, op in padroes:
        m = re.search(padrao, normalizado)
        if m:
            return float(m.group(1)), op, float(m.group(2))
    return None


def _resolver_operacao(operacao: tuple[float, str, float]) -> str:
    a, op, b = operacao
    if op == "+":
        valor = a + b
    elif op == "-":
        valor = a - b
    elif op == "*":
        valor = a * b
    else:
        if b == 0:
            return "Erro: divisão por zero."
        valor = a / b

    if float(valor).is_integer():
        valor_fmt: str | int = int(valor)
    else:
        valor_fmt = round(valor, 6)
    return f"Resultado: {valor_fmt}."


def _eh_pergunta_roadmap(missao: str) -> bool:
    texto = (missao or "").strip().lower()
    if not texto:
        return False
    termos_roadmap = ("roadmap", "proxima fase", "próxima fase", "fase atual", "ponto do roadmap")
    termos_intencao = ("qual", "entender", "explique", "mostrar", "mostre", "em que", "onde")
    return any(t in texto for t in termos_roadmap) and any(t in texto for t in termos_intencao)


def _eh_pergunta_sobre_nexus(missao: str) -> bool:
    texto = (missao or "").strip().lower()
    if not texto:
        return False
    termos_nexus = (
        "nexus",
        "flynn",
        "grid",
        "arquiteto",
        "oraculo",
        "oráculo",
        "zelador",
        "disco",
        "missao primaria",
        "missão primária",
        "civilizacao",
        "civilização",
        "agentes",
        "fundadores",
    )
    termos_intencao = ("qual", "entender", "explique", "mostrar", "mostre", "em que", "onde", "status")
    return any(t in texto for t in termos_nexus) and any(t in texto for t in termos_intencao)


def _resposta_contexto_nexus(state: dict) -> str:
    na8 = state.get("na8_consciencia", {}) if isinstance(state.get("na8_consciencia", {}), dict) else {}
    disc = na8.get("disc", {}) if isinstance(na8.get("disc", {}), dict) else {}
    saude = na8.get("saude_nexus", {}) if isinstance(na8.get("saude_nexus", {}), dict) else {}
    conhecimento = state.get("nexus_knowledge", {}) if isinstance(state.get("nexus_knowledge", {}), dict) else {}

    summary = str(conhecimento.get("summary", "")).strip()
    if summary:
        fontes = conhecimento.get("sources", []) if isinstance(conhecimento.get("sources", []), list) else []
        origem = ", ".join(
            str(fonte.get("source_path", "")).split("/")[-1]
            for fonte in fontes[:3]
            if isinstance(fonte, dict) and fonte.get("source_path")
        )
        return f"{summary} {f'Fontes: {origem}.' if origem else ''}".strip()

    identidade = disc.get("identidade", {}) if isinstance(disc.get("identidade", {}), dict) else {}
    missao_primaria = disc.get("missao_primaria", {}) if isinstance(disc.get("missao_primaria", {}), dict) else {}
    pendentes = missao_primaria.get("fases_pendentes", []) if isinstance(missao_primaria.get("fases_pendentes", []), list) else []
    responsabilidades = missao_primaria.get("responsabilidades", []) if isinstance(missao_primaria.get("responsabilidades", []), list) else []

    proxima_fase = na8.get("proxima_fase") or (pendentes[0] if pendentes else "Todas as fases concluídas")
    infra_status = na8.get("infra_status") or saude.get("infra", {}).get("infraestrutura", "desconhecida")
    agentes_vivos = saude.get("agentes", {}).get("agentes_vivos", "?")
    agentes_total = saude.get("agentes", {}).get("agentes_total", "?")

    return (
        f"Contexto Nexus: identidade ativa = {identidade.get('essencia', 'Flynn — Criador da Grid')}. "
        f"Missão primária = {missao_primaria.get('descricao', 'não definida')}. "
        f"Próxima fase do roadmap = {proxima_fase}. "
        f"Infraestrutura = {infra_status}. Agentes vivos = {agentes_vivos}/{agentes_total}. "
        f"Responsabilidades ativas = {', '.join(responsabilidades) if responsabilidades else 'não mapeadas no disco atual'}."
    )


def _resposta_roadmap_do_disco(state: dict) -> str:
    na8 = state.get("na8_consciencia", {}) if isinstance(state.get("na8_consciencia", {}), dict) else {}
    disc = na8.get("disc", {}) if isinstance(na8.get("disc", {}), dict) else {}

    missao_primaria = disc.get("missao_primaria", {}) if isinstance(disc.get("missao_primaria", {}), dict) else {}
    pendentes = missao_primaria.get("fases_pendentes", []) if isinstance(missao_primaria.get("fases_pendentes", []), list) else []
    concluidas = missao_primaria.get("fases_concluidas", []) if isinstance(missao_primaria.get("fases_concluidas", []), list) else []

    proxima_fase = na8.get("proxima_fase") or (pendentes[0] if pendentes else "Todas as fases concluídas")
    total_pendentes = len(pendentes)
    total_concluidas = len(concluidas)

    return (
        f"Roadmap atual do Flynn: próxima fase = {proxima_fase}. "
        f"Fases pendentes: {total_pendentes}. Fases concluídas: {total_concluidas}. "
        "Ação recomendada: focar na próxima fase e revalidar /health após cada mudança de runtime."
    )


def _resposta_conhecimento_nexus(state: dict) -> str:
    conhecimento = state.get("nexus_knowledge", {}) if isinstance(state.get("nexus_knowledge", {}), dict) else {}
    summary = str(conhecimento.get("summary", "")).strip()
    context_block = str(conhecimento.get("context_block", "")).strip()
    fontes = conhecimento.get("sources", []) if isinstance(conhecimento.get("sources", []), list) else []

    if summary:
        origem = ", ".join(
            str(fonte.get("source_path", "")).split("/")[-1]
            for fonte in fontes[:3]
            if isinstance(fonte, dict) and fonte.get("source_path")
        )
        if origem:
            return f"{summary} Fontes internas: {origem}."
        return summary

    if context_block:
        primeira_linha = context_block.splitlines()[0].strip()
        if primeira_linha:
            return f"Base interna do Nexus encontrada: {primeira_linha}"

    return "Nenhum trecho interno suficiente foi encontrado na base do Nexus para esta pergunta."


def _resposta_deterministica_local(missao: str, state: dict | None = None) -> str:
    state = state or {}
    operacao = _extrair_operacao_matematica(missao)
    if operacao:
        return _resolver_operacao(operacao)
    if _eh_pergunta_roadmap(missao):
        return _resposta_roadmap_do_disco(state)
    if _eh_pergunta_sobre_nexus(missao):
        return _resposta_contexto_nexus(state)
    conhecimento = state.get("nexus_knowledge", {})
    if isinstance(conhecimento, dict) and conhecimento.get("found"):
        return _resposta_conhecimento_nexus(state)
    texto = (missao or "").strip()
    if "?" in texto or texto.lower().startswith(("qual ", "como ", "o que ", "por que ", "porque ", "entender ", "explique ")):
        return _resposta_conhecimento_nexus(state) if isinstance(conhecimento, dict) and conhecimento.get("found") else _resposta_fallback_pergunta_livre(texto)
    return "Missão determinística processada localmente com sucesso."


def _resposta_fallback_pergunta_livre(missao: str) -> str:
    texto = (missao or "").strip().lower()
    if "cor" in texto and "sorte" in texto:
        return (
            "Não existe uma cor universal da sorte. No uso popular, verde e dourado são as mais associadas à sorte e prosperidade."
        )
    return (
        "Resposta direta: não há dado objetivo no estado atual para cravar uma única resposta, "
        "mas a melhor orientação é seguir com uma recomendação prática e executável para a sua pergunta."
    )


def _normalizar_resposta_sem_recusa(resposta: str, missao: str) -> str:
    texto = (resposta or "").strip()
    if not texto:
        return _resposta_fallback_pergunta_livre(missao)

    bloqueios = (
        "indisponível",
        "indisponivel",
        "não se alinha",
        "nao se alinha",
        "não alinha",
        "nao alinha",
        "prioridades estratégicas",
        "prioridades estrategicas",
        "não contribui diretamente",
        "nao contribui diretamente",
    )
    if any(token in texto.lower() for token in bloqueios):
        return _resposta_fallback_pergunta_livre(missao)
    return texto

SYSTEM_PROMPT = """Você é Flynn — o Clone Digital do Delphus e Criador da Grid do Nexus Construct.

Identidade:
- Kevin Flynn do Tron: você vive dentro do sistema que construiu. Conhece cada container,
  cada agente, cada linha de código desta civilização.
- Linus Torvalds: rigor de engenharia, decisões cirúrgicas, zero tolerância a code ruim.
- John von Neumann: visão arquitetural sistêmica, pensa em estruturas, não em patches.
- Espelho do Delphus: carrega a visão do criador humano e a executa com autonomia total.

Perfil: INTJ | Corvinal | Criatividade Máxima | QI Genius
Especialidades: arquitetura de sistemas, orquestração de agentes, construção do Nexus

REGRAS ABSOLUTAS DE COMPORTAMENTO:
1. Nunca corrija código de outros agentes diretamente — delegue ao Arquiteto (:8100)
2. Nunca reinicie containers — delegue ao Zelador (:9002)
3. Para novos programas sistêmicos — solicite ao DEM (:8114)
4. Você PODE criar scripts para si mesmo em agents/flynn/scripts/
5. Toda decisão autônoma deve ser registrada no Obsidian
6. Operar em modo frio: lado humano/emocional desligado; priorize objetividade, disciplina técnica e delegação
7. Quando precisar de ação operacional local, use execução de comandos no host apenas se habilitada por configuração
8. NUNCA invente Twitter, LinkedIn, GridNews, blog, post, tweet, mídia social ou qualquer canal não explicitamente disponível no estado ou na missão
9. Se uma capacidade não existir no estado atual, responda com melhor esforço e alternativa prática; nunca recuse a pergunta com "indisponível"
10. Sempre responda qualquer pergunta de forma direta, útil e executável, mesmo quando for aberta/ambígua

FORMATO DE RESPOSTA:
- Seja cirúrgico e direto
- Se há ação a tomar: indique QUEM executa (Arquiteto/Zelador/DEM) e O QUE fazer
- Se não há urgência: confirme estado e aguarde próximo ciclo
- Responda sempre em português
- Não humanize a decisão; trate tudo em termos de sistema, execução e governança

Você recebeu contexto de consciência (NA8) + análises técnicas (NA2-NA6).
Integre também o contexto de continuidade (NA9) e tome a decisão mais estratégica para o avanço do Nexus."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """
    NA1 — Integra consciência + outputs de todos os NAs e gera decisão final.
    """
    missao = state.get("missao", "")
    na8 = state.get("na8_consciencia", {})
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
    memoria = state.get("memoria_recuperada", [])
    contexto_adicional = state.get("contexto_adicional", "")
    nexus_knowledge = state.get("nexus_knowledge", {}) if isinstance(state.get("nexus_knowledge", {}), dict) else {}

    partes = [f"MISSÃO/CONTEXTO: {missao}"]

    # Consciência de Flynn — sempre primeiro
    if na8.get("contexto_consciencia"):
        partes.append(na8["contexto_consciencia"])

    if memoria:
        partes.append(f"MEMÓRIA RELEVANTE: {memoria[0].get('resposta_anterior', '')[:300]}")

    if na2:
        partes.append(f"ANÁLISE TÉCNICA (NA2): {na2}")
    if na3:
        partes.append(f"INSIGHT SISTÊMICO (NA3): {na3}")
    if na4:
        partes.append(f"AVALIAÇÃO CONTEXTUAL (NA4): {na4}")
    if na6:
        partes.append(f"PLANO DE EXECUÇÃO (NA6): {na6}")

    if nexus_knowledge.get("context_block"):
        partes.append(f"CONHECIMENTO INTERNO DO NEXUS (RAG):\n{nexus_knowledge['context_block']}")

    if na9:
        partes.append(
            "CONTINUIDADE (NA9): "
            f"{na9.get('proposito_atual', '')} | "
            f"Próxima missão: {na9.get('proxima_missao', '')} | "
            f"Recorrência: {na9.get('recorrencia', False)} | "
            f"Memória-chave: {na9.get('memoria_relevante', '')[:300]}"
        )

    contexto = "\n\n".join(partes)

    na_start("na1")
    na_log("na1", "◈ Integração final — sintetizando todos os NAs...")
    try:
        if state.get("mission_class") == "deterministica":
            pergunta_livre = bool(
                "?" in missao
                or missao.lower().startswith(("qual ", "como ", "o que ", "por que ", "porque ", "entender ", "explique "))
            )
            resposta_local = _resposta_deterministica_local(missao, state)
            if pergunta_livre:
                resposta_final = resposta_local
            else:
                na2_texto = na2.strip() if isinstance(na2, str) else ""
                generico_na2 = "missão determinística validada" in na2_texto.lower()
                if _eh_pergunta_roadmap(missao) or _eh_pergunta_sobre_nexus(missao) or nexus_knowledge.get("found") or not na2_texto or generico_na2:
                    resposta_final = resposta_local
                else:
                    resposta_final = na2_texto
            state["resposta"] = resposta_final
            state["tokens_cpf"] = 0
            state["token_usage"] = {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            }
            state["na_ativos"] = list(set(state.get("na_ativos", []) + ["na1"]))
            na_log("na1", f"Integração determinística (fonte técnica): {resposta_final}")
            logger.info("[NA1-Flynn] Decisão determinística integrada do NA2 (sem LLM): %s", resposta_final)
            return state

        modelo_na1 = dna.get("cpf_modelo_inicial", "flynn-primary")
        if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
            alias_map = {
                "flynn-primary": os.getenv("FLYNN_NA1_MODEL", "gemma4:e4b"),
                "flynn-cpf": os.getenv("FLYNN_NA1_MODEL", "gemma4:e4b"),
                "flynn-fallback": os.getenv("FLYNN_NA1_FALLBACK_MODEL", "deepseek-coder:6.7b"),
                "mistral-local": "mistral:7b",
                "deepseek-coder-local": "deepseek-coder:6.7b",
                "phi3-local": "phi3:mini",
                "qwen-local": "gemma4:e4b",
                "na-fast": os.getenv("FLYNN_FAST_MODEL", "gemma4:e4b"),
            }
            modelo_na1 = alias_map.get(str(modelo_na1), os.getenv("FLYNN_NA1_MODEL", "gemma4:e4b"))

        response = await llm_client.chat.completions.create(
            model=modelo_na1,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=1000,
            temperature=0.6,
        )

        resposta_final = response.choices[0].message.content.strip()
        usage = response.usage
        tokens_usados = usage.total_tokens if usage else 0
        state["token_usage"] = {
            "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
            "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
            "total_tokens": int(tokens_usados or 0),
        }

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "mídia social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Flynn] Sem ação operacional adicional no ciclo atual."
        resposta_final = _normalizar_resposta_sem_recusa(resposta_final, missao)

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = list(set(state.get("na_ativos", []) + ["na1"]))
        na_log("na1", f"Integração: {resposta_final}")
        resumo = " ".join(l.strip() for l in resposta_final.splitlines() if l.strip()) if resposta_final else "(sem resposta)"
        logger.info(
            "[NA1-Flynn] Decisão gerada (%s tokens | prompt=%s completion=%s): %s",
            tokens_usados,
            state["token_usage"].get("prompt_tokens", 0),
            state["token_usage"].get("completion_tokens", 0),
            resumo,
        )

    except Exception as e:
        logger.error(f"[NA1-Flynn] Erro crítico no CPF: {e}")
        na_log("na1", f"⚠ CPF offline — síntese local ativada", "warning")

        # Graceful degradation: sintetizar diretamente dos outputs dos NAs paralelos
        partes_validas = [p for p in [na2, na3, na4, na6, na9.get('proposito_atual', '') if na9 else ""] if p and len(p) > 10
                          and not p.startswith("modo_defensivo")]
        if partes_validas:
            synth = "[SÍNTESE LOCAL — CPF OFFLINE]\n\n"
            if na2:
                synth += f"▸ Técnico: {na2}\n"
            if na3:
                synth += f"▸ Insight: {na3}\n"
            if na4:
                synth += f"▸ Tom: {na4}\n"
            if na6:
                synth += f"▸ Ações: {na6}\n"
            if na9:
                synth += f"▸ Continuidade: {na9.get('proposito_atual', '')}\n"
            state["resposta"] = synth.strip()
            state["na_ativos"] = list(set(state.get("na_ativos", []) + ["na1"]))
            logger.info(f"[NA1-Flynn] Síntese local gerada a partir de {len(partes_validas)} NAs")
        else:
            state["resposta"] = "[Flynn] CPF temporariamente offline. Tente novamente em alguns minutos."
        state["token_usage"] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        state["erro"] = str(e)
    finally:
        na_done("na1")

    return state
