"""Фабрики зависимостей модуля shipments для Depends."""

from typing import Annotated

from fastapi import Depends

from app.modules.shipments.repository import (
    InMemoryShipmentRepository,
    ShipmentRepository,
)
from app.modules.shipments.service import ShipmentService

# Один экземпляр на весь процесс: иначе данные «потеряются» между запросами.
_repository = InMemoryShipmentRepository()


def get_shipment_repository() -> ShipmentRepository:
    return _repository


ShipmentRepositoryDep = Annotated[ShipmentRepository, Depends(get_shipment_repository)]


def get_shipment_service(repository: ShipmentRepositoryDep) -> ShipmentService:
    return ShipmentService(repository)


ShipmentServiceDep = Annotated[ShipmentService, Depends(get_shipment_service)]
