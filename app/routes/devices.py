from fastapi import APIRouter, HTTPException, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceUpdate,
    HealthResponse,
    StatusUpdate,
)
from app.repositories.factory import create_device_repository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

router = APIRouter()
repository = create_device_repository()
device_service = DeviceService(repository)


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["devices"],
    responses={
        status.HTTP_409_CONFLICT: {"description": "A device with this ID already exists."}
    },
)
def create_device(device_data: DeviceCreate) -> DeviceResponse:
    try:
        return device_service.create_device(device_data)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices() -> list[DeviceResponse]:
    return device_service.list()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    tags=["devices"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def get_device(device_id: str) -> DeviceResponse:
    try:
        return device_service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.put(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    tags=["devices"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def update_device(device_id: str, device_data: DeviceUpdate) -> DeviceResponse:
    try:
        return device_service.update_device(device_id, device_data)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.delete(
    "/devices/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["devices"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def delete_device(device_id: str) -> None:
    try:
        device_service.delete_device(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    tags=["devices"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def update_device_status(device_id: str, status_update: StatusUpdate) -> DeviceResponse:
    try:
        return device_service.update_status(device_id, status_update)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts() -> list[AlertResponse]:
    return device_service.list_alerts()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    return HealthResponse(status="ok")