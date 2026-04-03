"""Delegação operacional do Flynn para outros agentes da civilização."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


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

    async with httpx.AsyncClient(timeout=60.0) as client:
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


async def delegar_para_arquiteto(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("arquiteto", descricao, contexto)


async def delegar_para_zelador(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("zelador", descricao, contexto)


async def delegar_para_oraculo(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("oraculo", descricao, contexto)


async def delegar_para_dem(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("dem", descricao, contexto)
