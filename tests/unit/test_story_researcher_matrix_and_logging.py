"""Guards for Story/Researcher model matrix and API logging anti-dup pattern."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class StoryResearcherMatrixAndLoggingTest(unittest.TestCase):
    """Keep canonical local model names and stable logging pattern."""

    def test_story_uses_canonical_local_model_names(self) -> None:
        story_dna = (ROOT / "agents" / "story" / "dna.yaml").read_text(encoding="utf-8")
        story_na1 = (ROOT / "agents" / "story" / "neuro" / "na1_cpf.py").read_text(encoding="utf-8")
        story_na2 = (ROOT / "agents" / "story" / "neuro" / "na2_tecnico.py").read_text(encoding="utf-8")
        story_na3 = (ROOT / "agents" / "story" / "neuro" / "na3_intuitivo.py").read_text(encoding="utf-8")
        story_na4 = (ROOT / "agents" / "story" / "neuro" / "na4_emocional.py").read_text(encoding="utf-8")
        story_na6 = (ROOT / "agents" / "story" / "neuro" / "na6_executor.py").read_text(encoding="utf-8")

        self.assertIn("cpf_modelo_inicial: mistral:7b", story_dna)
        self.assertIn("na2: deepseek-coder:6.7b", story_dna)
        self.assertIn("na3: mistral:7b", story_dna)
        self.assertIn("na4: qwen2.5:7b", story_dna)
        self.assertIn("na6: phi3:mini", story_dna)

        self.assertIn('model=dna.get("cpf_modelo_inicial", "mistral:7b")', story_na1)
        self.assertIn('model="deepseek-coder:6.7b"', story_na2)
        self.assertIn('model="mistral:7b"', story_na3)
        self.assertIn('model="qwen2.5:7b"', story_na4)
        self.assertIn('model="phi3:mini"', story_na6)

        for alias in ("deepseek-coder-local", "mistral-local", "qwen-local", "phi3-local"):
            self.assertNotIn(alias, story_dna)
            self.assertNotIn(alias, story_na1)
            self.assertNotIn(alias, story_na2)
            self.assertNotIn(alias, story_na3)
            self.assertNotIn(alias, story_na4)
            self.assertNotIn(alias, story_na6)

    def test_researcher_uses_canonical_local_model_names(self) -> None:
        researcher_dna = (ROOT / "agents" / "researcher" / "dna.yaml").read_text(encoding="utf-8")
        researcher_na1 = (ROOT / "agents" / "researcher" / "neuro" / "na1_cpf.py").read_text(encoding="utf-8")
        researcher_na2 = (ROOT / "agents" / "researcher" / "neuro" / "na2_tecnico.py").read_text(encoding="utf-8")
        researcher_na3 = (ROOT / "agents" / "researcher" / "neuro" / "na3_intuitivo.py").read_text(encoding="utf-8")
        researcher_na4 = (ROOT / "agents" / "researcher" / "neuro" / "na4_emocional.py").read_text(encoding="utf-8")
        researcher_na6 = (ROOT / "agents" / "researcher" / "neuro" / "na6_executor.py").read_text(encoding="utf-8")

        self.assertIn("cpf_modelo_inicial: mistral:7b", researcher_dna)
        self.assertIn("na2: deepseek-coder:6.7b", researcher_dna)
        self.assertIn("na3: mistral:7b", researcher_dna)
        self.assertIn("na4: qwen2.5:7b", researcher_dna)
        self.assertIn("na6: phi3:mini", researcher_dna)

        self.assertIn('model=dna.get("cpf_modelo_inicial", "mistral:7b")', researcher_na1)
        self.assertIn('model="deepseek-coder:6.7b"', researcher_na2)
        self.assertIn('model="mistral:7b"', researcher_na3)
        self.assertIn('model="qwen2.5:7b"', researcher_na4)
        self.assertIn('model="phi3:mini"', researcher_na6)

        for alias in ("deepseek-coder-local", "mistral-local", "qwen-local", "phi3-local"):
            self.assertNotIn(alias, researcher_dna)
            self.assertNotIn(alias, researcher_na1)
            self.assertNotIn(alias, researcher_na2)
            self.assertNotIn(alias, researcher_na3)
            self.assertNotIn(alias, researcher_na4)
            self.assertNotIn(alias, researcher_na6)

    def test_story_and_researcher_api_keep_logging_guard_pattern(self) -> None:
        story_api = (ROOT / "agents" / "story" / "api.py").read_text(encoding="utf-8")
        researcher_api = (ROOT / "agents" / "researcher" / "api.py").read_text(encoding="utf-8")

        for source in (story_api, researcher_api):
            self.assertIn("if not logging.getLogger().handlers:", source)
            self.assertIn("logger.propagate = False", source)
            self.assertIn('class MissaoRequest(BaseModel):', source)
            self.assertIn('def texto_missao(self) -> str:', source)
            self.assertNotIn('LOG_TEMPLATE_PATH = Path(__file__).parent / "log_template.yaml"', source)
            self.assertNotIn('log_template_runtime', source)
            self.assertNotIn('def _default_log_template() -> dict[str, Any]:', source)

    def test_story_and_researcher_cpf_use_openai_compatible_v1_base(self) -> None:
        story_cpf = (ROOT / "agents" / "story" / "cpf.py").read_text(encoding="utf-8")
        researcher_cpf = (ROOT / "agents" / "researcher" / "cpf.py").read_text(encoding="utf-8")

        self.assertIn('base_url = f"{ollama_host}/v1"', story_cpf)
        self.assertIn('base_url = litellm_url if litellm_url.endswith("/v1") else f"{litellm_url}/v1"', story_cpf)
        self.assertIn('base_url = f"{ollama_host}/v1"', researcher_cpf)
        self.assertIn('base_url = litellm_url if litellm_url.endswith("/v1") else f"{litellm_url}/v1"', researcher_cpf)
        self.assertIn('WorldBridge("researcher")', researcher_cpf)


if __name__ == "__main__":
    unittest.main()
