# CA Judicial Voter Guide

A two-part project: a Python data pipeline that scrapes judicial candidate info and generates structured JSON via AI analysis, and a pure static HTML/CSS/JS site that reads that JSON.

## Structure

```
ca-judicial-voter-guide/
├── pipeline/        # data pipeline (Python, Dockerized)
└── site/            # static site (HTML/CSS/JS, no build step)
```

## Viewing the Site

Browsers block local `fetch()` calls, so you need a simple HTTP server rather than opening the file directly:

```bash
cd site
python3 -m http.server 8080
```

Then open `http://localhost:8080` in your browser. The sample data (`site/data/candidates.json`) is pre-populated so the site works immediately without running the pipeline.

## Running the Pipeline

The pipeline scrapes candidate websites and calls an LLM to generate structured analysis, then writes `site/data/candidates.json`.

### Prerequisites

- Docker + Docker Compose (recommended), **or** Python 3.12+ with pip
- An API key for your chosen LLM provider (not needed for `--dry-run` or Ollama)

### Option A: Docker (recommended)

```bash
cd pipeline

# Anthropic Claude (default) — export your key first, then specify the provider
export ANTHROPIC_API_KEY=sk-ant-...
docker compose run pipeline --provider anthropic

# OpenAI
export OPENAI_API_KEY=sk-...
docker compose run pipeline --provider openai

# Ollama (local, no API key needed — start Ollama first)
docker compose run pipeline --provider ollama

# Dry run — no API key needed, writes placeholder data
docker compose run pipeline --dry-run
```

> **Tip:** Add your `export ANTHROPIC_API_KEY=...` line to `~/.bashrc` so you don't need to set it each session.

### Option B: Local Python

```bash
cd pipeline
pip install -r requirements.txt

# Anthropic (default)
export ANTHROPIC_API_KEY=sk-...
python pipeline.py

# OpenAI
export OPENAI_API_KEY=sk-...
python pipeline.py --provider openai

# Ollama
python pipeline.py --provider ollama

# Dry run
python pipeline.py --dry-run
```

### Provider Options

| Provider | Flag | Required env var |
|---|---|---|
| Anthropic Claude (default) | `--provider anthropic` | `ANTHROPIC_API_KEY` |
| OpenAI | `--provider openai` | `OPENAI_API_KEY` |
| Ollama (local) | `--provider ollama` | none |

### Output

The pipeline writes `site/data/candidates.json`. Open `site/index.html` to see the results.
