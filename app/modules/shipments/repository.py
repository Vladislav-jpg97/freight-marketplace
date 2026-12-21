"""Доступ к данным модуля shipments: запросы к БД. Бизнес-правил здесь нет."""

from typing import Protocol
from uuid import UUID

from app.modules.shipments.models import Shipment


class ShipmentRepository(Protocol):
    """Контракт хранилища грузов: что умеет репозиторий, а не как."""

    async def add(self, shipment: Shipment) -> Shipment: ...

    async def get(self, shipment_id: UUID) -> Shipment | None: ...

    async def list_all(self) -> list[Shipment]: ...

    async def save(self, shipment: Shipment) -> Shipment: ...


class InMemoryShipmentRepository:
    """Хранит грузы в памяти процесса. Данные пропадают при перезапуске."""

    def __init__(self) -> None:
        self._items: dict[UUID, Shipment] = {}

    async def add(self, shipment: Shipment) -> Shipment:
        self._items[shipment.id] = shipment
        return shipment

    async def get(self, shipment_id: UUID) -> Shipment | None:
        return self._items.get(shipment_id)

    async def list_all(self) -> list[Shipment]:
        return list(self._items.values())

    async def save(self, shipment: Shipment) -> Shipment:
        self._items[shipment.id] = shipment
        return shipment
