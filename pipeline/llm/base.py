from abc import ABC, abstractmethod

# Shared output schema (used by all providers for prompt/validation)
OUTPUT_SCHEMA = {
    "summary": "2-3 sentence neutral career summary",
    "experience_type": ["prosecutor", "public_defender", "civil_rights", "corporate", "administrative", "mixed"],
    "judicial_philosophy": {"progressive": "...", "conservative": "...", "neutral": "..."},
    "endorsements": [{"name": "...", "affiliation": "..."}],
    "confidence": ["high", "medium", "low"],
    "sources_used": ["url"],
    "caveats": "string",
}

SYSTEM_PROMPT = (
    "You are a neutral civic information assistant helping voters understand judicial "
    "candidates. Be scrupulously fair and nonpartisan. Do not express opinions or recommendations."
)


def build_batch_prompt(candidates_data: list[dict]) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt) for all candidates in a single call."""
    sections = []
    for i, cd in enumerate(candidates_data, 1):
        facts = cd["facts"]
        aggregate_text = cd["aggregate_text"]
        fetch_meta = cd["fetch_meta"]

        name = facts.get("name", f"Candidate {i}")
        office = facts.get("office", "Unknown")
        current_role = facts.get("current_role", "Unknown")

        failed_note = ""
        if fetch_meta["failed_urls"]:
            failed_note = f"\nNote: Could not retrieve: {', '.join(fetch_meta['failed_urls'])}"

        source_section = (
            f"\nAvailable source content:\n{aggregate_text}"
            if aggregate_text
            else "\nNo source content available."
        )

        sections.append(
            f"--- CANDIDATE {i}: {name} ---\n"
            f"Office: {office}\n"
            f"Current Role: {current_role}"
            f"{failed_note}"
            f"{source_section}"
        )

    user_prompt = (
        f"Analyze the following {len(candidates_data)} judicial candidates. "
        f"Return one analysis per candidate in the 'analyses' array, "
        f"in the same order as presented.\n\n"
        + "\n\n".join(sections)
    )

    return SYSTEM_PROMPT, user_prompt


class BaseLLMProvider(ABC):
    @abstractmethod
    def analyze_candidates(self, candidates_data: list[dict]) -> list[dict]:
        """Analyze all candidates in a single call.

        Each item in candidates_data is a dict with keys:
          - facts: the raw candidate dict from candidates.json
          - aggregate_text: concatenated scraped text
          - fetch_meta: {successful_urls, failed_urls, results}

        Returns a list of result dicts in the same order, each matching OUTPUT_SCHEMA.
        """
        ...

    def _apply_confidence_ceiling(self, result: dict, fetch_meta: dict) -> dict:
        """Shared post-processing: enforce confidence ceiling, fix sources_used."""
        n = len(fetch_meta["successful_urls"])
        if n == 0:
            result["confidence"] = "low"
            if "no live sources" not in result.get("caveats", ""):
                result["caveats"] = (
                    "Analysis based solely on manually entered data — "
                    "no live sources were successfully retrieved. " + result.get("caveats", "")
                ).strip()
        elif n == 1 and result.get("confidence") == "high":
            result["confidence"] = "medium"
        result["sources_used"] = fetch_meta["successful_urls"]
        return result
