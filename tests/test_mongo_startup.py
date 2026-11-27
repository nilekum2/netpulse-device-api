import asyncio

from app.main import app, lifespan
from app.repositories.mongo_device_repository import MongoDeviceRepository


def test_lifespan_initializes_indexes_before_serving_and_closes_client(
    monkeypatch,
) -> None:
    calls: list[object] = []
    database = object()

    monkeypatch.setattr(
        "app.main.repository", MongoDeviceRepository(database)  # type: ignore[arg-type]
    )
    monkeypatch.setattr(
        "app.main.ensure_indexes", lambda received_db: calls.append(received_db)
    )
    monkeypatch.setattr("app.main.close_mongo_client", lambda: calls.append("closed"))

    async def run_lifespan() -> None:
        async with lifespan(app):
            assert calls == [database]
            calls.append("serving")

    asyncio.run(run_lifespan())

    assert calls == [database, "serving", "closed"]