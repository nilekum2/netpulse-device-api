# FastAPI, MySQL, and SQLAlchemy Lab

This module contains the executable SQLAlchemy 2.0 lab from the workbook.

## 1. Create the environment

```bash
cd /home/nilekum2615/netpulse-device-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r microservices/requirements.txt
```

## 2. Start MySQL

```bash
cd microservices
docker compose up -d
cd ..
```

Wait for the `netpulse-mysql` health check to become healthy. This setup creates `netpulse_db` and the `netpulse_user` account.

To create the dedicated test database:

```bash
docker exec -i netpulse-mysql mysql -uroot -prootpass <<'SQL'
CREATE DATABASE IF NOT EXISTS netpulse_test_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON netpulse_test_db.* TO 'netpulse_user'@'%';
FLUSH PRIVILEGES;
SQL
```

## 3. Export the database URL

```bash
export DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_db?charset=utf8mb4"
```

Verify MySQL connectivity:

```bash
python -c "import asyncio, os; from sqlalchemy.ext.asyncio import create_async_engine; from sqlalchemy import text; async def check(): eng=create_async_engine(os.environ['DATABASE_URL']); async with eng.connect() as c: print('MySQL Connected ->', (await c.execute(text('SELECT VERSION()'))).scalar()); await eng.dispose(); asyncio.run(check())"
```

## 4. Run FastAPI

From the repository root:

```bash
uvicorn microservices.fastapi_sqlalchemy_lab:app --host 0.0.0.0 --port 8000 --reload
```

SQLite is also supported without MySQL:

```bash
unset DATABASE_URL
uvicorn microservices.fastapi_sqlalchemy_lab:app --host 127.0.0.1 --port 8000 --reload
```

## 5. Exercise the API

```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{"hostname":"edge-sw-01","ip_address":"192.168.10.1"}'

curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{"hostname":"edge-sw-01","ip_address":"192.168.10.1"}'

curl -X PATCH "http://127.0.0.1:8000/devices/1/status?new_status=MAINTENANCE"
curl http://127.0.0.1:8000/devices
```

The duplicate POST returns `409 Conflict`; the status PATCH adds a `WARNING` alert.

## 6. Run tests

SQLite tests:

```bash
pytest -q microservices/test_fastapi_sqlalchemy.py -v
```

MySQL tests:

```bash
export TEST_DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_test_db?charset=utf8mb4"
pytest -q microservices/test_fastapi_sqlalchemy.py -v
```

## Troubleshooting

- `MissingGreenlet`: keep `expire_on_commit=False` and use `selectinload` before returning relationships.
- `MySQL server has gone away`: keep `pool_pre_ping=True` and `pool_recycle=1800`.
- `cryptography package is required`: install `cryptography` with the lab requirements.
- `VARCHAR requires a length`: every MySQL `String` column must use an explicit length.
