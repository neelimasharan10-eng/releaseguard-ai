# ReleaseGuard AI

Modular FastAPI service for **AI-powered QA release readiness**. Evaluates release specifications (YAML) against checks and produces readiness signals—without external issue-tracker connectivity in this version.

## Architecture

Clean architecture layers:

- **domain** – entities and port interfaces
- **application** – use cases and DTOs
- **infrastructure** – config, logging, YAML loading, settings
- **api** – FastAPI routers, dependencies, exception handlers

## Quick start

```bash
cd releaseguard-ai
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn releaseguard.main:app --reload --app-dir src
```

Open `http://127.0.0.1:8000/docs` for the OpenAPI UI.

## Release specifications

Place YAML files under `specs/examples/` or pass paths via the API. See [specs/examples/minimal-release.yaml](specs/examples/minimal-release.yaml).

## Configuration

Environment variables (see `.env.example`):

| Variable | Description |
|----------|-------------|
| `RELEASEGUARD_ENV` | `development` \| `staging` \| `production` |
| `RELEASEGUARD_LOG_LEVEL` | Logging level |
| `RELEASEGUARD_SECRET_KEY` | Signing/encryption secret (required in production) |
| `RELEASEGUARD_SPECS_DIR` | Default directory for release spec files |

## Streamlit dashboard

Interactive, **read-only** QA release assessment UI (Jira fix version + optional project key).

```bash
pip install -e ".[dashboard,dev]"
streamlit run src/releaseguard/dashboard/app.py
# or
releaseguard-dashboard
```

When `RELEASEGUARD_JIRA_BASE_URL`, `RELEASEGUARD_JIRA_EMAIL`, and `RELEASEGUARD_JIRA_API_TOKEN` are set, the dashboard runs JQL such as `fixVersion = "{version}" AND project = PROJ`. Otherwise a **demo mode** banner is shown and sample issues are used.

Exports use **openpyxl** (Excel) and **reportlab** (PDF); both are included in the `[dashboard]` optional extra.

## Tests

```bash
pytest
```

## License

Proprietary – internal use.