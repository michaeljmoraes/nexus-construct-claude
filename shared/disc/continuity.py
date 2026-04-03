"""NA9-lite continuity helpers for program agents."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request

from .io import persist_program_disc_snapshot

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def advance_program_continuity(
    disc: dict[str, Any],
    *,
    endpoint: str,
    status_code: int,
    recurrence_threshold: int = 3,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Advance the runtime continuity state for a program Disc.

    Repeated hits to the same endpoint with the same status code count as a
    recurrence. The next-review signal shifts from startup to monitoring and
    then to review as recurrences accumulate.
    """
    continuity = dict(disc.get("continuity", {}))
    observability = dict(disc.get("observability", {}))
    now = timestamp or _utc_now_iso()

    previous_endpoint = continuity.get("last_endpoint")
    previous_status = continuity.get("last_status_code")
    recurrence_detected = endpoint == previous_endpoint and status_code == previous_status and status_code < 500

    if recurrence_detected:
        recurrences = int(continuity.get("recurrences", 0)) + 1
        signal = "recurrence"
    else:
        recurrences = 0
        signal = "progress"

    if recurrences >= recurrence_threshold:
        next_review = "review"
    elif recurrences > 0:
        next_review = "monitoring"
    else:
        next_review = "startup"

    continuity.update(
        {
            "state": "active",
            "recurrences": recurrences,
            "recurrence_detected": recurrence_detected,
            "last_cycle": now,
            "last_event": endpoint,
            "last_endpoint": endpoint,
            "last_status_code": status_code,
            "last_signal": signal,
            "next_review": next_review,
        }
    )
    observability.update(
        {
            "last_cycle": now,
            "last_endpoint": endpoint,
            "last_status_code": status_code,
            "health": "degraded" if status_code >= 500 else observability.get("health", "unknown"),
        }
    )

    disc["continuity"] = continuity
    disc["observability"] = observability
    return disc


def install_program_continuity_middleware(
    app: FastAPI,
    *,
    name: str,
    disc: dict[str, Any],
    logger_obj: logging.Logger,
    vault_base_path: Any | None = None,
    recurrence_threshold: int = 3,
) -> None:
    """Attach a middleware that updates and persists program continuity."""

    @app.middleware("http")
    async def _continuity_middleware(request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        try:
            response = await call_next(request)
        except Exception:
            updated_disc = advance_program_continuity(
                disc,
                endpoint=request.url.path,
                status_code=500,
                recurrence_threshold=recurrence_threshold,
            )
            try:
                await persist_program_disc_snapshot(
                    name=name,
                    disc=updated_disc,
                    vault_base_path=vault_base_path,
                )
            except Exception as exc:
                logger_obj.warning("[Disc] %s continuity persist falhou: %s", name, exc)
            raise
        else:
            updated_disc = advance_program_continuity(
                disc,
                endpoint=request.url.path,
                status_code=response.status_code,
                recurrence_threshold=recurrence_threshold,
            )
            try:
                await persist_program_disc_snapshot(
                    name=name,
                    disc=updated_disc,
                    vault_base_path=vault_base_path,
                )
            except Exception as exc:
                logger_obj.warning("[Disc] %s continuity persist falhou: %s", name, exc)
            return response
