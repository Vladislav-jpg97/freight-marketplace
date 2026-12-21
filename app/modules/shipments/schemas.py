"""Pydantic-схемы модуля shipments: контракт API (что принимаем и что отдаём)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.shipments.models import ShipmentStatus


class ShipmentCreate(BaseModel):
    """Данные, которые отправитель присылает при создании груза."""

    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    weight_kg: int = Field(gt=0, le=40_000)
    origin_city: str = Field(min_length=2, max_length=100)
    destination_city: str = Field(min_length=2, max_length=100)


class ShipmentRead(BaseModel):
    """Груз в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sender_id: UUID
    title: str
    description: str | None
    weight_kg: int
    origin_city: str
    destination_city: str
    status: ShipmentStatus
    created_at: datetime
