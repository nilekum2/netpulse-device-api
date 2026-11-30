import ipaddress
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


def _validate_ipv4(value: str) -> str:
    try:
        return str(ipaddress.IPv4Address(value))
    except ipaddress.AddressValueError as error:
        raise ValueError("ip_address must be a valid IPv4 address") from error


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "device_id": "RTR-101",
                    "name": "Core Router",
                    "device_type": "router",
                    "ip_address": "192.168.1.1",
                    "status": "online",
                    "location": "Server room",
                }
            ]
        }
    )

    device_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"
    location: str | None = Field(default=None, max_length=200)

    _validate_ip_address = field_validator("ip_address")(_validate_ipv4)


class DeviceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus
    location: str | None = Field(default=None, max_length=200)

    _validate_ip_address = field_validator("ip_address")(_validate_ipv4)


class DeviceResponse(BaseModel):
    device_id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"
    location: str | None = Field(default=None, max_length=200)

    _validate_ip_address = field_validator("ip_address")(_validate_ipv4)


class StatusUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"status": "offline"}]}
    )

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(BaseModel):
    status: Literal["ok"]