import pytest
from pydantic import ValidationError

from app.models import DeviceCreate


def test_device_create_rejects_invalid_ipv4_address() -> None:
    with pytest.raises(ValidationError):
        DeviceCreate(
            device_id="RTR-101",
            name="Gateway",
            device_type="router",
            ip_address="2001:db8::1",
        )