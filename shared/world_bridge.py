"""
WorldBridge — ponte entre agentes Python e o mundo visual Minecraft.
Emite eventos via WebSocket para o world-server (Node.js).
Fire-and-forget: falhas de conexão não bloqueiam o agente.
"""
import asyncio
import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

WORLD_WS_URL = os.getenv("WORLD_WS_URL", "ws://world-server:8201")
WORLD_HTTP_URL = os.getenv("WORLD_HTTP_URL", "http://world-server:8200")

# Flag global: se False, WorldBridge é no-op (mundo visual desabilitado)
MUNDO_ATIVO = os.getenv("MUNDO_VISUAL_ATIVO", "true").lower() == "true"


class WorldBridge:
    """
    Emite eventos visuais para o world-server do Nexus Construct.
    Cada agente instancia um WorldBridge com seu nome.

    Uso:
        world = WorldBridge("story")
        await world.emit("missao_iniciada", {"missao": "crie um roteiro"})
        await world.emit("na3_ativo", {})
        await world.emit("missao_completa", {"legado_delta": 0.02})
    """

    def __init__(self, agente: str):
        self.agente = agente
        self._ws = None
        self._conectando = False

    async def emit(self, evento: str, dados: dict[str, Any] = {}) -> None:
        """Emite evento para o world-server. Fire-and-forget."""
        if not MUNDO_ATIVO:
            return
        asyncio.create_task(self._emit_safe(evento, dados))

    async def _emit_safe(self, evento: str, dados: dict) -> None:
        """Envia evento via HTTP (mais robusto que WS para fire-and-forget)."""
        try:
            import httpx
            payload = {"agente": self.agente, "evento": evento, "dados": dados}
            async with httpx.AsyncClient(timeout=2.0) as client:
                await client.post(f"{WORLD_HTTP_URL}/evento", json=payload)
        except Exception:
            # Falha silenciosa — mundo visual nunca bloqueia o agente
            pass

    # ── Métodos semânticos (convenência) ────────────────────────────────────

    async def missao_iniciada(self, missao: str) -> None:
        await self.emit("missao_iniciada", {"missao": missao[:80]})

    async def na_ativo(self, na: str) -> None:
        """na = 'na2', 'na3', 'na4', 'na5', 'na6'"""
        await self.emit(f"{na}_ativo", {})

    async def missao_completa(self, legado_delta: float = 0.0) -> None:
        await self.emit("missao_completa", {"legado_delta": legado_delta})

    async def erro_fertil(self, descricao: str) -> None:
        await self.emit("erro_fertil", {"descricao": descricao[:80]})

    async def modo_defensivo(self) -> None:
        await self.emit("modo_defensivo", {})

    async def sinapse(self, destino: str, descricao: str = "") -> None:
        await self.emit("sinapse", {"destino": destino, "descricao": descricao[:60]})

    async def morte(self, tipo: str = "vazia", legado_score: float = 0.0) -> None:
        """tipo = 'vazia' | 'plena'"""
        await self.emit(f"morte_{tipo}", {"legado_score": legado_score})

    async def reencarnacao(self, encarnacao: int) -> None:
        await self.emit("reencarnacao", {"encarnacao": encarnacao})
