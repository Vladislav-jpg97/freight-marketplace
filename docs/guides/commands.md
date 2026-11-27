# ⌨️ Шпаргалка команд

> Пополняется с каждым уроком.

## Poetry

| Команда | Что делает |
|---|---|
| `poetry --version` | Версия Poetry |
| `poetry config virtualenvs.in-project true` | Создавать `.venv` в папке проекта (один раз) |
| `poetry env use 3.14` | Создать окружение проекта на Python 3.14 |
| `poetry env info` | Где лежит окружение и какой в нём Python |
| `poetry add <пакет>` | Добавить зависимость проекта |
| `poetry add --group dev <пакет>` | Добавить зависимость только для разработки |
| `poetry remove <пакет>` | Удалить зависимость |
| `poetry install` | Установить всё строго по `poetry.lock` |
| `poetry install --without dev` | Установить без dev-зависимостей (для сервера) |
| `poetry run <команда>` | Запустить команду внутри окружения проекта |
| `poetry show --tree` | Дерево зависимостей |
| `poetry check` | Проверить корректность `pyproject.toml` |

## Проверки кода

| Команда | Что делает |
|---|---|
| `poetry run ruff check .` | Линтер: найти проблемы |
| `poetry run ruff check . --fix` | Исправить то, что можно исправить автоматически |
| `poetry run ruff format .` | Отформатировать код |
| `poetry run ruff format --check .` | Только проверить форматирование |
| `poetry run mypy app` | Проверить типы |

## Git

| Команда | Что делает |
|---|---|
| `git status` | Что изменилось |
| `git add <файлы>` | Добавить файлы в следующий коммит |
| `git commit -m "type: message"` | Создать коммит |
| `git log --oneline` | Короткая история коммитов |
| `git diff` | Посмотреть изменения, ещё не добавленные в staging |
| `git push` | Отправить коммиты на GitHub |
| `git pull` | Забрать изменения с GitHub |
