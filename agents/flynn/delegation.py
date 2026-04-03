"""Delegação operacional do Flynn para outros agentes da civilização."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


DELEGATION_TIMEOUT_SECONDS = float(os.getenv("FLYNN_DELEGATION_TIMEOUT_SECONDS", "300"))


@dataclass(frozen=True)
class Destination:
    nome: str
    url_env: str
    default_url: str


DESTINOS: dict[str, Destination] = {
    "arquiteto": Destination("arquiteto", "ARQUITETO_URL", "http://nexus-arquiteto:8100"),
    "zelador": Destination("zelador", "ZELADOR_URL", "http://nexus-zelador:9002"),
    "oraculo": Destination("oraculo", "ORACULO_URL", "http://nexus-oraculo:8101"),
    "dem": Destination("dem", "DEM_URL", "http://nexus-dem:8114"),
}


def _resolver_url(destino: str) -> str:
    info = DESTINOS.get(destino.lower())
    if info is None:
        raise ValueError(f"Destino de delegação desconhecido: {destino}")
    return os.getenv(info.url_env, info.default_url)


async def delegar_missao(destino: str, descricao: str, contexto: str = "") -> dict[str, Any]:
    """Envia uma missão textual para um agente alvo via POST /missao."""

    url_base = _resolver_url(destino)
    texto = descricao.strip()
    if contexto.strip():
        texto = f"{texto}\n\nContexto operacional:\n{contexto.strip()}"

    async with httpx.AsyncClient(timeout=DELEGATION_TIMEOUT_SECONDS) as client:
        response = await client.post(f"{url_base}/missao", json={"descricao": texto})
        try:
            body = response.json()
        except Exception:
            body = {"texto": response.text}

    return {
        "destino": destino.lower(),
        "url": url_base,
        "status_code": response.status_code,
        "ok": response.is_success,
        "resposta": body,
    }


async def criar_agente(
    *,
    nome: str,
    proposito: str,
    porta: int,
    tipo: str = "pessoa",
    contexto: str = "",
    qi_nivel: str = "baixo",
    qe_nivel: str = "medio",
    criatividade: str = "media",
    missoes_especializadas: list[str] | None = None,
    neuro_weights: dict[str, Any] | None = None,
    personalidade: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Solicita ao Arquiteto a criação material de um novo agente."""

    url_base = _resolver_url("arquiteto")
    payload: dict[str, Any] = {
        "nome": nome,
        "tipo": tipo,
        "proposito": proposito,
        "contexto": contexto,
        "porta": porta,
        "qi_nivel": qi_nivel,
        "qe_nivel": qe_nivel,
        "criatividade": criatividade,
        "missoes_especializadas": missoes_especializadas or [],
    }
    if neuro_weights is not None:
        payload["neuro_weights"] = neuro_weights
    if personalidade is not None:
        payload["personalidade"] = personalidade

    async with httpx.AsyncClient(timeout=DELEGATION_TIMEOUT_SECONDS) as client:
        response = await client.post(f"{url_base}/criar-agente", json=payload)
        try:
            body = response.json()
        except Exception:
            body = {"texto": response.text}

    return {
        "destino": "arquiteto",
        "url": url_base,
        "status_code": response.status_code,
        "ok": response.is_success,
        "resposta": body,
        "payload": payload,
    }


async def delegar_para_arquiteto(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("arquiteto", descricao, contexto)


async def delegar_para_zelador(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("zelador", descricao, contexto)


async def delegar_para_oraculo(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("oraculo", descricao, contexto)


async def delegar_para_dem(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("dem", descricao, contexto)
