"""Бизнес-правила модуля shipments: статусы, права, проверки. Не знает про HTTP."""

from uuid import UUID

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.shipments.models import Shipment, ShipmentStatus
from app.modules.shipments.repository import ShipmentRepository
from app.modules.shipments.schemas import ShipmentCreate


class ShipmentService:
    def __init__(self, repository: ShipmentRepository) -> None:
        self._repository = repository

    async def create(self, sender_id: UUID, data: ShipmentCreate) -> Shipment:
        shipment = Shipment(sender_id=sender_id, **data.model_dump())
        return await self._repository.add(shipment)

    async def get(self, shipment_id: UUID) -> Shipment:
        shipment = await self._repository.get(shipment_id)
        if shipment is None:
            raise NotFoundError("Shipment not found")
        return shipment

    async def list_all(self) -> list[Shipment]:
        return await self._repository.list_all()

    async def publish(self, shipment_id: UUID) -> Shipment:
        shipment = await self.get(shipment_id)
        if shipment.status != ShipmentStatus.DRAFT:
            raise ConflictError("Only draft shipment can be published")
        shipment.status = ShipmentStatus.PUBLISHED
        return await self._repository.save(shipment)

    async def cancel(self, shipment_id: UUID) -> Shipment:
        shipment = await self.get(shipment_id)
        if shipment.status not in {ShipmentStatus.DRAFT, ShipmentStatus.PUBLISHED}:
            raise ConflictError("Only draft or published shipment can be cancelled")
        shipment.status = ShipmentStatus.CANCELLED
        return await self._repository.save(shipment)
