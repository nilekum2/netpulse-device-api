import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from microservices.fastapi_sqlalchemy_lab import AlertEvent, Base, DeviceNode, app, get_db


TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite+aiosqlite:///./test_netpulse.db")


@pytest_asyncio.fixture
async def test_session():
    engine = create_async_engine(TEST_DB_URL, future=True)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_factory() as session:
        yield session

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_session: AsyncSession):
    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_onboard_device_creates_node_and_initial_alert(client: AsyncClient):
    response = await client.post(
        "/devices",
        json={"hostname": "cisco-core-01", "ip_address": "10.20.1.10"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["hostname"] == "cisco-core-01"
    assert data["status"] == "ACTIVE"
    assert len(data["alerts"]) == 1
    assert data["alerts"][0]["severity"] == "INFO"


@pytest.mark.asyncio
async def test_duplicate_hostname_returns_409_and_rolls_back_atomically(
    client: AsyncClient,
    test_session: AsyncSession,
):
    payload = {"hostname": "dist-sw-02", "ip_address": "10.20.2.20"}

    first = await client.post("/devices", json=payload)
    second = await client.post("/devices", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409

    node_count = await test_session.scalar(select(func.count()).select_from(DeviceNode))
    alert_count = await test_session.scalar(select(func.count()).select_from(AlertEvent))
    assert node_count == 1
    assert alert_count == 1


@pytest.mark.asyncio
async def test_status_patch_updates_node_and_appends_warning(
    client: AsyncClient,
):
    onboarded = await client.post(
        "/devices",
        json={"hostname": "edge-sw-01", "ip_address": "192.168.10.1"},
    )
    device_id = onboarded.json()["id"]

    response = await client.patch(
        f"/devices/{device_id}/status",
        params={"new_status": "MAINTENANCE"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "MAINTENANCE"
    assert [alert["severity"] for alert in data["alerts"]] == ["INFO", "WARNING"]


@pytest.mark.asyncio
async def test_missing_device_returns_404(client: AsyncClient):
    response = await client.patch(
        "/devices/999/status",
        params={"new_status": "OFFLINE"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_devices_eagerly_loads_alerts(client: AsyncClient):
    await client.post(
        "/devices",
        json={"hostname": "access-sw-01", "ip_address": "10.30.1.1"},
    )

    response = await client.get("/devices")

    assert response.status_code == 200
    devices = response.json()
    assert len(devices) == 1
    assert devices[0]["alerts"][0]["severity"] == "INFO"
