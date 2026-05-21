import os
import json
import requests
from .base import BaseLLMProvider, build_batch_prompt, SYSTEM_PROMPT

SCHEMA_REMINDER = (
    '\n\nYou MUST respond with valid JSON only, containing an "analyses" array with one entry '
    "per candidate in the same order presented. Each entry:\n"
    '{"summary": "string", "experience_type": "prosecutor|public_defender|civil_rights|corporate|administrative|mixed", '
    '"judicial_philosophy": {"progressive": "string", "conservative": "string", "neutral": "string"}, '
    '"endorsements": [{"name": "string", "affiliation": "string"}], '
    '"confidence": "high|medium|low", "sources_used": ["url"], "caveats": "string"}'
)


class OllamaProvider(BaseLLMProvider):
    def __init__(self):
        self.base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = os.environ.get("OLLAMA_MODEL", "llama3")

    def analyze_candidates(self, candidates_data: list[dict]) -> list[dict]:
        system_prompt, user_prompt = build_batch_prompt(candidates_data)

        payload = {
            "model": self.model,
            "prompt": f"{system_prompt}\n\n{user_prompt}{SCHEMA_REMINDER}",
            "format": "json",
            "stream": False,
        }

        response = requests.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=180,
        )
        response.raise_for_status()

        data = json.loads(response.json()["response"])
        analyses = data["analyses"]

        if len(analyses) != len(candidates_data):
            raise RuntimeError(
                f"Expected {len(candidates_data)} analyses, got {len(analyses)}"
            )

        return [
            self._apply_confidence_ceiling(analysis, cd["fetch_meta"])
            for analysis, cd in zip(analyses, candidates_data)
        ]
