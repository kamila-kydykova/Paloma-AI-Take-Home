# AI-Powered Marketing Content Pipeline (NovaMind)

This project generates persona-based marketing content from a topic, syncs audience data to HubSpot, runs newsletter campaign actions, and produces a performance summary with optional OpenAI analysis.

## Architecture Overview

### High-Level Flow

```mermaid
flowchart TD
    A[CLI Input: topic and flags] --> B[Load settings from env/.env]
    B --> C[Generate content with AIClient]
    C --> D[Write content artifact JSON]
    D --> E[Load contacts and upsert in HubSpot]
    E --> F[Build/send persona campaigns]
    F --> G[Simulate performance metrics]
    G --> H[Generate AI summary]
    H --> I[Write latest_report.json]
```

### Component Responsibilities

- `src/main.py`: Entry point, arg parsing, client wiring, execution output.
- `src/pipeline.py`: End-to-end orchestration across all stages.
- `src/ai_client.py`: OpenAI chat calls + fallback content/summary behavior.
- `src/crm_client.py`: HubSpot contact/email/note API calls + fallback behavior.
- `src/metrics.py`: Deterministic performance simulation.
- `src/storage.py`: JSON and JSONL persistence.
- `src/config.py`: Environment and `.env` loading.

For the expanded architecture narrative and diagrams, see `ARCHITECTURE.md`.

## Tools, APIs, and Models Used

### Languages and Runtime

- Python 3.13+ (tested locally with Python 3.13)

### External APIs

- OpenAI Chat Completions API
- HubSpot CRM and Marketing APIs

### Model

- Default OpenAI model: `gpt-4o-mini`
- Configurable through `OPENAI_MODEL`

### Local Libraries

- Standard library (`urllib`, `json`, `dataclasses`, `hashlib`, `ssl`, etc.)
- Optional: `python-dotenv` 

## Assumptions and Simulations

- Contacts are loaded from local mock data (`data/mock_contacts.json`).
- Campaign performance values are simulated deterministically for repeatable runs.
- If OpenAI key is missing or API call fails, the pipeline falls back to mock content/summary behavior.
- If HubSpot marketing email endpoints are unavailable due to scopes or plan limits, campaign steps fall back safely instead of crashing.
- `--live-crm` enables live CRM mode, but effective behavior still depends on valid credentials and API access.

## Evidence and Screenshots


### HubSpot Screenshots

- HubSpot contacts upsert result screenshot:
  - `![HubSpot Contacts](hubspot-contacts.png)`
- HubSpot campaign/note activity screenshot:
  - `![HubSpot Campaign Log](hubspot-campaign-log.png)`

### OpenAI Screenshots

- OpenAI usage or request evidence screenshot:
  - `![OpenAI Usage](openai-usage.png)`

## Instructions to Run Locally

### 1. Clone and enter project

```bash
cd /path/to/crm
```

### 2. (Optional) Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
```

Set at minimum:

- `OPENAI_API_KEY` (optional but recommended for real AI generation)
- `HUBSPOT_ACCESS_TOKEN` (required for live HubSpot mode)
- `DEFAULT_DRY_RUN=true` (safe default)

### 5. Run in dry-run mode (safe default)

```bash
python3 src/main.py --topic "Agency content automation strategies"
```

### 6. Run in live CRM mode

```bash
python3 src/main.py --topic "Agency content automation strategies" --live-crm
```

### 7. Check outputs

- `content/*.json` for generated content artifact
- `data/campaign_log.jsonl` for campaign logs
- `data/performance_history.jsonl` for metric history
- `reports/latest_report.json` for final consolidated report

## Troubleshooting

### SSL certificate verification errors on macOS

If your Python installation has certificate trust issues, the project includes SSL context fallback logic in both API clients. If your machine still fails, run the Python installer certificate script or use a Python build with working certs.

### `.env` not loading

The project now explicitly reads root `.env` in `src/config.py` and falls back even if `python-dotenv` is not installed.

## Current Status

- End-to-end pipeline runs successfully.
- Live CRM mode supports graceful fallback for restricted HubSpot endpoints.
- Latest report is generated at `reports/latest_report.json`.
