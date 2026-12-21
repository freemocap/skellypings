# Skellypings

Lightweight anonymous telemetry for FreeMoCap desktop apps: a minimal Python client (`skellypings/`) and a FastAPI ingestion server (`server/`) backed by Firestore with daily JSONL backups to Cloud Storage.

## Layout

- `skellypings/` — Client package (root `pyproject.toml`; runtime deps: `requests`, `python-dotenv`).
- `server/` — Cloud Run FastAPI service (its own `pyproject.toml`, `uv.lock`, `Dockerfile`).
- `dashboard.py` / `dashboard_data.py` / `dashboard_html.py` — Interactive HTML + JSON dashboard generator.
- `stats.py` — Quick CLI summary of Firestore pings.
- `test_ping.py` — End-to-end smoke test (sends a signed ping and verifies it in Firestore).
- `tests/` — Unit tests for dashboard aggregation/HTML and server GeoIP resolution.
- `cloudbuild.yaml` / `infra/` — Cloud Build deployment and optional Terraform config.

## Running the Dashboard & Maintainer Tools

All scripts run from the repo root using the default `admin` dependency group (`google-cloud-firestore`):

```bash
uv sync
```

### Interactive dashboard

```bash
uv run dashboard.py --open
```

Pulls live from Firestore, auto-loads legacy V1 data from `data/v1_freemocap_dashboard_data.json` (and local geo backfill from `data/recovered_user_geo.json` if present), writes `dist/skellypings_dashboard.html` and `dist/skellypings_dashboard_data.json`, and opens the dashboard in your browser.

Common flags: `--source jsonl --input ./local-backups`, `--output-dir <dir>`, `--no-v1`, `--v1-v2-overlap 0.0079`, `--no-embed` (for web hosting). Uses Application Default Credentials (`gcloud auth application-default login`) or your active `gcloud auth login` against `freemocap-user-pings`.

### Quick CLI stats

```bash
uv run stats.py
```

Streams `telemetry_events` (verified) and `telemetry_events_unverified` from Firestore and prints totals, breakdowns by app / event type / version / OS, unique users, and the 20 most recent pings.

### Run unit tests

```bash
uv run python -W error -m unittest discover -s tests -v
```

### Round-trip smoke test

Copy `.env.example` to `.env`, set `SKELLYPINGS_SECRET` and `SKELLYPINGS_URL`, authenticate with `gcloud auth application-default login`, then run:

```bash
uv run test_ping.py
```

## Client Usage

Add as a dependency:

```toml
# pyproject.toml
dependencies = ["skellypings"]

[tool.uv.sources]
skellypings = { git = "https://github.com/freemocap/skellypings" }
```

Use in Python:

```python
from pathlib import Path
from skellypings import TelemetryClient

telemetry = TelemetryClient(
    server_url="https://your-service.run.app",
    secret="your-64-char-hex-secret",
    app_name="freemocap",
    app_version="1.0.0",
    user_id_file=Path.home() / "my_app_data" / "telemetry_uid",
)

telemetry.track("app_opened")
telemetry.track("feature_used", payload={"feature": "export_csv"})
```

Events buffer in memory and flush on a background thread every 60s or 50 events (and on exit via `atexit` / `telemetry.shutdown()`). Failures log warnings and back off without crashing the host app.

## Server

FastAPI app in `server/main.py`:

- `POST /events` — Verifies `X-Telemetry-Signature` (HMAC-SHA256 of raw body). Valid signatures write to `telemetry_events`; missing/invalid signatures write to `telemetry_events_unverified` (for source/dev builds). Enriches events with coarse GeoIP metadata without storing raw IPs, and enforces per-IP rate limits and payload caps.
- `POST /backup` — Exports new events since `_meta/last_backup` from both collections to `gs://$BACKUP_BUCKET/backups/*.jsonl`. Authenticated with HMAC-SHA256 of `b"backup"` using `SKELLYPINGS_SECRET`.
- `GET /health` — Returns `{"status": "ok"}`.

### Server Environment Variables

- `SKELLYPINGS_SECRET` *(required)* — Primary HMAC secret (also used by `/backup`).
- `SKELLYPINGS_SECRET_2` *(optional)* — Secondary HMAC secret for zero-downtime key rotation on `/events`.
- `BACKUP_BUCKET` *(required)* — Cloud Storage bucket for JSONL backups.
- `FIRESTORE_COLLECTION` / `FIRESTORE_COLLECTION_UNVERIFIED` — Collection names (defaults: `telemetry_events`, `telemetry_events_unverified`).
- `GEOIP_ENABLED`, `RATE_LIMIT_MAX_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`, `MAX_EVENTS_PER_REQUEST`, `MAX_BODY_BYTES` — Optional tuning.

## Deployment & Backups

Cloud Build uses `cloudbuild.yaml` to build `server/Dockerfile` and deploy to Cloud Run (`max-instances=1`, `min-instances=0`). For manual deployment:

```bash
cd server
gcloud run deploy skellypings \
  --source . \
  --region northamerica-northeast1 \
  --allow-unauthenticated \
  --max-instances 1 \
  --set-env-vars "SKELLYPINGS_SECRET=$SKELLYPINGS_SECRET,BACKUP_BUCKET=$BACKUP_BUCKET"
```

For full GCP provisioning (Firestore, bucket, Cloud Run, daily backup Cloud Scheduler job), see `infra/main.tf` and `infra/terraform.tfvars.example`.

Download JSONL backups locally:

```bash
gcloud storage cp -r gs://<backup-bucket>/backups/ ./local-backups/
```
