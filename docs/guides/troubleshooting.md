# 🧯 Частые проблемы

## Poetry

### `poetry env info -p` → «Exited with 1», PyCharm не видит окружение
**Причина:** окружения нет или оно создано вне проекта (`virtualenvs.in-project = false`).
**Решение:**
```powershell
poetry config virtualenvs.in-project true
poetry env use C:\Users\<USER>\AppData\Local\Programs\Python\Python314\python.exe
poetry install
poetry env info -p        # должно указывать на <проект>\.venv
```
В PyCharm: **Add Interpreter → Select existing → Type: Python** → `.venv\Scripts\python.exe`.

### В окружении не та версия Python (например, 3.15)
**Причина:** установлено несколько версий, Poetry взял другую.
**Решение:** `poetry run python --version` → если не 3.14:
```powershell
Remove-Item -Recurse -Force .venv
poetry env use <путь к python 3.14>
poetry install
```

## Docker

### `docker: command not found` / `error during connect`
Docker Desktop не запущен. Запусти его и дождись, пока иконка кита в трее перестанет анимироваться.

### `port is already allocated` / `Bind for 0.0.0.0:5433 failed`
Порт занят другим процессом. Поменяй левую часть в `compose.yaml` (`"5434:5432"`) и порт в `DATABASE_URL`.

### Контейнер `db` постоянно перезапускается
Смотри логи: `docker compose logs db`.
- Если про `/var/lib/postgresql/data` — volume подключён по старому пути. Для PostgreSQL 18 нужен `/var/lib/postgresql`.

### `/health` → 503, хотя база запущена; в логах `password authentication failed`
Пароль в `.env` поменяли **после** создания базы — PostgreSQL применяет `POSTGRES_PASSWORD` только при первом запуске.
**Локально (данные удалятся!):**
```powershell
docker compose down -v
docker compose up -d
```

## Ruff / MyPy

### `ruff format --check` ругается на файлы в `docs/`
Ruff проверяет примеры кода в Markdown. Исключи документацию в `pyproject.toml`:
```toml
[tool.ruff]
extend-exclude = ["docs"]
```

### MyPy: `Skipping analyzing "asyncpg": missing library stubs or py.typed marker`
Библиотека не поставляет типы. Точечное исключение в `pyproject.toml`:
```toml
[[tool.mypy.overrides]]
module = ["asyncpg", "asyncpg.*"]
ignore_missing_imports = true
```

### Ruff убрал скобки в `except (A, B):`
Это не ошибка: в Python 3.14 разрешено `except A, B:` (PEP 758). Ruff использует новый синтаксис, т.к. `requires-python = ">=3.14"`.
