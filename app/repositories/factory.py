from app.config import DEVICE_REPOSITORY
from app.repositories.device_repository import DeviceRepository, InMemoryDeviceRepository
from app.repositories.mongo_device_repository import MongoDeviceRepository


def create_device_repository() -> DeviceRepository:
    if DEVICE_REPOSITORY == "mongo":
        return MongoDeviceRepository()
    if DEVICE_REPOSITORY == "memory":
        return InMemoryDeviceRepository()
    raise ValueError(
        "DEVICE_REPOSITORY must be either 'mongo' or 'memory'"
    )