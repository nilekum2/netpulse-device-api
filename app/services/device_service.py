from __future__ import annotations

from app.events import (
    DeviceCreated,
    DeviceDeleted,
    create_offline_alert,
    publish_event,
)
from app.errors import DeviceAlreadyExistsError, DeviceNotFoundError
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceUpdate,
    StatusUpdate,
)
from app.repositories.device_repository import DeviceRepository


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceResponse) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(f"Device {device.device_id} already exists")
        registered_device = self._repository.add_device(device)
        publish_event(DeviceCreated(device_id=registered_device.device_id))
        return registered_device

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    def update_status(
        self, device_id: str, status_update: StatusUpdate | DeviceStatus
    ) -> DeviceResponse:
        current_device = self.get(device_id)
        new_status = (
            status_update.status
            if isinstance(status_update, StatusUpdate)
            else StatusUpdate(status=status_update).status
        )
        updated_device = self._repository.update_status(device_id, new_status)
        if updated_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        if current_device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self._repository, device_id)
        return updated_device

    def update_device(
        self, device_id: str, device_data: DeviceUpdate
    ) -> DeviceResponse:
        current_device = self.get(device_id)
        updated_device = self._repository.update_device(
            device_id,
            DeviceResponse(device_id=device_id, **device_data.model_dump()),
        )
        if updated_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        if current_device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self._repository, device_id)
        return updated_device

    def create_device(self, device_data: DeviceCreate) -> DeviceResponse:
        return self.register(DeviceResponse(**device_data.model_dump()))

    def list_devices(self) -> list[DeviceResponse]:
        return self.list()

    def get_device(self, device_id: str) -> DeviceResponse:
        return self.get(device_id)

    def delete_device(self, device_id: str) -> None:
        if not self._repository.delete(device_id):
            raise DeviceNotFoundError(f"Device {device_id} not found")
        publish_event(DeviceDeleted(device_id=device_id))