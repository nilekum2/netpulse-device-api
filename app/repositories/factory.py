from app.config import DEVICE_REPOSITORY, MYSQL_DATABASE_URL
from app.repositories.device_repository import DeviceRepository, InMemoryDeviceRepository
from app.repositories.mongo_device_repository import MongoDeviceRepository
from app.repositories.mysql_device_repository import MySQLDeviceRepository


def create_device_repository() -> DeviceRepository:
    if DEVICE_REPOSITORY == "mongo":
        return MongoDeviceRepository()
    if DEVICE_REPOSITORY == "memory":
        return InMemoryDeviceRepository()
    if DEVICE_REPOSITORY == "mysql":
        if not MYSQL_DATABASE_URL:
            raise ValueError("MYSQL_DATABASE_URL is required for the MySQL repository")
        from app.db.session import create_session_factory

        return MySQLDeviceRepository(create_session_factory(MYSQL_DATABASE_URL))
    raise ValueError(
        "DEVICE_REPOSITORY must be 'mongo', 'memory', or 'mysql'"
    )