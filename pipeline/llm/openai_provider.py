import os
import json
from openai import OpenAI
from .base import BaseLLMProvider, build_batch_prompt, SYSTEM_PROMPT

SCHEMA_REMINDER = (
    '\n\nRespond with a JSON object containing an "analyses" array with one entry per candidate '
    "in the same order presented. Each entry must match:\n"
    '{"summary": "string", "experience_type": "prosecutor|public_defender|civil_rights|corporate|administrative|mixed", '
    '"judicial_philosophy": {"progressive": "string", "conservative": "string", "neutral": "string"}, '
    '"endorsements": [{"name": "string", "affiliation": "string"}], '
    '"confidence": "high|medium|low", "sources_used": ["url"], "caveats": "string"}'
)


class OpenAIProvider(BaseLLMProvider):
    def __init__(self):
        api_key = os.environ.get("OPENAI_API_KEY")
        self.client = OpenAI(api_key=api_key)
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4o")

    def analyze_candidates(self, candidates_data: list[dict]) -> list[dict]:
        system_prompt, user_prompt = build_batch_prompt(candidates_data)

        response = self.client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt + SCHEMA_REMINDER},
                {"role": "user", "content": user_prompt},
            ],
        )

        content = response.choices[0].message.content
        data = json.loads(content)
        analyses = data["analyses"]

        if len(analyses) != len(candidates_data):
            raise RuntimeError(
                f"Expected {len(candidates_data)} analyses, got {len(analyses)}"
            )

        return [
            self._apply_confidence_ceiling(analysis, cd["fetch_meta"])
            for analysis, cd in zip(analyses, candidates_data)
        ]
