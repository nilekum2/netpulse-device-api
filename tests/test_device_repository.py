from uuid import uuid4

from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository


def test_repository_returns_copies_and_stores_alerts_per_instance() -> None:
    repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        name="Gateway",
        device_type="router",
        ip_address="192.0.2.10",
    )
    repository.add_device(device)

    device.name = "Changed after add"
    assert repository.get_device(device.device_id).name == "Gateway"

    listed_devices = repository.list_devices()
    listed_devices[0].name = "Changed from list"
    assert repository.get_device(device.device_id).name == "Gateway"

    fetched_device = repository.get_device(device.device_id)
    assert fetched_device is not None
    fetched_device.name = "Changed outside repository"
    assert repository.get_device(device.device_id).name == "Gateway"

    updated_device = repository.update_status(device.device_id, "offline")
    assert updated_device is not None
    updated_device.status = "online"
    assert repository.get_device(device.device_id).status == "offline"

    alert = AlertResponse(device_id=device.device_id, message="Device offline")
    repository.save_alert(alert)
    alert.message = "Changed after save"
    assert repository.list_alerts()[0].message == "Device offline"
    repository.list_alerts()[0].message = "Changed outside repository"
    assert repository.list_alerts()[0].message == "Device offline"
    assert InMemoryDeviceRepository().list_devices() == []
    assert InMemoryDeviceRepository().list_alerts() == []


def test_repository_updates_device_fields_without_changing_id() -> None:
    repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id="RTR-101",
        name="Gateway",
        device_type="router",
        ip_address="192.0.2.10",
    )
    repository.add_device(device)
    updated = device.model_copy(
        update={
            "name": "Updated gateway",
            "device_type": "switch",
            "ip_address": "192.0.2.20",
            "location": "Server room",
        }
    )

    assert repository.update_device(device.device_id, updated) == updated
    assert repository.update_device("missing", updated) is None