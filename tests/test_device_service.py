from uuid import uuid4

import pytest

from app.models import DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def device_service() -> DeviceService:
    repository = InMemoryDeviceRepository()
    return DeviceService(repository)


def make_device(status: str = "online") -> DeviceResponse:
    return DeviceResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        name="Gateway",
        device_type="router",
        ip_address="192.0.2.10",
        status=status,
    )


def test_registration(device_service: DeviceService) -> None:
    device = device_service.register(make_device())

    assert device_service.get(device.device_id) == device
    assert device_service.list() == [device]


def test_register_raises_for_duplicate_id(device_service: DeviceService) -> None:
    device = make_device()
    device_service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        device_service.register(device)


def test_get_and_update_raise_for_missing_device(device_service: DeviceService) -> None:
    missing_device_id = "RTR-MISSING"

    with pytest.raises(DeviceNotFoundError):
        device_service.get(missing_device_id)
    with pytest.raises(DeviceNotFoundError):
        device_service.update_status(missing_device_id, "offline")


def test_initial_offline_registration_does_not_create_alert(
    device_service: DeviceService,
) -> None:
    device = device_service.register(make_device(status="offline"))

    device_service.update_status(device.device_id, "offline")

    assert device_service.list_alerts() == []


def test_online_to_offline_creates_one_alert_even_when_repeated(
    device_service: DeviceService,
) -> None:
    device = device_service.register(make_device())

    device_service.update_status(device.device_id, StatusUpdate(status="offline"))
    device_service.update_status(device.device_id, "offline")

    alerts = device_service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert "went offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset().total_seconds() == 0