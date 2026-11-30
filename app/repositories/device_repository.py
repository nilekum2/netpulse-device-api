from typing import Protocol

from app.models import AlertResponse, DeviceResponse, DeviceStatus


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceResponse) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse | None: ...

    def update_device(
        self, device_id: str, device: DeviceResponse
    ) -> DeviceResponse | None: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...

    def delete(self, device_id: str) -> bool: ...


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        stored_device = device.model_copy(deep=True)
        self._devices[stored_device.device_id] = stored_device
        return stored_device.model_copy(deep=True)

    def list_devices(self) -> list[DeviceResponse]:
        return [device.model_copy(deep=True) for device in self._devices.values()]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device is not None else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None
        device.status = status
        return device.model_copy(deep=True)

    def update_device(
        self, device_id: str, updated_device: DeviceResponse
    ) -> DeviceResponse | None:
        if device_id not in self._devices:
            return None
        stored_device = updated_device.model_copy(deep=True)
        stored_device.device_id = device_id
        self._devices[device_id] = stored_device
        return stored_device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        stored_alert = alert.model_copy(deep=True)
        self._alerts.append(stored_alert)
        return stored_alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]

    def delete(self, device_id: str) -> bool:
        return self._devices.pop(device_id, None) is not None