"""
NeuroGenerator — Arquiteto's core: generates 8 NeuroAgent files from dna.yaml.
Called by POST /criar-agente. Creates the full agent codebase.
"""
import logging
from pathlib import Path
from typing import Optional

import jinja2  # type: ignore[import-not-found]
import yaml

logger = logging.getLogger(__name__)

# Template directory (relative to this file)
TEMPLATES_DIR = Path(__file__).parent / "templates"

# CPF model map based on qi_nivel
CPF_MODEL_MAP = {
    "baixo":   "phi3:mini",
    "medio":   "mistral:7b",
    "alto":    "qwen2.5:7b",
    "genius":  "qwen2.5:7b",
}

# NA template → output filename mapping
NA_TEMPLATES = {
    "na1_cpf":        "na1_cpf.py.jinja2",
    "na2_tecnico":    "na2_tecnico.py.jinja2",
    "na3_intuitivo":  "na3_intuitivo.py.jinja2",
    "na4_emocional":  "na4_emocional.py.jinja2",
    "na5_memoria":    "na5_memoria.py.jinja2",
    "na6_executor":   "na6_executor.py.jinja2",
    "na7_primitivo":  "na7_primitivo.py.jinja2",
    "na9_proposito":  "na9_proposito.py.jinja2",
}


