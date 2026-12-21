"""Сущность Shipment (груз) и её статусы.

⚠️ Временно обычный dataclass. На этапе 3 заменим на SQLAlchemy-модель
с теми же полями, поэтому сервис менять не придётся.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid7


class ShipmentStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


@dataclass
class Shipment:
    sender_id: UUID
    title: str
    weight_kg: int
    origin_city: str
    destination_city: str
    description: str | None = None
    status: ShipmentStatus = ShipmentStatus.DRAFT
    id: UUID = field(default_factory=uuid7)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
