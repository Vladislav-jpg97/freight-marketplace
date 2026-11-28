# 🚀 Запуск проекта локально

## Требования

| Инструмент | Версия | Проверка |
|---|---|---|
| Python | 3.14.x | `py -3.14 --version` (Windows) / `python3.14 --version` |
| Poetry | 2.x | `poetry --version` |
| Docker Desktop | любая актуальная | `docker compose version` |
| Git | любая | `git --version` |

## Первый запуск

```bash
# 1. Клонировать репозиторий
git clone https://github.com/Vladislav-jpg97/freight-marketplace.git
cd freight-marketplace

# 2. Окружение Python внутри проекта
poetry config virtualenvs.in-project true
poetry env use 3.14          # или полный путь к python.exe 3.14
poetry install

# 3. Переменные окружения
cp .env.example .env         # Windows PowerShell: Copy-Item .env.example .env

# 4. База данных
docker compose up -d
docker compose ps            # дождаться статуса (healthy)

# 5. Приложение
poetry run fastapi dev app/main.py
```

## Проверка

| Адрес | Что должно быть |
|---|---|
| http://127.0.0.1:8000/health | `{"status": "ok", "database": "ok"}` |
| http://127.0.0.1:8000/docs | Swagger UI |

## Ежедневная работа

```bash
docker compose up -d                   # поднять базу (если остановлена)
poetry run fastapi dev app/main.py     # запустить приложение

# перед коммитом
poetry run ruff check .
poetry run ruff format .
poetry run mypy app
```

## Подключение к базе

| Параметр | Значение |
|---|---|
| Host | `localhost` |
| Port | `5433` |
| Database / User / Password | из `.env` (по умолчанию `marketplace`) |

Консоль внутри контейнера:

```bash
docker compose exec db psql -U marketplace -d marketplace
```

Проблемы — см. [troubleshooting.md](troubleshooting.md).
