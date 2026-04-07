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

    return await delegar_missao_com_task(
        destino=destino,
        descricao=descricao,
        contexto=contexto,
    )


async def delegar_missao_com_task(
    *,
    destino: str,
    descricao: str,
    contexto: str = "",
    task_id: str | None = None,
    parent_task_id: str | None = None,
    root_task_id: str | None = None,
    requested_by: str = "flynn",
    owned_by: str | None = None,
) -> dict[str, Any]:
    """Envia missão com contexto opcional de task para rastreabilidade cross-agent."""

    url_base = _resolver_url(destino)
    texto = descricao.strip()
    if contexto.strip():
        texto = f"{texto}\n\nContexto operacional:\n{contexto.strip()}"

    payload: dict[str, Any] = {
        "descricao": texto,
        "requested_by": requested_by,
        "owned_by": owned_by or destino.lower(),
    }
    if task_id:
        payload["task_id"] = task_id
    if parent_task_id:
        payload["parent_task_id"] = parent_task_id
    if root_task_id:
        payload["root_task_id"] = root_task_id

    async with httpx.AsyncClient(timeout=DELEGATION_TIMEOUT_SECONDS) as client:
        response = await client.post(f"{url_base}/missao", json=payload)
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
        "payload": payload,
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
    task_id: str | None = None,
    parent_task_id: str | None = None,
    root_task_id: str | None = None,
    requested_by: str = "flynn",
    owned_by: str = "arquiteto",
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
        "requested_by": requested_by,
        "owned_by": owned_by,
    }
    if task_id:
        payload["task_id"] = task_id
    if parent_task_id:
        payload["parent_task_id"] = parent_task_id
    if root_task_id:
        payload["root_task_id"] = root_task_id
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


async def implantar_agente(
    *,
    nome: str,
    tipo: str = "pessoa",
    porta: int,
    env_extras: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Solicita ao Zelador o build + run do container do agente recém-criado."""
    url_base = _resolver_url("zelador")
    payload: dict[str, Any] = {
        "nome": nome,
        "tipo": tipo,
        "porta": porta,
        "env_extras": env_extras or {},
    }
    async with httpx.AsyncClient(timeout=DELEGATION_TIMEOUT_SECONDS) as client:
        response = await client.post(f"{url_base}/implantar-agente", json=payload)
        try:
            body = response.json()
        except Exception:
            body = {"texto": response.text}
    return {
        "destino": "zelador",
        "url": url_base,
        "status_code": response.status_code,
        "ok": response.is_success,
        "resposta": body,
        "payload": payload,
    }


async def aguardar_health_agente(
    nome: str,
    porta: int,
    timeout: float = 90.0,
    intervalo: float = 5.0,
) -> dict[str, Any]:
    """Faz polling do /health do novo agente até obter 200 ou esgotar o timeout."""
    # Endereço interno Docker usa container_name; localmente usa localhost
    nome_normalizado = nome.lower().replace(" ", "-")
    urls_candidatas = [
        f"http://person-{nome_normalizado}:{porta}/health",
        f"http://program-{nome_normalizado}:{porta}/health",
        f"http://localhost:{porta}/health",
    ]
    inicio = __import__("time").monotonic()
    ultimo_erro = ""
    tentativas = 0
    while (__import__("time").monotonic() - inicio) < timeout:
        tentativas += 1
        for url in urls_candidatas:
            try:
                async with httpx.AsyncClient(timeout=4.0) as client:
                    r = await client.get(url)
                    if r.status_code == 200:
                        return {
                            "ok": True,
                            "status_code": 200,
                            "url": url,
                            "tentativas": tentativas,
                            "elapsed_s": round(__import__("time").monotonic() - inicio, 1),
                        }
            except Exception as exc:
                ultimo_erro = str(exc)
        await asyncio.sleep(intervalo)
    return {
        "ok": False,
        "ultimo_erro": ultimo_erro,
        "tentativas": tentativas,
        "elapsed_s": round(__import__("time").monotonic() - inicio, 1),
    }


async def delegar_para_arquiteto(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("arquiteto", descricao, contexto)


async def delegar_para_zelador(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("zelador", descricao, contexto)


async def delegar_para_oraculo(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("oraculo", descricao, contexto)


async def delegar_para_dem(descricao: str, contexto: str = "") -> dict[str, Any]:
    return await delegar_missao("dem", descricao, contexto)
