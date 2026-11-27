# NetPulse Device API

A FastAPI network-device API with in-memory, MongoDB, and optional MySQL storage.
It models device registration and status changes; it does not probe physical
devices.

## Run

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API documentation. The
API provides device creation/listing/lookup, status updates, alert listing, and
a health endpoint.

## Storage

`DEVICE_REPOSITORY` selects the backend. The default is `mongo`; set it to
`memory` for transient local data or `mysql` for MySQL persistence. MongoDB
uses `MONGODB_URI` and `MONGODB_DB_NAME` from `.env.example` and creates its
collections and indexes at startup.

For MySQL, set `MYSQL_DATABASE_URL` to a SQLAlchemy URL, for example:

```text
mysql+pymysql://user:password@localhost:3306/netpulse_db
```

Create the database, then apply the schema before starting the API:

```bash
DEVICE_REPOSITORY=mysql alembic upgrade head
DEVICE_REPOSITORY=mysql uvicorn app.main:app --reload
```

Do not commit `.env` files or real database credentials. MySQL repository tests
use SQLite and do not require a live MySQL server.

## Tests

```bash
python -m pytest -q
```

## Verification

At the latest check, all 21 tests passed and the initial Alembic migration
applied against SQLite. Live MySQL behavior remains unverified because a MySQL
server was not available.