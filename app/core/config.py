"""Настройки приложения.
⚠️ Временно: в уроке 2.1 заменим на pydantic-settings и чтение из .env.
"""

import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://marketplace:marketplace@localhost:5433/marketplace"
)
