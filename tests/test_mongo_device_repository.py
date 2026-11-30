from types import SimpleNamespace
from uuid import uuid4

import pytest
from pymongo.errors import DuplicateKeyError

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION
from app.errors import DeviceAlreadyExistsError
from app.models import AlertResponse, DeviceResponse
from app.repositories.mongo_device_repository import MongoDeviceRepository


class FakeCollection:
    def __init__(self) -> None:
        self.documents: list[dict[str, object]] = []

    def insert_one(self, document: dict[str, object]) -> None:
        if any(
            existing.get("device_id") == document.get("device_id")
            for existing in self.documents
        ):
            raise DuplicateKeyError("duplicate device_id")
        self.documents.append({"_id": object(), **document})

    def find(self, query: dict[str, object]) -> list[dict[str, object]]:
        return self.documents.copy()

    def find_one(self, query: dict[str, object]) -> dict[str, object] | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    def find_one_and_update(
        self,
        query: dict[str, object],
        update: dict[str, dict[str, object]],
        return_document: object,
    ) -> dict[str, object] | None:
        document = self.find_one(query)
        if document is not None:
            document.update(update["$set"])
        return document

    def delete_one(self, query: dict[str, object]) -> SimpleNamespace:
        document = self.find_one(query)
        if document is not None:
            self.documents.remove(document)
        return SimpleNamespace(deleted_count=int(document is not None))


class FakeDatabase:
    def __init__(self) -> None:
        self.collections = {
            DEVICES_COLLECTION: FakeCollection(),
            ALERTS_COLLECTION: FakeCollection(),
        }

    def __getitem__(self, collection_name: str) -> FakeCollection:
        return self.collections[collection_name]


def make_device() -> DeviceResponse:
    return DeviceResponse(
        device_id=f"RTR-{uuid4().hex[:8]}",
        name="Gateway",
        device_type="router",
        ip_address="192.0.2.10",
    )


def test_mongo_repository_methods_strip_internal_id_fields() -> None:
    repository = MongoDeviceRepository(FakeDatabase())  # type: ignore[arg-type]
    device = make_device()

    added_device = repository.add_device(device)
    assert added_device == device
    assert not hasattr(added_device, "_id")
    assert repository.get_device(device.device_id) == device
    assert repository.list_devices() == [device]

    updated_device = repository.update_status(device.device_id, "offline")
    assert updated_device is not None
    assert updated_device.status == "offline"
    assert not hasattr(updated_device, "_id")

    replacement = updated_device.model_copy(
        update={"name": "Updated gateway", "location": "Server room"}
    )
    assert repository.update_device(device.device_id, replacement) == replacement
    assert repository.update_device("missing", replacement) is None

    alert = AlertResponse(device_id=device.device_id, message="Device offline")
    assert repository.save_alert(alert) == alert
    assert repository.list_alerts() == [alert]
    assert repository.delete(device.device_id) is True
    assert repository.get_device(device.device_id) is None


def test_mongo_repository_translates_duplicate_key_error() -> None:
    repository = MongoDeviceRepository(FakeDatabase())  # type: ignore[arg-type]
    device = make_device()
    repository.add_device(device)

    with pytest.raises(DeviceAlreadyExistsError):
        repository.add_device(device)