"""Shared Disc contract helpers for Nexus agents."""

from .schema import (
    build_program_disc,
    ensure_disc_autonomy_extensions,
    validate_program_disc,
    validate_skill_contract,
    validate_task_contract,
)
from .io import canonical_program_disc_path, ensure_program_disc, load_yaml_disc, persist_program_disc_snapshot
from .continuity import advance_program_continuity, install_program_continuity_middleware
from .indexer import (
    build_disc_compliance_report,
    build_disc_index_record,
    disc_document_hash,
    index_program_disc_snapshot,
    render_disc_compliance_report,
)
from .task_context import apply_task_to_disc, build_task_context, build_task_record, utc_now_iso

__all__ = [
    "build_program_disc",
    "validate_program_disc",
    "validate_task_contract",
    "validate_skill_contract",
    "ensure_disc_autonomy_extensions",
    "canonical_program_disc_path",
    "ensure_program_disc",
    "load_yaml_disc",
    "persist_program_disc_snapshot",
    "advance_program_continuity",
    "install_program_continuity_middleware",
    "disc_document_hash",
    "build_disc_index_record",
    "build_disc_compliance_report",
    "render_disc_compliance_report",
    "index_program_disc_snapshot",
    "utc_now_iso",
    "build_task_context",
    "build_task_record",
    "apply_task_to_disc",
]
