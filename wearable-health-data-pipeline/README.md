# Wearable Health Data Pipeline

A portfolio backend for **simulated** wearable sensor readings. Built using Python, FastAPI, SQLAlchemy, PostgreSQL, Redis, Docker Compose and Pytest.

> **Educational prototype only.** No actual wearable is connected. Alert thresholds are illustrative and are not clinical advice or validated medical monitoring.

## Architecture

```text
Simulated sensor -> FastAPI/Pydantic -> PostgreSQL -> historical queries
                          |-> in-process background task -> alerts
                          |-> time-window averages -> optional Redis cache
```

## Quick start (Docker Desktop)

```bash
docker compose up --build -d
python simulate.py
```

Visit http://localhost:8000/docs for interactive API docs.

- http://localhost:8000/api/v1/devices/demo_watch_01/readings
- http://localhost:8000/api/v1/devices/demo_watch_01/summary?minutes=60
- http://localhost:8000/api/v1/devices/demo_watch_01/alerts

Stop: `docker compose down`. To erase saved demo data: `docker compose down -v`.

## Local development (without Docker)

Uses SQLite for convenience and continues to function if Redis is unavailable. Python 3.11+.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal run `python simulate.py`.

## Tests

```bash
python -m pytest -q
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/readings` | Ingest validated sensor reading |
| GET | `/api/v1/devices/{device_id}/readings` | Recent readings |
| GET | `/api/v1/devices/{device_id}/summary?minutes=60` | Window averages |
| GET | `/api/v1/devices/{device_id}/alerts` | Demo threshold alerts |

Example JSON body for POST `/api/v1/readings`:

```json
{"device_id":"demo_watch_01","heart_rate":78,"spo2":98,"accel_x":0.2,"accel_y":-0.1,"accel_z":9.7}
```

`recorded_at` is optional (defaults to current UTC time); when provided, it must include timezone information. Demo alerts trigger when heart rate is >120 or <50, or SpO2 is <92. These thresholds are not medical guidance.

## Technical notes and limitations

- Data is simulated; no real device integration.
- PostgreSQL is used in Docker; local standalone mode defaults to SQLite.
- Redis is a best-effort 30-second cache for common windows; cache misses query SQL directly.
- BackgroundTasks run **in-process**, not as a reliable distributed queue.
- No authentication, production-grade device identity, migrations, monitoring or idempotency yet.
- Do not expose this demo to the public internet as a medical service.

## Resume bullets (after running and understanding the project)

- Built a FastAPI REST backend for simulated wearable sensor ingestion with Pydantic validation and PostgreSQL persistence.
- Implemented time-window summaries, optional Redis caching, and background threshold-based alerts.
- Containerized services using Docker Compose and developed automated API tests with Pytest.
