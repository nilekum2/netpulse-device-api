from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION
from app.db.collections import (
    deserialize_alert,
    deserialize_device,
    ensure_indexes,
    serialize_alert,
    serialize_device,
)
from app.models import AlertResponse, DeviceResponse


def test_device_document_round_trip() -> None:
    device = DeviceResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        name="Gateway",
        device_type="router",
        ip_address="192.0.2.10",
        location="Server room",
    )

    document = serialize_device(device)

    assert document["device_id"] == str(device.device_id)
    assert deserialize_device({**document, "_id": "mongo-id"}) == device


def test_legacy_device_document_defaults_missing_location() -> None:
    device = DeviceResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        name="Legacy gateway",
        device_type="router",
        ip_address="192.0.2.11",
    )
    document = serialize_device(device)

    assert "location" not in document
    assert deserialize_device(document).location is None


def test_alert_document_round_trip_preserves_utc() -> None:
    alert = AlertResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        message="Device went offline",
        timestamp=datetime.now(timezone.utc),
    )

    document = serialize_alert(alert)
    restored = deserialize_alert({**document, "_id": "mongo-id"})

    assert restored == alert
    assert restored.timestamp.utcoffset().total_seconds() == 0


def test_ensure_indexes_creates_unique_device_id_index() -> None:
    calls: list[tuple[str, list[tuple[str, int]], dict[str, Any]]] = []
    created_collections: list[str] = []

    class FakeCollection:
        def __init__(self, collection_name: str) -> None:
            self.collection_name = collection_name

        def create_index(
            self, keys: list[tuple[str, int]], **options: Any
        ) -> None:
            calls.append((self.collection_name, keys, options))

    class FakeDatabase:
        def __init__(self) -> None:
            self.collections = {
                DEVICES_COLLECTION: FakeCollection(DEVICES_COLLECTION),
                ALERTS_COLLECTION: FakeCollection(ALERTS_COLLECTION),
            }

        def list_collection_names(self) -> list[str]:
            return created_collections.copy()

        def create_collection(self, collection_name: str) -> None:
            created_collections.append(collection_name)

        def __getitem__(self, collection_name: str) -> FakeCollection:
            return self.collections[collection_name]

    database = FakeDatabase()
    ensure_indexes(database)  # type: ignore[arg-type]
    ensure_indexes(database)  # type: ignore[arg-type]

    assert created_collections == [DEVICES_COLLECTION, ALERTS_COLLECTION]
    expected_indexes = [
        (
            DEVICES_COLLECTION,
            [("device_id", 1)],
            {"unique": True},
        ),
        (
            ALERTS_COLLECTION,
            [("device_id", 1)],
            {},
        ),
        (
            ALERTS_COLLECTION,
            [("timestamp", 1)],
            {},
        ),
    ]
    assert calls == expected_indexes * 2