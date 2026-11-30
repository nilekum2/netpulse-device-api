from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db.sql_models import AlertRecord, DeviceRecord
from app.errors import DeviceAlreadyExistsError
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class MySQLDeviceRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        with self._sessions() as session:
            record = DeviceRecord(
                device_id=device.device_id,
                name=device.name,
                device_type=device.device_type,
                ip_address=device.ip_address,
                status=device.status,
                location=device.location,
            )
            session.add(record)
            try:
                session.commit()
                session.refresh(record)
            except IntegrityError as error:
                session.rollback()
                raise DeviceAlreadyExistsError(
                    f"Device {device.device_id} already exists"
                ) from error
            return self._to_device_response(record)

    def list_devices(self) -> list[DeviceResponse]:
        with self._sessions() as session:
            records = session.scalars(select(DeviceRecord).order_by(DeviceRecord.id)).all()
            return [self._to_device_response(record) for record in records]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        with self._sessions() as session:
            record = session.scalar(
                select(DeviceRecord).where(DeviceRecord.device_id == device_id)
            )
            return self._to_device_response(record) if record is not None else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse | None:
        with self._sessions() as session:
            record = session.scalar(
                select(DeviceRecord).where(DeviceRecord.device_id == device_id)
            )
            if record is None:
                return None
            record.status = status
            try:
                session.commit()
                session.refresh(record)
            except Exception:
                session.rollback()
                raise
            return self._to_device_response(record)

    def update_device(
        self, device_id: str, device: DeviceResponse
    ) -> DeviceResponse | None:
        with self._sessions() as session:
            record = session.scalar(
                select(DeviceRecord).where(DeviceRecord.device_id == device_id)
            )
            if record is None:
                return None
            record.name = device.name
            record.device_type = device.device_type
            record.ip_address = device.ip_address
            record.status = device.status
            record.location = device.location
            try:
                session.commit()
                session.refresh(record)
            except Exception:
                session.rollback()
                raise
            return self._to_device_response(record)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        timestamp = alert.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
        with self._sessions() as session:
            record = AlertRecord(
                device_id=alert.device_id,
                message=alert.message,
                timestamp=timestamp,
            )
            session.add(record)
            try:
                session.commit()
                session.refresh(record)
            except Exception:
                session.rollback()
                raise
            return self._to_alert_response(record)

    def list_alerts(self) -> list[AlertResponse]:
        with self._sessions() as session:
            records = session.scalars(select(AlertRecord).order_by(AlertRecord.id)).all()
            return [self._to_alert_response(record) for record in records]

    def delete(self, device_id: str) -> bool:
        with self._sessions() as session:
            record = session.scalar(
                select(DeviceRecord).where(DeviceRecord.device_id == device_id)
            )
            if record is None:
                return False
            session.delete(record)
            session.commit()
            return True

    def close(self) -> None:
        bind = self._sessions.kw.get("bind")
        if bind is not None:
            bind.dispose()

    @staticmethod
    def _to_device_response(record: DeviceRecord) -> DeviceResponse:
        return DeviceResponse(
            device_id=record.device_id,
            name=record.name,
            device_type=record.device_type,
            ip_address=record.ip_address,
            status=record.status,
            location=record.location,
        )

    @staticmethod
    def _to_alert_response(record: AlertRecord) -> AlertResponse:
        timestamp = record.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        else:
            timestamp = timestamp.astimezone(timezone.utc)
        return AlertResponse(
            device_id=record.device_id,
            message=record.message,
            timestamp=timestamp,
        )