import os

import asyncpg
from fastapi import FastAPI, Response, status

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://marketplace:marketplace@localhost:5433/marketplace",
)

app = FastAPI(
    title="Freight Marketplace API",
    version="0.1.0",
)


@app.get("/health", tags=["system"])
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
