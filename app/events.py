from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, TypeAlias

from app.models import AlertResponse

if TYPE_CHECKING:
    from app.repositories.device_repository import InMemoryDeviceRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeviceCreated:
    device_id: str


@dataclass(frozen=True)
class DeviceDeleted:
    device_id: str


DeviceEvent: TypeAlias = DeviceCreated | DeviceDeleted


def publish_event(event: DeviceEvent) -> None:
    logger.info("device_event=%s device_id=%s", type(event).__name__, event.device_id)


def create_offline_alert(
    repository: InMemoryDeviceRepository, device_id: str
) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)