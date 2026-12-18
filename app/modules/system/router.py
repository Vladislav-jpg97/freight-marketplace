"""Служебные эндпоинты: проверка состояния приложения."""

import asyncpg
from fastapi import APIRouter, Response, status

from app.core.config import DATABASE_URL

router = APIRouter(
    tags=["system"],
    prefix="/system",
)


@router.get("/health")
async def health(response: Response) -> dict[str, str]:
    """Проверяет, что приложение работает и база данных доступна."""
    try:
        connection = await asyncpg.connect(DATABASE_URL, timeout=3)
        try:
            await connection.fetchval("SELECT 1")
        finally:
            await connection.close()
    except OSError, TimeoutError, asyncpg.PostgresError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "error", "database": "unavailable"}

    return {"status": "ok", "database": "ok"}
