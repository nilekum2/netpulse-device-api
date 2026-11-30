from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION
from app.db.collections import (
    deserialize_alert,
    deserialize_device,
    serialize_alert,
    serialize_device,
)
from app.db.mongo import get_database
from app.errors import DeviceAlreadyExistsError
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class MongoDeviceRepository:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def database(self) -> Database:
        if self._database is None:
            self._database = get_database()
        return self._database

    @property
    def _devices(self):
        return self.database[DEVICES_COLLECTION]

    @property
    def _alerts(self):
        return self.database[ALERTS_COLLECTION]

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        document = serialize_device(device)
        try:
            self._devices.insert_one(document)
        except DuplicateKeyError as error:
            raise DeviceAlreadyExistsError(
                f"Device {device.device_id} already exists"
            ) from error
        return deserialize_device(document)

    def list_devices(self) -> list[DeviceResponse]:
        return [deserialize_device(document) for document in self._devices.find({})]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        document = self._devices.find_one({"device_id": device_id})
        return deserialize_device(document) if document is not None else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse | None:
        document = self._devices.find_one_and_update(
            {"device_id": device_id},
            {"$set": {"status": status}},
            return_document=ReturnDocument.AFTER,
        )
        return deserialize_device(document) if document is not None else None

    def update_device(
        self, device_id: str, device: DeviceResponse
    ) -> DeviceResponse | None:
        update_fields = device.model_dump(exclude={"device_id"})
        document = self._devices.find_one_and_update(
            {"device_id": device_id},
            {"$set": update_fields},
            return_document=ReturnDocument.AFTER,
        )
        return deserialize_device(document) if document is not None else None

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        document = serialize_alert(alert)
        self._alerts.insert_one(document)
        return deserialize_alert(document)

    def list_alerts(self) -> list[AlertResponse]:
        return [deserialize_alert(document) for document in self._alerts.find({})]

    def delete(self, device_id: str) -> bool:
        result = self._devices.delete_one({"device_id": device_id})
        return result.deleted_count > 0