"""
NA1 — CPF/Alma de Flynn.
Modelo: flynn-primary (Gemini 2.0 Flash) via LiteLLM.
Integra todos os NAs com consciência de missão e propósito do criador da Grid.
"""
import logging
from openai import AsyncOpenAI
from na_bus import na_log, na_start, na_done

logger = logging.getLogger("flynn.na1_cpf")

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
9. Se uma capacidade não existir no estado atual, diga "indisponível" e proponha apenas o que for realmente executável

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

    if na9:
        partes.append(
            "CONTINUIDADE (NA9): "
            f"{na9.get('proposito_atual', '')} | "
            f"Recorrência: {na9.get('recorrencia', False)} | "
            f"Memória-chave: {na9.get('memoria_relevante', '')[:300]}"
        )

    contexto = "\n\n".join(partes)

    na_start("na1")
    na_log("na1", "◈ Integração final — sintetizando todos os NAs...")
    try:
        response = await llm_client.chat.completions.create(
            model=dna.get("cpf_modelo_inicial", "flynn-primary"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=1000,
            temperature=0.6,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "mídia social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Flynn] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = list(set(state.get("na_ativos", []) + ["na1"]))
        na_log("na1", f"Integração: {resposta_final}")
        logger.info(f"[NA1-Flynn] Decisão gerada ({tokens_usados} tokens): {resposta_final}")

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
        state["erro"] = str(e)
    finally:
        na_done("na1")

    return state
