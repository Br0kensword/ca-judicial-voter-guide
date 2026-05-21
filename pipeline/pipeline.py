#!/usr/bin/env python3
"""Pipeline CLI: scrape judicial candidate sources and generate AI analysis."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from scraper import fetch_sources
import llm as llm_module

# Default output directory: ../site/data relative to this file
DEFAULT_OUTPUT_DIR = str(Path(__file__).parent.parent / "site" / "data")

REQUIRED_ENV_VARS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "ollama": None,
}


def make_placeholder(candidate: dict) -> dict:
    """Generate a dry-run placeholder for a candidate."""
    name = candidate.get("name", "Unknown")
    background = candidate.get("background_notes", "No background information provided.")
    return {
        "name": name,
        "office": candidate.get("office", ""),
        "current_role": candidate.get("current_role", ""),
        "summary": f"[DRY RUN] {background}",
        "experience_type": "mixed",
        "judicial_philosophy": {
            "progressive": "[DRY RUN] Not analyzed",
            "conservative": "[DRY RUN] Not analyzed",
            "neutral": "[DRY RUN] Not analyzed",
        },
        "endorsements": [],
        "confidence": "low",
        "sources_used": [],
        "caveats": "[DRY RUN] This is placeholder data generated without calling any LLM API.",
    }


def load_input() -> dict:
    input_path = Path(__file__).parent / "candidates.json"
    with open(input_path) as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="CA Judicial Voter Guide pipeline")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip LLM calls and write placeholder data",
    )
    parser.add_argument(
        "--provider",
        choices=["anthropic", "openai", "ollama"],
        default=None,
        help="LLM provider to use (default: anthropic, or LLM_PROVIDER env var)",
    )
    args = parser.parse_args()

    # Resolve provider: CLI flag > env var > default
    provider_name = args.provider or os.environ.get("LLM_PROVIDER", "anthropic")

    # Resolve output directory
    output_dir = os.environ.get("OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    output_path = Path(output_dir) / "candidates.json"

    # Validate API key unless dry-run or ollama
    if not args.dry_run:
        required_var = REQUIRED_ENV_VARS.get(provider_name)
        if required_var and not os.environ.get(required_var):
            print(
                f"Error: {required_var} environment variable is required for provider '{provider_name}'.",
                file=sys.stderr,
            )
            sys.exit(1)

    # Load input data
    data = load_input()
    candidates_input = data["candidates"]

    print(f"Pipeline starting — provider: {'[dry-run]' if args.dry_run else provider_name}")
    print(f"Output: {output_path}")
    print(f"Candidates: {len(candidates_input)}")

    # Instantiate provider (unless dry-run)
    provider = None
    if not args.dry_run:
        provider = llm_module.get_provider(provider_name)

    results = []

    if args.dry_run:
        for candidate in candidates_input:
            results.append(make_placeholder(candidate))
    else:
        # Phase 1: fetch all sources
        candidates_data = []
        for i, candidate in enumerate(candidates_input, 1):
            name = candidate.get("name", f"Candidate {i}")
            print(f"\n[{i}/{len(candidates_input)}] Fetching sources for: {name}")
            print(f"  URLs: {candidate.get('sources', [])}")
            fetch_meta = fetch_sources(candidate)
            print(
                f"  Sources OK: {len(fetch_meta['successful_urls'])}, "
                f"failed: {len(fetch_meta['failed_urls'])}"
            )
            for url in fetch_meta["failed_urls"]:
                failed_result = next(r for r in fetch_meta["results"] if r["url"] == url)
                print(f"    FAILED {url}: {failed_result['error']}")
            candidates_data.append({
                "facts": candidate,
                "aggregate_text": fetch_meta["aggregate_text"],
                "fetch_meta": fetch_meta,
            })

        # Phase 2: single batched LLM call
        print(f"\nAnalyzing all {len(candidates_data)} candidates in one call ({provider_name})...")
        analyses = provider.analyze_candidates(candidates_data)

        for candidate, analysis in zip(candidates_input, analyses):
            name = candidate.get("name", "Unknown")
            result = {
                "name": name,
                "office": candidate.get("office", ""),
                "current_role": candidate.get("current_role", ""),
                **analysis,
            }
            results.append(result)
            print(f"  {name}: confidence={result.get('confidence', 'unknown')}")

    output = {
        "election": data.get("election", ""),
        "county": data.get("county", ""),
        "year": data.get("year"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "candidates": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nWrote {len(results)} candidates to {output_path}")


if __name__ == "__main__":
    main()
