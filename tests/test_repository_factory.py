from app.repositories import factory
from app.repositories.device_repository import InMemoryDeviceRepository
from app.repositories.mongo_device_repository import MongoDeviceRepository


def test_factory_selects_mongo_repository(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "mongo")

    assert isinstance(factory.create_device_repository(), MongoDeviceRepository)


def test_factory_selects_in_memory_repository(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "memory")

    assert isinstance(factory.create_device_repository(), InMemoryDeviceRepository)