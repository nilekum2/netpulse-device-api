from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.sql_models import Base
from app.errors import DeviceAlreadyExistsError
from app.models import AlertResponse, DeviceResponse
from app.repositories.mysql_device_repository import MySQLDeviceRepository


@pytest.fixture
def repository() -> MySQLDeviceRepository:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    repository = MySQLDeviceRepository(sessions)
    yield repository
    repository.close()


def make_device() -> DeviceResponse:
    return DeviceResponse(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_mysql_repository_supports_device_and_alert_operations(
    repository: MySQLDeviceRepository,
) -> None:
    device = make_device()

    assert repository.add_device(device) == device
    assert repository.get_device(device.device_id) == device
    assert repository.list_devices() == [device]

    updated = repository.update_status(device.device_id, "offline")
    assert updated is not None
    assert updated.status == "offline"
    assert repository.update_status("missing", "offline") is None

    replacement = updated.model_copy(
        update={"name": "Updated router", "ip_address": "192.168.10.2", "location": "Rack 4"}
    )
    assert repository.update_device(device.device_id, replacement) == replacement
    assert repository.update_device("missing", replacement) is None

    alert = AlertResponse(
        device_id=device.device_id,
        message="Device offline",
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    assert repository.save_alert(alert) == alert
    assert repository.list_alerts() == [alert]

    assert repository.delete(device.device_id) is True
    assert repository.delete(device.device_id) is False


def test_mysql_repository_translates_duplicate_device_ids(
    repository: MySQLDeviceRepository,
) -> None:
    device = make_device()
    repository.add_device(device)

    with pytest.raises(DeviceAlreadyExistsError):
        repository.add_device(device)