class NeuroGenerator:
    """
    Generates the 8 NeuroAgent files for a new agent from its dna.yaml.
    Called by the Arquiteto's POST /criar-agente endpoint.
    """

    def __init__(self):
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def _agent_dir(self, agent_name: str, dna: dict) -> Path:
        """Resolve the output directory for a generated agent."""

        tipo = str(dna.get("tipo", "pessoa")).strip().lower()
        if tipo == "cosmologia":
            return Path("agents/cosmology") / agent_name
        if tipo == "programa":
            return Path("agents/programas") / agent_name
        return Path("agents") / agent_name

    @staticmethod
    def _canonical_model_name(model_name: Optional[str]) -> Optional[str]:
        if model_name is None:
            return None
        alias_map = {
            "mistral-local": "mistral:7b",
            "deepseek-coder-local": "deepseek-coder:6.7b",
            "qwen-local": "qwen2.5:7b",
            "phi3-local": "phi3:mini",
        }
        return alias_map.get(model_name, model_name)

    def _ensure_canonical_model_matrix(self, dna: dict) -> dict:
        model_matrix = {
            "na2": "deepseek-coder:6.7b",
            "na3": "mistral:7b",
            "na4": "qwen2.5:7b",
            "na6": "phi3:mini",
        }
        existing = dna.get("modelos_neuro")
        if isinstance(existing, dict):
            for key, value in list(existing.items()):
                existing[key] = self._canonical_model_name(str(value))
            for key, value in model_matrix.items():
                existing.setdefault(key, value)
            dna["modelos_neuro"] = existing
        else:
            dna["modelos_neuro"] = model_matrix

        cpf_model = dna.get("cpf_modelo_inicial")
        if isinstance(cpf_model, str) and cpf_model.strip():
            dna["cpf_modelo_inicial"] = self._canonical_model_name(cpf_model.strip())
        else:
            qi_nivel = str(dna.get("qi_nivel", "medio")).strip().lower()
            dna["cpf_modelo_inicial"] = CPF_MODEL_MAP.get(qi_nivel, "mistral:7b")

        return dna

    def _disc_classification(self, dna: dict) -> tuple[str, str, str]:
        """Return the canonical class, domain and governor for the purpose disc."""

        tipo = str(dna.get("tipo", "pessoa")).strip().lower()
        class_map = {
            "pessoa": "person",
            "programa": "program",
            "cosmologia": "founder",
        }
        domain_map = {
            "pessoa": "world",
            "programa": "system",
            "cosmologia": "cosmology",
        }
        governor_map = {
            "pessoa": "arquiteto",
            "programa": "deus_ex_machina",
            "cosmologia": "delphus",
        }
        return (
            class_map.get(tipo, "person"),
            domain_map.get(tipo, "world"),
            governor_map.get(tipo, "arquiteto"),
        )

    def _build_disc(self, agent_name: str, dna: dict) -> dict:
        """Build the purpose disc for a generated agent."""

        agent_class, domain, governed_by = self._disc_classification(dna)
        porta = int(dna.get("porta", 8200))
        proposito = str(dna.get("proposito", "Agente da civilização Nexus Construct")).strip()
        personalidade = dna.get("personalidade", {}) if isinstance(dna.get("personalidade", {}), dict) else {}
        iniciativa = str(
            dna.get(
                "iniciativa",
                f"Tomar iniciativa para cumprir o propósito: {proposito}" if proposito else "Tomar iniciativa guiada pelo propósito",
            )
        ).strip()
        base_actions = {
            "person": ["health", "missao", "sinapse", "observacao"],
            "program": ["health", "metricas", "avaliar", "registrar"],
            "founder": ["health", "missao", "delegar", "criar-agente", "validar-proposito"],
        }
        base_goals = {
            "person": ["respond to mission", "grow within role", "protect purpose"],
            "program": ["measure outcome", "support system", "report state"],
            "founder": ["materialize agents", "preserve alignment", "guide civilization"],
        }

        return {
            "schema_version": "1.0",
            "agent": {
                "name": agent_name,
                "class": agent_class,
                "domain": domain,
            },
            "identity": {
                "archetype": personalidade.get("archetype", proposito),
                "role": personalidade.get("role", proposito),
                "operational_signature": f"{agent_class}-{agent_name}:{porta}",
            },
            "purpose": {
                "base": proposito,
                "current_focus": proposito,
                "initiative": iniciativa,
                "limits": [
                    "no hidden side effects",
                    "respect explicit API contract",
                    "preserve agent class and domain",
                ],
                "initiative_triggers": base_goals.get(agent_class, ["preserve purpose", "respond to mission"]),
            },
            "governance": {
                "official_operator": "delphus",
                "governed_by": governed_by,
                "active_policies": [
                    "purpose-first",
                    "initiative-within-limits",
                    "vault-first",
                ],
            },
            "capabilities": {
                "accepted_inputs": ["http-json"],
                "expected_outputs": ["json"],
                "allowed_actions": base_actions.get(agent_class, ["health", "missao"]),
                "forbidden_actions": [
                    "banking",
                    "financial transactions",
                    "filesystem outside vault",
                ],
            },
            "continuity": {
                "state": "active",
                "recurrences": 0,
                "next_review": "startup",
            },
            "observability": {
                "last_cycle": None,
                "health": "unknown",
                "alerts": [],
            },
            "runtime": {
                "name": agent_name,
                "type": f"agent_{agent_class}",
                "port": porta,
                "model": str(dna.get("cpf_modelo_inicial", "mistral:7b")),
                "restart": "always",
            },
        }

    async def generate_disc(self, agent_name: str, dna: dict) -> str:
        """Generate the purpose disc for a new agent."""

        agent_dir = self._agent_dir(agent_name, dna)
        agent_dir.mkdir(parents=True, exist_ok=True)

        disc_file = agent_dir / "disc.yaml"
        disc = self._build_disc(agent_name, dna)
        disc_file.write_text(yaml.safe_dump(disc, allow_unicode=True, sort_keys=False), encoding="utf-8")
        logger.info(f"[NeuroGen] disc.yaml criado: {disc_file}")
        return str(disc_file)

    def modelo_para_na(self, na_id: str, dna: dict) -> Optional[str]:
        """Returns the LLM model for a given NA based on DNA config."""
        mapa = {
            "na1": CPF_MODEL_MAP.get(str(dna.get("qi_nivel", "medio")).strip().lower(), "mistral:7b"),
            "na2": "deepseek-coder:6.7b",
            "na3": "mistral:7b",
            "na4": "qwen2.5:7b",
            "na5": None,   # embedding, not generation
            "na6": "phi3:mini",
            "na7": None,   # rules-only, no LLM
            "na9": None,   # continuity-only, no LLM
        }
        return mapa.get(na_id)

    def peso_para_na(self, na_id: str, dna: dict) -> float:
        """Returns the weight for a given NA from dna.yaml neuro_weights."""
        weights = dna.get("neuro_weights", {})
        key_map = {
            "na1": "na1_cpf",
            "na2": "na2_technical",
            "na3": "na3_intuitive",
            "na4": "na4_emotional",
            "na5": "na5_memory",
            "na6": "na6_executor",
            "na7": "na7_primitive",
            "na9": "na9_purpose",
        }
        return weights.get(key_map.get(na_id, na_id), 0.5)

    async def generate(self, agent_name: str, dna: dict) -> list[str]:
        """
        Generates all 8 NA files for a new agent.
        Returns list of created file paths.
        """
        # Determine base path: agents/ or agents/cosmology/ based on tipo
        agent_dir = self._agent_dir(agent_name, dna)

        neuro_dir = agent_dir / "neuro"
        neuro_dir.mkdir(parents=True, exist_ok=True)

        # Create __init__.py
        init_file = neuro_dir / "__init__.py"
        init_file.write_text("")
        arquivos = [str(init_file)]

        for na_id, template_name in NA_TEMPLATES.items():
            template_path = TEMPLATES_DIR / template_name
            if not template_path.exists():
                logger.warning(f"[NeuroGen] Template não encontrado: {template_name}")
                continue

            try:
                template = self.jinja_env.get_template(template_name)
                codigo = template.render(
                    agent_name=agent_name,
                    dna=dna,
                    peso=self.peso_para_na(na_id.replace("_cpf", "").replace("_tecnico", "na2").split("_")[0], dna),
                    modelo=self.modelo_para_na(na_id.split("_")[0], dna),
                    collection_name=dna.get("akashico_collection", f"akashico_{agent_name}"),
                    proposito=dna.get("proposito", "Agente da civilização Nexus Construct"),
                    personalidade=dna.get("personalidade", {}),
                )

                output_file = neuro_dir / f"{na_id}.py"
                output_file.write_text(codigo, encoding="utf-8")
                arquivos.append(str(output_file))
                logger.info(f"[NeuroGen] Criado: {output_file}")

            except Exception as e:
                logger.error(f"[NeuroGen] Erro ao gerar {na_id} para {agent_name}: {e}")

        return arquivos

    async def generate_api(self, agent_name: str, dna: dict) -> str:
        """Generates the api.py for a new agent."""
        agent_dir = self._agent_dir(agent_name, dna)

        agent_dir.mkdir(parents=True, exist_ok=True)

        template = self.jinja_env.get_template("api.py.jinja2")
        codigo = template.render(
            agent_name=agent_name,
            dna=dna,
            port=dna.get("porta", 8200),
            proposito=dna.get("proposito", ""),
        )

        api_file = agent_dir / "api.py"
        api_file.write_text(codigo, encoding="utf-8")
        logger.info(f"[NeuroGen] api.py criado: {api_file}")
        return str(api_file)

    async def generate_dna(self, agent_name: str, dna: dict) -> str:
        """Saves the dna.yaml for a new agent."""
        agent_dir = self._agent_dir(agent_name, dna)

        agent_dir.mkdir(parents=True, exist_ok=True)

        dna_file = agent_dir / "dna.yaml"
        with open(dna_file, "w", encoding="utf-8") as f:
            yaml.dump(dna, f, allow_unicode=True, default_flow_style=False)

        logger.info(f"[NeuroGen] dna.yaml criado: {dna_file}")
        return str(dna_file)

    async def generate_requirements(self, agent_name: str, dna: dict) -> str:
        """Generates requirements.txt for a new agent."""
        agent_dir = self._agent_dir(agent_name, dna)

        reqs = (
            "fastapi==0.115.0\n"
            "uvicorn[standard]==0.30.6\n"
            "pydantic==2.9.2\n"
            "langgraph==0.2.50\n"
            "langchain-core==0.3.20\n"
            "openai==1.54.3\n"
            "qdrant-client==1.12.0\n"
            "langfuse==2.53.3\n"
            "redis==5.2.0\n"
            "pyyaml==6.0.2\n"
            "httpx==0.27.2\n"
            "python-dotenv==1.0.1\n"
        )

        req_file = agent_dir / "requirements.txt"
        req_file.write_text(reqs, encoding="utf-8")
        return str(req_file)

    async def generate_dockerfile(self, agent_name: str, dna: dict) -> str:
        """Generates a self-contained Dockerfile for the new agent.

        The image is built with a tar context (agent files + shared/) so no
        host path resolution is required by the Zelador at build time.
        """
        agent_dir = self._agent_dir(agent_name, dna)

        porta = dna.get("porta", 8200)
        dockerfile_content = (
            "FROM python:3.11-slim\n"
            "WORKDIR /app\n"
            "COPY requirements.txt .\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n"
            "COPY . .\n"
            "ENV PYTHONPATH=/app\n"
            "ENV PYTHONUNBUFFERED=1\n"
            f"EXPOSE {porta}\n"
            'CMD ["python", "api.py"]\n'
        )

        dockerfile = agent_dir / "Dockerfile"
        dockerfile.write_text(dockerfile_content, encoding="utf-8")
        logger.info(f"[NeuroGen] Dockerfile criado: {dockerfile}")
        return str(dockerfile)

    async def generate_all(self, agent_name: str, dna: dict) -> dict:
        """
        Full agent generation: DNA + 8 NAs + api.py + requirements.txt + Dockerfile.
        Returns dict with all created file paths.
        """
        logger.info(f"[NeuroGen] Iniciando geração completa do agente: {agent_name}")

        dna = self._ensure_canonical_model_matrix(dna)

        dna_file = await self.generate_dna(agent_name, dna)
        disc_file = await self.generate_disc(agent_name, dna)
        neuro_files = await self.generate(agent_name, dna)
        api_file = await self.generate_api(agent_name, dna)
        req_file = await self.generate_requirements(agent_name, dna)
        dockerfile = await self.generate_dockerfile(agent_name, dna)

        result = {
            "agent_name": agent_name,
            "dna_file": dna_file,
            "disc_file": disc_file,
            "neuro_files": neuro_files,
            "api_file": api_file,
            "requirements_file": req_file,
            "dockerfile": dockerfile,
            "total_files": 1 + 1 + 1 + len(neuro_files) + 1 + 1 + 1,
        }

        logger.info(
            f"[NeuroGen] Agente '{agent_name}' gerado: {result['total_files']} arquivos criados."
        )
        return result
