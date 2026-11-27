import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pymongo import MongoClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker

from app.config import MONGODB_DB_NAME, MONGODB_URI
from app.db.collections import ensure_indexes
from app.db.sql_models import AlertRecord, DeviceRecord
from app.errors import DeviceAlreadyExistsError
from app.models import AlertResponse, DeviceResponse
from app.repositories.mongo_device_repository import MongoDeviceRepository
from app.repositories.mysql_device_repository import MySQLDeviceRepository

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DATABASE_INTEGRATION") != "1",
    reason="Set RUN_DATABASE_INTEGRATION=1 when MongoDB and MySQL are available.",
)


def make_device(device_id: str) -> DeviceResponse:
    return DeviceResponse(
        device_id=device_id,
        name="Integration Router",
        device_type="router",
        ip_address="192.0.2.10",
    )


def test_mongodb_repository_persistence_and_indexes() -> None:
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    database_name = f"{MONGODB_DB_NAME}_{uuid4().hex}"
    database = client[database_name]
    device_id = f"MONGO-{uuid4().hex}"
    device = make_device(device_id)
    try:
        client.admin.command("ping")
        ensure_indexes(database)
        repository = MongoDeviceRepository(database)
        assert repository.add_device(device) == device
        assert MongoDeviceRepository(database).get_device(device_id) == device

        with pytest.raises(DeviceAlreadyExistsError):
            repository.add_device(device)

        indexes = database.devices.index_information()
        assert indexes["device_id_1"]["unique"] is True
        alert_indexes = database.alerts.index_information()
        assert "device_id_1" in alert_indexes
        assert "timestamp_1" in alert_indexes

        alert = AlertResponse(
            device_id=device_id,
            message="Device went offline.",
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        assert repository.save_alert(alert) == alert
        assert repository.list_alerts() == [alert]
    finally:
        client.drop_database(database_name)
        client.close()


def test_mysql_repository_persistence_after_migration() -> None:
    database_url = os.environ["MYSQL_DATABASE_URL"]
    engine = create_engine(database_url, pool_pre_ping=True)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    repository = MySQLDeviceRepository(sessions)
    device_id = f"MYSQL-{uuid4().hex}"
    device = make_device(device_id)
    try:
        assert repository.add_device(device) == device
        assert MySQLDeviceRepository(sessions).get_device(device_id) == device

        with pytest.raises(DeviceAlreadyExistsError):
            repository.add_device(device)

        updated = repository.update_status(device_id, "offline")
        assert updated is not None
        assert updated.status == "offline"

        alert = AlertResponse(
            device_id=device_id,
            message="Device went offline.",
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        assert repository.save_alert(alert) == alert
        assert any(item.device_id == device_id for item in repository.list_alerts())
    finally:
        with sessions() as session:
            session.execute(
                delete(AlertRecord).where(AlertRecord.device_id == device_id)
            )
            session.execute(
                delete(DeviceRecord).where(DeviceRecord.device_id == device_id)
            )
            session.commit()
        repository.close()