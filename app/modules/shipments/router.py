"""HTTP-слой модуля shipments: маршруты, коды ответов. Бизнес-логики и SQL здесь нет."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.shipments.dependencies import ShipmentServiceDep
from app.modules.shipments.models import Shipment
from app.modules.shipments.schemas import ShipmentCreate, ShipmentRead

router = APIRouter(prefix="/shipments", tags=["shipments"])

# ⚠️ Заглушка: настоящего пользователя будем брать из токена (этап 4).
CURRENT_SENDER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.post("", response_model=ShipmentRead, status_code=status.HTTP_201_CREATED)
async def create_shipment(
    data: ShipmentCreate, service: ShipmentServiceDep
) -> Shipment:
    return await service.create(CURRENT_SENDER_ID, data)


@router.get("", response_model=list[ShipmentRead])
async def list_shipments(service: ShipmentServiceDep) -> list[Shipment]:
    return await service.list_all()


@router.get("/{shipment_id}", response_model=ShipmentRead)
async def get_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.get(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.post("/{shipment_id}/publish", response_model=ShipmentRead)
async def publish_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.publish(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/{shipment_id}/cancel", response_model=ShipmentRead)
async def cancel_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.cancel(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error
