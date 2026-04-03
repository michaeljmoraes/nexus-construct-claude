"""
Flynn Checkpoint — pause e resume de atividades.
Permite que Flynn salve onde estava e retome mais tarde.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("flynn.checkpoint")

_here = Path(__file__).parent
CHECKPOINT_PATH = _here / "checkpoint.json"


def salvar(
    missao: str,
    estado: dict[str, Any],
    progresso: str = "",
    na_ativos: Optional[list] = None,
) -> dict:
    """Salva o estado atual de Flynn para retomada posterior."""
    checkpoint = {
        "timestamp": datetime.now().isoformat(),
        "missao": missao,
        "progresso": progresso or "Atividade pausada pelo Delphus.",
        "na_ativos_ao_pausar": na_ativos or [],
        "estado": {
            "na2_output": estado.get("na2_output", ""),
            "na3_output": estado.get("na3_output", ""),
            "na4_output": estado.get("na4_output", ""),
            "na6_output": estado.get("na6_output", ""),
            "contexto_adicional": estado.get("contexto_adicional", ""),
            "proxima_fase": estado.get("proxima_fase", ""),
            "resposta_parcial": estado.get("resposta", ""),
        },
        "pode_retomar": True,
        "instrucao_retomada": (
            f"Retomando atividade pausada em {datetime.now().strftime('%H:%M')}. "
            f"Missão original: {missao}. "
            f"Progresso anterior: {progresso}. "
            "Continue de onde parou."
        ),
    }

    CHECKPOINT_PATH.write_text(
        json.dumps(checkpoint, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info(f"[Checkpoint] Estado salvo: '{missao}' | NAs: {na_ativos}")
    return checkpoint


def carregar() -> Optional[dict]:
    """Carrega o último checkpoint salvo."""
    if not CHECKPOINT_PATH.exists():
        return None
    try:
        return json.loads(CHECKPOINT_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        logger.error(f"[Checkpoint] Erro ao carregar: {e}")
        return None


def existe() -> bool:
    """Verifica se existe um checkpoint para retomar."""
    return CHECKPOINT_PATH.exists()


def limpar() -> None:
    """Remove o checkpoint após retomada bem-sucedida."""
    if CHECKPOINT_PATH.exists():
        CHECKPOINT_PATH.unlink()
        logger.info("[Checkpoint] Checkpoint limpo após retomada.")
