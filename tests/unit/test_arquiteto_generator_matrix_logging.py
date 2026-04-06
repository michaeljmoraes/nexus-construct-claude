"""Guards for Arquiteto generator matrix defaults and safe API baseline."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ArquitetoGeneratorMatrixLoggingTest(unittest.TestCase):
    """Prevent regressions in generated model matrix and shared API baseline."""

    def test_neurogenerator_uses_canonical_model_defaults(self) -> None:
        source = (ROOT / "shared" / "arquiteto" / "neuro_generator.py").read_text(encoding="utf-8")

        self.assertIn('"baixo":   "phi3:mini"', source)
        self.assertIn('"medio":   "mistral:7b"', source)
        self.assertIn('"alto":    "qwen2.5:7b"', source)
        self.assertIn('"genius":  "qwen2.5:7b"', source)
        self.assertIn('"na2": "deepseek-coder:6.7b"', source)
        self.assertIn('"na3": "mistral:7b"', source)
        self.assertIn('"na4": "qwen2.5:7b"', source)
        self.assertIn('"na6": "phi3:mini"', source)
        self.assertIn('def _ensure_canonical_model_matrix', source)
        self.assertNotIn('UNIFIED_LOG_TEMPLATE_VERSION = "nexus-log-unified-v1"', source)
        self.assertNotIn('def _ensure_observability_matrix', source)
        self.assertNotIn('"matriz_observabilidade"', source)
        self.assertNotIn('def generate_log_template', source)
        self.assertNotIn('"log_template_file": log_template_file', source)

    def test_generated_api_template_keeps_logging_guard(self) -> None:
        template = (ROOT / "shared" / "arquiteto" / "templates" / "api.py.jinja2").read_text(encoding="utf-8")

        self.assertIn("if not logging.getLogger().handlers:", template)
        self.assertIn("logger.propagate = False", template)
        self.assertIn("sys.path.insert(0, str(project_root))", template)
        self.assertNotIn('LOG_TEMPLATE_PATH = Path(__file__).parent / "log_template.yaml"', template)
        self.assertNotIn('LOG_TEMPLATE_VOLUME_RELATIVE = Path("nexus") / "log_templates" / "{{ agent_name }}.yaml"', template)
        self.assertNotIn('def _default_log_template() -> dict[str, Any]:', template)
        self.assertNotIn('def _persistir_template_log_no_volume(template_payload: dict[str, Any]) -> Optional[Path]:', template)

    def test_generated_neuro_templates_use_canonical_models(self) -> None:
        na2 = (ROOT / "shared" / "arquiteto" / "templates" / "na2_tecnico.py.jinja2").read_text(encoding="utf-8")
        na3 = (ROOT / "shared" / "arquiteto" / "templates" / "na3_intuitivo.py.jinja2").read_text(encoding="utf-8")
        na4 = (ROOT / "shared" / "arquiteto" / "templates" / "na4_emocional.py.jinja2").read_text(encoding="utf-8")
        na6 = (ROOT / "shared" / "arquiteto" / "templates" / "na6_executor.py.jinja2").read_text(encoding="utf-8")

        self.assertIn('model="deepseek-coder:6.7b"', na2)
        self.assertIn('model="mistral:7b"', na3)
        self.assertIn('model="qwen2.5:7b"', na4)
        self.assertIn('model="phi3:mini"', na6)

        for alias in ("deepseek-coder-local", "mistral-local", "qwen-local", "phi3-local"):
            self.assertNotIn(alias, na2)
            self.assertNotIn(alias, na3)
            self.assertNotIn(alias, na4)
            self.assertNotIn(alias, na6)


if __name__ == "__main__":
    unittest.main()
