# Microservices Lab Implementation Report

## Overview

This folder contains the executable implementation of the FastAPI, MySQL, and SQLAlchemy 2.0 lab included in `FastAPI_MySQL_SQLAlchemy_Cheatsheet_And_Lab-v2.docx`.

The implementation supports both:

- SQLite for zero-setup local execution and tests.
- Async MySQL through SQLAlchemy and `aiomysql`.

## Files Added

| File | Purpose |
|---|---|
| `fastapi_sqlalchemy_lab.py` | Async FastAPI application, SQLAlchemy 2.0 models, session dependency, lifespan setup, and CRUD endpoints. |
| `test_fastapi_sqlalchemy.py` | Isolated pytest integration tests for device creation, duplicate handling, status updates, missing devices, and eager-loaded alerts. |
| `docker-compose.yml` | MySQL 8.0 container provisioning for `netpulse_db` and `netpulse_user`. |
| `requirements.txt` | FastAPI, SQLAlchemy, async MySQL, SQLite, pytest, and HTTP client dependencies. |
| `.env.example` | Example application and test database URLs. |
| `pytest.ini` | Async pytest configuration. |
| `README.md` | Environment setup, MySQL provisioning, server startup, curl, testing, and troubleshooting instructions. |
| `__init__.py` | Package registration and app export for `uvicorn`. |

## Application Features

### SQLAlchemy Models

- `DeviceNode`: stores device hostname, IP address, status, creation time, and related alerts.
- `AlertEvent`: stores alert severity, message, creation time, and the parent device relationship.
- Explicit SQLAlchemy 2.0 typed `Mapped` annotations.
- `String` columns use explicit MySQL-compatible lengths.
- `expire_on_commit=False` prevents expired ORM state in async sessions.
- `selectinload(DeviceNode.alerts)` prevents lazy-loading and N+1 issues.

### API Endpoints

- `POST /devices`: creates a device and initial `INFO` alert atomically.
- `POST /devices` duplicate hostname: returns `409 Conflict` and rolls back atomically.
- `PATCH /devices/{device_id}/status`: updates status and creates a `WARNING` alert atomically.
- Missing device status update: returns `404 Not Found`.
- `GET /devices`: lists devices with their alerts using eager loading.

### Database Configuration

The application reads `DATABASE_URL`.

Default SQLite URL:

```text
sqlite+aiosqlite:///./netpulse_lab.db
```

Documented MySQL URL:

```text
mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_db?charset=utf8mb4
```

For MySQL URLs, the engine enables:

- Connection pooling.
- Pre-ping validation.
- A 30-minute connection recycle interval.

## Validation Performed

### Static Validation

- `fastapi_sqlalchemy_lab.py` passed Python compilation.
- Both implementation and test files had no VS Code diagnostics.

### Integration Tests

The SQLite integration suite was run with:

```bash
.venv/bin/pytest -q microservices/test_fastapi_sqlalchemy.py
```

Result:

```text
5 passed in 1.20s
```

Covered behaviors:

- Device creation and initial alert.
- Duplicate hostname conflict and atomic rollback.
- Status mutation and warning alert creation.
- Missing-device `404` response.
- Device listing with eager-loaded alerts.

### Live HTTP Smoke Test

The FastAPI server was started on `127.0.0.1:8000` with SQLite.

Observed results:

- Initial `POST /devices`: `201 Created`.
- Duplicate `POST /devices`: `409 Conflict`.
- `PATCH /devices/1/status`: `200 OK`.
- `GET /devices`: `200 OK`.

The status update returned both the original `INFO` alert and a new `WARNING` alert.

## Environment Setup

A virtual environment was created at `.venv` and the lab requirements were installed:

```bash
python3 -m venv .venv
.venv/bin/pip install -r microservices/requirements.txt
```

The lab server is started with:

```bash
DATABASE_URL="sqlite+aiosqlite:///./microservices/netpulse_lab.db" \
.venv/bin/uvicorn microservices.fastapi_sqlalchemy_lab:app --host 127.0.0.1 --port 8000
```

Interactive API documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## MySQL Provisioning Status

A Docker Compose definition was created for MySQL 8.0.

Docker was not installed in the execution environment, so the container and live MySQL test database could not be provisioned during implementation.

The documented provisioning command is:

```bash
cd microservices
docker compose up -d
```

The documented test database URL is:

```text
mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_test_db?charset=utf8mb4
```

## Troubleshooting Covered

- `MissingGreenlet`: avoided with `expire_on_commit=False` and `selectinload`.
- `MySQL server has gone away`: addressed with pool pre-ping and connection recycling.
- `cryptography package is required`: added as a lab dependency for MySQL 8 authentication.
- `VARCHAR requires a length`: all SQLAlchemy `String` columns specify lengths.
