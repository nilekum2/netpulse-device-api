from datetime import datetime, timezone
from typing import Any, Mapping, NotRequired, TypedDict

from pymongo import ASCENDING
from pymongo.database import Database
from pymongo.errors import CollectionInvalid

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION
from app.models import AlertResponse, DeviceResponse


class DeviceDocument(TypedDict):
    device_id: str
    name: str
    device_type: str
    ip_address: str
    status: str
    location: NotRequired[str | None]


class AlertDocument(TypedDict):
    device_id: str
    message: str
    timestamp: datetime


def serialize_device(device: DeviceResponse) -> DeviceDocument:
    document: DeviceDocument = {
        "device_id": str(device.device_id),
        "name": device.name,
        "device_type": device.device_type,
        "ip_address": device.ip_address,
        "status": device.status,
    }
    if device.location is not None:
        document["location"] = device.location
    return document


def deserialize_device(document: Mapping[str, Any]) -> DeviceResponse:
    return DeviceResponse(
        device_id=str(document["device_id"]),
        name=document["name"],
        device_type=document["device_type"],
        ip_address=document["ip_address"],
        status=document["status"],
        location=document.get("location"),
    )


def serialize_alert(alert: AlertResponse) -> AlertDocument:
    timestamp = alert.timestamp
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)
    return {
        "device_id": str(alert.device_id),
        "message": alert.message,
        "timestamp": timestamp,
    }


def deserialize_alert(document: Mapping[str, Any]) -> AlertResponse:
    timestamp = document["timestamp"]
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)
    return AlertResponse(
        device_id=str(document["device_id"]),
        message=document["message"],
        timestamp=timestamp,
    )


def ensure_indexes(db: Database) -> None:
    existing_collections = set(db.list_collection_names())
    for collection_name in (DEVICES_COLLECTION, ALERTS_COLLECTION):
        if collection_name not in existing_collections:
            try:
                db.create_collection(collection_name)
            except CollectionInvalid:
                if collection_name not in db.list_collection_names():
                    raise
    db[DEVICES_COLLECTION].create_index(
        [("device_id", ASCENDING)],
        unique=True,
    )
    db[ALERTS_COLLECTION].create_index(
        [("device_id", ASCENDING)],
    )
    db[ALERTS_COLLECTION].create_index(
        [("timestamp", ASCENDING)],
    )