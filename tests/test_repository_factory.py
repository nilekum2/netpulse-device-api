from app.repositories import factory
from app.repositories.device_repository import InMemoryDeviceRepository
from app.repositories.mongo_device_repository import MongoDeviceRepository
from app.repositories.mysql_device_repository import MySQLDeviceRepository


def test_factory_selects_mongo_repository(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "mongo")

    assert isinstance(factory.create_device_repository(), MongoDeviceRepository)


def test_factory_selects_in_memory_repository(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "memory")

    assert isinstance(factory.create_device_repository(), InMemoryDeviceRepository)


def test_factory_selects_mysql_repository(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "mysql")
    monkeypatch.setattr(factory, "MYSQL_DATABASE_URL", "sqlite://")

    repository = factory.create_device_repository()
    assert isinstance(repository, MySQLDeviceRepository)
    repository.close()


def test_factory_requires_mysql_database_url(monkeypatch) -> None:
    monkeypatch.setattr(factory, "DEVICE_REPOSITORY", "mysql")
    monkeypatch.setattr(factory, "MYSQL_DATABASE_URL", "")

    try:
        factory.create_device_repository()
    except ValueError as error:
        assert "MYSQL_DATABASE_URL" in str(error)
    else:
        raise AssertionError("Expected missing MySQL URL to be rejected")