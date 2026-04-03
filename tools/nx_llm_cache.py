#!/usr/bin/env python3
"""
nx_llm_cache.py — Cache Redis para respostas LLM repetitivas.
Uso programático:
    from tools.nx_llm_cache import LLMCache
    cache = LLMCache()
    resposta = cache.get(prompt) or cache.set(prompt, await llm.call(prompt))

CLI:
    python nx_llm_cache.py stats
    python nx_llm_cache.py get "qual o status do Qdrant?"
    python nx_llm_cache.py clear
"""
import hashlib
import json
import os
import sys
from datetime import datetime


def _redis_client():
    import redis
    host = os.getenv("REDIS_HOST", "localhost")
    port = int(os.getenv("REDIS_PORT", "6379"))
    return redis.Redis(host=host, port=port, decode_responses=True, socket_timeout=3)


class LLMCache:
    """Cache Redis para respostas LLM com TTL configurável."""

    PREFIX = "llm_cache:"
    DEFAULT_TTL = 3600  # 1 hora

    def __init__(self, ttl: int = DEFAULT_TTL):
        self.ttl = ttl
        self._r = None

    def _conn(self):
        if self._r is None:
            self._r = _redis_client()
        return self._r

    def _key(self, prompt: str, model: str = "") -> str:
        raw = f"{model}:{prompt}".strip()
        return self.PREFIX + hashlib.sha256(raw.encode()).hexdigest()[:16]

    def get(self, prompt: str, model: str = "") -> str | None:
        try:
            val = self._conn().get(self._key(prompt, model))
            if val:
                data = json.loads(val)
                return data.get("resposta")
        except Exception:
            return None

    def set(self, prompt: str, resposta: str, model: str = "") -> str:
        try:
            key = self._key(prompt, model)
            data = {"resposta": resposta, "ts": datetime.now().isoformat(), "model": model}
            self._conn().setex(key, self.ttl, json.dumps(data, ensure_ascii=False))
        except Exception:
            pass
        return resposta

    def stats(self) -> dict:
        try:
            r = self._conn()
            keys = r.keys(self.PREFIX + "*")
            return {"entradas": len(keys), "ttl_padrao": self.ttl, "prefix": self.PREFIX}
        except Exception as e:
            return {"erro": str(e)}

    def clear(self) -> int:
        try:
            r = self._conn()
            keys = r.keys(self.PREFIX + "*")
            if keys:
                r.delete(*keys)
            return len(keys)
        except Exception:
            return 0


def main():
    if len(sys.argv) < 2:
        print("Uso: nx_llm_cache.py [stats|get <prompt>|clear]")
        sys.exit(1)
    cmd = sys.argv[1]
    cache = LLMCache()
    if cmd == "stats":
        print(json.dumps(cache.stats(), indent=2, ensure_ascii=False))
    elif cmd == "get" and len(sys.argv) > 2:
        resp = cache.get(sys.argv[2])
        print(resp if resp else "(não encontrado no cache)")
    elif cmd == "clear":
        n = cache.clear()
        print(f"{n} entradas removidas do cache.")
    else:
        print("Comandos: stats | get <prompt> | clear")


if __name__ == "__main__":
    main()
