import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app as production_app
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes import devices
from app.services.device_service import DeviceService


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    repository = InMemoryDeviceRepository()
    monkeypatch.setattr(devices, "repository", repository)
    monkeypatch.setattr(devices, "device_service", DeviceService(repository))
    application = FastAPI()
    application.include_router(devices.router)
    return TestClient(application)


def test_device_api_offline_alert_workflow(client: TestClient) -> None:
    device_payload = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }

    created = client.post("/devices", json=device_payload)
    assert created.status_code == 201
    assert created.json()["device_id"] == "RTR-101"
    assert client.get("/devices").json() == [created.json()]
    assert client.get("/devices/RTR-101").json() == created.json()

    status_url = "/devices/RTR-101/status"
    assert client.patch(status_url, json={"status": "offline"}).status_code == 200
    assert client.patch(status_url, json={"status": "offline"}).status_code == 200
    alerts = client.get("/alerts")
    assert alerts.status_code == 200
    assert len(alerts.json()) == 1
    assert alerts.json()[0]["device_id"] == "RTR-101"

    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=device_payload).status_code == 409
    assert client.get("/devices/missing").status_code == 404


def test_vite_origin_is_allowed_for_cors_preflight() -> None:
    response = TestClient(production_app).options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_device_api_updates_and_deletes_devices(client: TestClient) -> None:
    created = client.post(
        "/devices",
        json={
            "device_id": "RTR-CRUD",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.168.10.1",
        },
    )
    assert created.status_code == 201

    updated = client.put(
        "/devices/RTR-CRUD",
        json={
            "name": "Updated Router",
            "device_type": "switch",
            "ip_address": "192.168.10.2",
            "status": "online",
            "location": "Server room",
        },
    )
    assert updated.status_code == 200
    assert updated.json() == {
        "device_id": "RTR-CRUD",
        "name": "Updated Router",
        "device_type": "switch",
        "ip_address": "192.168.10.2",
        "status": "online",
        "location": "Server room",
    }

    deleted = client.delete("/devices/RTR-CRUD")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get("/devices/RTR-CRUD").status_code == 404
    assert client.delete("/devices/RTR-CRUD").status_code == 404
