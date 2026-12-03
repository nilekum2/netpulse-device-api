import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./netpulse_lab.db",
)
engine_kwargs = {"echo": True}
if DATABASE_URL.startswith("mysql"):
    engine_kwargs.update(
        {
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 1800,
        }
    )

engine = create_async_engine(DATABASE_URL, **engine_kwargs)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


class DeviceNode(Base):
    __tablename__ = "device_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hostname: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    alerts: Mapped[list["AlertEvent"]] = relationship(
        back_populates="device",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("device_nodes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    device: Mapped[DeviceNode] = relationship(back_populates="alerts")


class DeviceCreate(BaseModel):
    hostname: str = Field(min_length=1, max_length=128)
    ip_address: str = Field(min_length=1, max_length=45)


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    severity: str
    message: str
    created_at: datetime


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hostname: str
    ip_address: str
    status: str
    created_at: datetime
    alerts: list[AlertResponse]


@asynccontextmanager
async def lifespan(application: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="NetPulse FastAPI SQLAlchemy Lab",
    lifespan=lifespan,
)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


DBSession = Annotated[AsyncSession, Depends(get_db)]


@app.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def onboard_device(payload: DeviceCreate, db: DBSession):
    node = DeviceNode(hostname=payload.hostname, ip_address=payload.ip_address)
    initial_alert = AlertEvent(
        severity="INFO",
        message="Onboarded",
    )
    node.alerts.append(initial_alert)

    try:
        async with db.begin():
            db.add(node)
            await db.flush()
            await db.refresh(node)
            await db.refresh(initial_alert)
    except IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A device with this hostname already exists",
        ) from error

    return node


@app.get("/devices", response_model=list[DeviceResponse])
async def list_devices(db: DBSession):
    statement = (
        select(DeviceNode)
        .options(selectinload(DeviceNode.alerts))
        .order_by(DeviceNode.id.asc())
    )
    result = await db.execute(statement)
    return result.scalars().all()


@app.patch("/devices/{device_id}/status", response_model=DeviceResponse)
async def update_device_status(
    device_id: int,
    new_status: str,
    db: DBSession,
):
    async with db.begin():
        node = await db.get(DeviceNode, device_id, with_for_update=True)
        if node is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

        node.status = new_status
        node.alerts.append(
            AlertEvent(
                severity="WARNING",
                message=f"Status changed to {new_status}",
            )
        )
        await db.flush()

        await db.refresh(node)
        await db.execute(
            select(DeviceNode)
            .options(selectinload(DeviceNode.alerts))
            .where(DeviceNode.id == device_id)
        )

    return node
