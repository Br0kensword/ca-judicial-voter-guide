import os
import anthropic
from .base import BaseLLMProvider, build_batch_prompt

DEFAULT_MODEL = "claude-haiku-4-5-20251001"

# Single analysis schema — reused inside the array
ANALYSIS_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {
            "type": "string",
            "description": "2-3 sentence neutral career summary of the candidate.",
        },
        "experience_type": {
            "type": "string",
            "enum": [
                "prosecutor",
                "public_defender",
                "civil_rights",
                "corporate",
                "administrative",
                "mixed",
            ],
            "description": "Primary category of legal experience.",
        },
        "judicial_philosophy": {
            "type": "object",
            "properties": {
                "progressive": {
                    "type": "string",
                    "description": "Progressive indicators from endorsements or background.",
                },
                "conservative": {
                    "type": "string",
                    "description": "Conservative indicators from endorsements or background.",
                },
                "neutral": {
                    "type": "string",
                    "description": "Neutral or nonpartisan indicators.",
                },
            },
            "required": ["progressive", "conservative", "neutral"],
        },
        "endorsements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "affiliation": {"type": "string"},
                },
                "required": ["name", "affiliation"],
            },
            "description": "List of notable endorsements.",
        },
        "confidence": {
            "type": "string",
            "enum": ["high", "medium", "low"],
            "description": "Confidence level based on source availability and content quality.",
        },
        "sources_used": {
            "type": "array",
            "items": {"type": "string"},
            "description": "URLs successfully retrieved and used in analysis.",
        },
        "caveats": {
            "type": "string",
            "description": "Any important caveats about data quality or limitations.",
        },
    },
    "required": [
        "summary",
        "experience_type",
        "judicial_philosophy",
        "endorsements",
        "confidence",
        "sources_used",
        "caveats",
    ],
}

ANALYSIS_TOOL = {
    "name": "output_analyses",
    "description": "Output structured analyses for all judicial candidates.",
    "input_schema": {
        "type": "object",
        "properties": {
            "analyses": {
                "type": "array",
                "description": "One analysis per candidate, in the same order as presented.",
                "items": ANALYSIS_ITEM_SCHEMA,
            }
        },
        "required": ["analyses"],
    },
}


class AnthropicProvider(BaseLLMProvider):
    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL)

    def analyze_candidates(self, candidates_data: list[dict]) -> list[dict]:
        system_prompt, user_prompt = build_batch_prompt(candidates_data)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            tools=[ANALYSIS_TOOL],
            tool_choice={"type": "tool", "name": "output_analyses"},
            messages=[{"role": "user", "content": user_prompt}],
        )

        for block in response.content:
            if block.type == "tool_use" and block.name == "output_analyses":
                analyses = block.input["analyses"]
                if len(analyses) != len(candidates_data):
                    raise RuntimeError(
                        f"Expected {len(candidates_data)} analyses, got {len(analyses)}"
                    )
                return [
                    self._apply_confidence_ceiling(analysis, cd["fetch_meta"])
                    for analysis, cd in zip(analyses, candidates_data)
                ]

        raise RuntimeError("No tool_use block found in Anthropic response")
