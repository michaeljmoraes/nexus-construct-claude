"""
NA Bus — Canal de atividade compartilhado entre os NeuroAgentes de Flynn.
Permite que o CPF e os NAs publiquem logs sem import circular com api.py.
Feed persiste em disco para sobreviver a restarts do container.
"""
import json
from collections import deque
from datetime import datetime
from pathlib import Path
import time

_FEED_PATH = Path(__file__).parent / "na_feed_cache.json"

# Feed por neurônio (últimas 15 entradas cada)
_na_logs: dict[str, deque] = {f"na{i}": deque(maxlen=15) for i in range(1, 9)}
# Feed global em ordem cronológica reversa (mais recente primeiro, últimas 50)
_global_feed: deque = deque(maxlen=50)
# Conjunto de NAs atualmente em execução (real-time)
_running: set = set()
_last_entry_key: tuple[str, str, str] | None = None
_last_entry_ts: float = 0.0
_DEDUP_WINDOW_SECONDS = 1.5


def _load_from_disk() -> None:
    """Carrega feed do disco ao inicializar (sobrevive a restarts)."""
    if not _FEED_PATH.exists():
        return
    try:
        data = json.loads(_FEED_PATH.read_text(encoding="utf-8"))
        for entry in reversed(data.get("feed", [])):
            _global_feed.appendleft(entry)
            na_id = entry.get("na", "")
            bucket = _na_logs.get(na_id)
            if bucket is not None:
                bucket.appendleft(entry)
    except Exception:
        pass


def _save_to_disk() -> None:
    """Salva feed atual em disco."""
    try:
        _FEED_PATH.write_text(
            json.dumps({"feed": list(_global_feed)}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass


# Carregar na inicialização do módulo
_load_from_disk()


def na_log(na_id: str, msg: str, nivel: str = "info") -> None:
    """Publica atividade de um neurônio no bus."""
    global _last_entry_key, _last_entry_ts
    now = time.time()
    key = (na_id, msg, nivel)
    if _last_entry_key == key and (now - _last_entry_ts) <= _DEDUP_WINDOW_SECONDS:
        return

    entry = {
        "ts": datetime.now().strftime("%H:%M:%S"),
        "na": na_id,
        "msg": msg,
        "nivel": nivel,
    }
    bucket = _na_logs.get(na_id)
    if bucket is not None:
        bucket.appendleft(entry)
    _global_feed.appendleft(entry)
    _last_entry_key = key
    _last_entry_ts = now
    _save_to_disk()


def na_start(na_id: str) -> None:
    """Marca um neurônio como em execução (aparece no painel imediatamente)."""
    _running.add(na_id)


def na_done(na_id: str) -> None:
    """Remove o neurônio do conjunto de execução."""
    _running.discard(na_id)


def get_running() -> list[str]:
    """Retorna lista de NAs atualmente em execução."""
    return list(_running)


def get_na_log(na_id: str) -> list:
    """Retorna log recente de um neurônio específico."""
    return list(_na_logs.get(na_id, []))


def get_feed(limit: int = 50) -> list:
    """Retorna feed global combinado (mais recente primeiro)."""
    return list(_global_feed)[:limit]


def clear() -> None:
    """Limpa todos os logs (usado entre missões se necessário)."""
    for b in _na_logs.values():
        b.clear()
    _global_feed.clear()
    _running.clear()
