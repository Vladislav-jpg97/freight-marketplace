# Урок 1.2 — Repository, Service Layer, Dependency Injection

**Этап:** 1 — Архитектура
**Продолжительность:** 2 часа
**Статус:** Не начат
**Ветка:** `feature/shipments-in-memory`

## 🎯 Цель урока

Написать первый настоящий модуль `shipments` по слоям (Router → Service → Repository), пока **без базы данных**: данные хранятся в памяти. И понять главное: как слои соединяются между собой и почему хранилище можно заменить, не трогая бизнес-правила.

После урока ты сможешь:
- объяснить, что такое паттерн Repository и зачем нужен «контракт» хранилища;
- написать сервис с бизнес-правилом и доменными исключениями;
- объяснить, что такое Dependency Injection и как это делает `Depends` в FastAPI;
- назвать, какие принципы SOLID мы применили и где именно.

## 📚 Что изучим сегодня

1. Повторение: классы, `dataclass`, `Enum`, `async/await`, Pydantic.
2. Как запрос проходит через слои.
3. Repository: контракт и реализация (`Protocol`).
4. Service: бизнес-правила и доменные исключения.
5. Dependency Injection: что это и как работает `Depends`.
6. SOLID на живом коде.

## ⏱️ План на 2 часа

| Блок | Время |
|---|---:|
| Повторение + теория (разделы 0–5) | 40 мин |
| Совместная работа: пишем модуль (шаги 0–8) | 55 мин |
| Практика: добавляем отмену груза | 15 мин |
| Проверка знаний и итоги | 10 мин |

---

## 📖 Теория

### 0. Быстрое повторение

Всё это ты знаешь, но давно не писал. Вспомним то, что встретится в коде сегодня.

**Класс и конструктор.**
```python
class Greeter:
    def __init__(self, name: str) -> None:    # конструктор: вызывается при создании объекта
        self._name = name                     # «_» в начале = «внутреннее, снаружи не трогаем»

    def hello(self) -> str:
        return f"Hello, {self._name}"

g = Greeter("Ivan")        # создали объект
print(g.hello())
```

**`dataclass` — класс «только с данными».** Вместо ручного `__init__` Python генерирует его сам:
```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int = 0            # значение по умолчанию

p = Point(x=5)            # Point(x=5, y=0)
```

**`Enum` / `StrEnum` — набор допустимых значений.** Нужен для статусов, чтобы не писать «магические строки»:
```python
from enum import StrEnum

class Color(StrEnum):
    RED = "red"
    BLUE = "blue"

Color.RED == "red"        # True: StrEnum сравнивается как строка
```

**`async` / `await`.** Функция `async def` — «асинхронная»: пока она ждёт (например, ответа базы), программа может заниматься другими запросами. Вызвать её можно только с `await`:
```python
async def get_user(): ...
user = await get_user()     # внутри другой async-функции
```

**Pydantic.** Класс-схема, который **проверяет данные**: типы и ограничения.
```python
from pydantic import BaseModel, Field

class Item(BaseModel):
    title: str = Field(min_length=3)      # минимум 3 символа
    weight: int = Field(gt=0)             # строго больше нуля

Item(title="ab", weight=5)                # ValidationError: слишком короткое название
```
FastAPI делает это автоматически: если приходит неправильный JSON, клиент получает `422` и не доходит до нашего кода.

---

### 1. Как запрос проходит через слои

Возьмём запрос «опубликовать груз» (`POST /shipments/{id}/publish`):

```mermaid
sequenceDiagram
    participant C as Клиент
    participant R as Router
    participant S as Service
    participant Rep as Repository
    C->>R: POST /shipments/42/publish
    R->>S: publish(42)
    S->>Rep: get(42)
    Rep-->>S: Shipment (draft)
    Note over S: Правило: публиковать можно только draft ✅
    S->>Rep: save(shipment со статусом published)
    Rep-->>S: Shipment
    S-->>R: Shipment
    R-->>C: 200 OK + JSON
```

А если груз уже опубликован:

```mermaid
sequenceDiagram
    participant C as Клиент
    participant R as Router
    participant S as Service
    participant Rep as Repository
    C->>R: POST /shipments/42/publish
    R->>S: publish(42)
    S->>Rep: get(42)
    Rep-->>S: Shipment (published)
    Note over S: Правило нарушено ❌ → ConflictError
    S-->>R: исключение ConflictError
    R-->>C: 409 Conflict
```

Обрати внимание на **кто что знает**: сервис не знает слова «409», он говорит «конфликт» (исключение). Роутер переводит «конфликт» в код 409.

---

### 2. Repository: контракт и реализация

**Паттерн Repository** — прячет за простым интерфейсом то, **как именно** хранятся данные. Для сервиса хранилище выглядит как «коллекция грузов»: добавить, найти, сохранить. А где лежат данные (в памяти, в PostgreSQL, в файле), сервису безразлично.

Аналогия: **розетка**. Прибору всё равно, откуда электричество: из ТЭЦ, солнечных батарей или генератора. У него есть вилка, и в розетке — стандарт. Меняется источник — прибор не меняется.

Здесь «стандарт розетки» — это **контракт**: список методов, которые обязан уметь репозиторий. В Python такой контракт записывают через `Protocol`:

```python
class ShipmentRepository(Protocol):
    async def add(self, shipment: Shipment) -> Shipment: ...
    async def get(self, shipment_id: UUID) -> Shipment | None: ...
    async def list_all(self) -> list[Shipment]: ...
    async def save(self, shipment: Shipment) -> Shipment: ...
```

`...` вместо тела — «здесь только описание, реализации нет».

**Реализации** контракта — обычные классы, которые умеют все эти методы:

| Реализация | Когда |
|---|---|
| `InMemoryShipmentRepository` (словарь в памяти) | Сегодня |
| `SqlAlchemyShipmentRepository` (PostgreSQL) | Урок 3.5 |

> 🧠 **Что такое `Protocol`.** Класс «подходит» под протокол, если у него есть нужные методы с нужными типами. Наследоваться от протокола не нужно: если «ходит как утка и крякает как утка», то это утка (структурная типизация). MyPy проверяет соответствие автоматически.
>
> **Почему не абстрактный класс (`ABC`)?** ABC требует явного наследования. С `Protocol` реализации ничего не знают о контракте, а значит, проще писать тестовые «заглушки» (мы увидим это в шаге 8).

**Зачем начинать с хранилища в памяти?** Чтобы сначала отладить **логику** и API, не отвлекаясь на базу данных. А когда дойдём до SQLAlchemy, заменим только репозиторий. Сервис и роутер не изменятся: это и проверка того, что архитектура работает.

**Почему названия методов `add` / `get` / `list_all` / `save`, а не `insert` / `select`?** Репозиторий выглядит как коллекция объектов, а не как SQL-таблица. Слово `list` мы не берём намеренно: оно совпадает со встроенным типом `list`, и внутри класса это приводит к путанице (аннотация `list[Shipment]` перестаёт означать «список»).

---

### 3. Service: бизнес-правила и доменные исключения

Сервис — место, где живут **правила нашего бизнеса**. Сегодня правило одно:

> Публиковать можно только груз в статусе `draft`.

```python
async def publish(self, shipment_id: UUID) -> Shipment:
    shipment = await self.get(shipment_id)                 # найти (или NotFoundError)
    if shipment.status != ShipmentStatus.DRAFT:            # правило
        raise ConflictError("Only draft shipment can be published")
    shipment.status = ShipmentStatus.PUBLISHED             # изменить
    return await self._repository.save(shipment)           # сохранить
```

Классический порядок: **получить → проверить правило → изменить → сохранить**. Почти любой метод сервиса устроен так.

**Доменные исключения.** Когда правило нарушено, сервис «кричит» исключением, но **своим**, не HTTP-шным:

| Исключение | Значит | В HTTP станет |
|---|---|---|
| `NotFoundError` | Объекта нет | 404 |
| `ConflictError` | Действие противоречит текущему состоянию | 409 |

Они лежат в `app/core/exceptions.py`, потому что нужны всем модулям. Это как раз те «правила бизнеса, не знающие про HTTP», о которых говорили на прошлом уроке.

> ⚠️ **Временное решение.** Сегодня роутер сам перехватывает исключения (`try/except`) и превращает их в `HTTPException`. Это придётся писать в каждом эндпоинте — посмотри, как быстро код начнёт повторяться. На уроке 2.3 мы вынесем это в **один общий обработчик**, и `try/except` из роутеров исчезнут.

---

### 4. Dependency Injection (внедрение зависимостей)

#### Идея

**Зависимость** — то, без чего класс не может работать. Сервису нужен репозиторий.

Есть два способа дать сервису репозиторий.

**Плохо: сервис создаёт зависимость сам.**
```python
class ShipmentService:
    def __init__(self) -> None:
        self._repository = InMemoryShipmentRepository()   # ⛔ жёстко прописали конкретный класс
```

Теперь сервис навсегда привязан к хранилищу в памяти. Хотим PostgreSQL — переписываем сервис. Хотим протестировать без базы — не получится.

**Хорошо: зависимость приходит снаружи.**
```python
class ShipmentService:
    def __init__(self, repository: ShipmentRepository) -> None:   # ✅ принимаем «что-то с контрактом»
        self._repository = repository
```

Сервис не знает и не хочет знать, какое именно хранилище ему дали. Он знает только контракт (`ShipmentRepository`).

Это и есть **Dependency Injection** (DI): не «создай сам», а «возьми то, что тебе передали».

Аналогия: повар получает продукты от кладовщика, а не идёт сам на рынок. Сегодня кладовщик достаёт продукты со склада в подвале, завтра с нового склада — повар ничего не заметит.

#### Кто передаёт зависимости

Кто-то всё же должен собрать цепочку «репозиторий → сервис → роутер». В FastAPI это делает механизм **`Depends`**:

```python
# dependencies.py
def get_shipment_repository() -> ShipmentRepository:
    return _repository                              # отдаём репозиторий

ShipmentRepositoryDep = Annotated[ShipmentRepository, Depends(get_shipment_repository)]

def get_shipment_service(repository: ShipmentRepositoryDep) -> ShipmentService:
    return ShipmentService(repository)              # собираем сервис из репозитория

ShipmentServiceDep = Annotated[ShipmentService, Depends(get_shipment_service)]
```

```python
# router.py
@router.post("/{shipment_id}/publish")
async def publish_shipment(shipment_id: UUID, service: ShipmentServiceDep): ...
```

Как FastAPI это читает: «Эндпоинту нужен `service`. Чтобы его получить, вызову `get_shipment_service`. Ему нужен `repository`, значит, сначала вызову `get_shipment_repository`». Цепочка строится автоматически, при **каждом запросе**.

`Annotated[Тип, Depends(...)]` — современный способ записи (так рекомендует документация FastAPI). Вынос в псевдонимы (`ShipmentRepositoryDep`, `ShipmentServiceDep`) делает сигнатуры короткими. Имена у псевдонимов должны быть разными.

**Главная ловушка: один экземпляр хранилища.** `get_shipment_service` вызывается на каждый запрос и каждый раз создаёт **новый** сервис. Если бы и репозиторий создавался заново на каждый запрос, словарь с грузами каждый раз был бы пустым, и данные «терялись» бы между запросами. Поэтому `_repository` создаётся **один раз при загрузке модуля**, а функция лишь отдаёт его. С PostgreSQL проблемы не будет: данные хранит база, а не объект.

---

### 5. SOLID на живом коде

SOLID — пять принципов проектирования. Не нужно зубрить: достаточно видеть их в коде.

| Принцип | Суть | Где у нас |
|---|---|---|
| **S** — Single Responsibility (единственная ответственность) | У каждого класса одна причина для изменений | Router, Service и Repository делают каждый своё |
| **O** — Open/Closed (открыт для расширения, закрыт для изменений) | Новое поведение добавляем новым кодом, а не правкой старого | Новое хранилище = новый класс; сервис не трогаем |
| **L** — Liskov Substitution (подстановка) | Любую реализацию контракта можно подставить вместо другой | `InMemoryRepository` и будущий `SqlAlchemyRepository` взаимозаменяемы |
| **I** — Interface Segregation (разделение интерфейсов) | Контракт маленький и точный, без лишних методов | В `ShipmentRepository` четыре метода, нужных сервису |
| **D** — Dependency Inversion (инверсия зависимостей) | Верхние слои зависят от **контракта**, а не от конкретного класса | Сервис принимает `ShipmentRepository` (контракт), а не `InMemoryShipmentRepository` |

Важнее всего для нас **S** и **D**: они объясняют, почему вообще есть слои и DI. Остальные три «приходят» автоматически, если эти два соблюдены.

Подробнее и с примерами — в источниках в конце урока.

---

## 🛠️ Совместная работа (55 мин)

### Шаг 0. Подготовка (3 мин)

```powershell
docker compose up -d
git switch main
git pull
git switch -c feature/shipments-in-memory
```

База сегодня нужна только для `/health`. Грузы пока живут в памяти.

---

### Шаг 1. Доменные исключения (3 мин)

📄 **Новый файл: `app/core/exceptions.py`**:

```python
"""Доменные исключения: бизнес-ошибки, не привязанные к HTTP."""


class AppError(Exception):
    """Базовое исключение приложения."""


class NotFoundError(AppError):
    """Запрошенный объект не найден."""


class ConflictError(AppError):
    """Действие противоречит текущему состоянию объекта."""
```

Зачем общий родитель `AppError`? Позже можно будет одной строкой перехватывать «любую нашу бизнес-ошибку» (урок 2.3).

---

### Шаг 2. Сущность Shipment (7 мин)

📄 **Новый файл: `app/modules/shipments/models.py`**:

```python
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
```

**Разбор:**

| Код | Что делает |
|---|---|
| `status: ShipmentStatus = ShipmentStatus.DRAFT` | Новый груз всегда начинается с черновика |
| `field(default_factory=uuid7)` | Для каждого объекта вызывается `uuid7()` и создаётся **новый** id. Если написать просто `id: UUID = uuid7()`, id вычислился бы один раз при определении класса и у всех грузов был бы одинаковый |
| `uuid7` | Идентификатор, упорядоченный по времени (появился в Python 3.14). Мы выбрали UUID v7 в схеме БД |
| `datetime.now(UTC)` | Время всегда в UTC, без путаницы с часовыми поясами |
| Поля без значения идут **раньше** полей со значением | Правило `dataclass`: иначе будет ошибка |

Статусов пока три. `assigned` и `completed` добавим, когда появятся отклики и заказы.

---

### Шаг 3. Схемы Pydantic (7 мин)

📄 **Файл: `app/modules/shipments/schemas.py`** (там сейчас только докстринг). Замени всё его содержимое на этот код:

```python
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
```

**Почему две схемы, а не одна?**

| | `ShipmentCreate` (вход) | `ShipmentRead` (выход) |
|---|---|---|
| `id`, `created_at`, `status`, `sender_id` | ❌ Клиент **не должен** их присылать: их определяет сервер | ✅ Есть |
| Ограничения (`min_length`, `gt=0`) | ✅ Проверяем то, что присылает клиент | Не нужны: данные уже наши |

Если бы схема была одна, клиент мог бы прислать `"status": "published"` или чужой `sender_id` и обойти правила. Это уязвимость «mass assignment», она есть в списке OWASP, и разбирать её будем на этапе 8.

`from_attributes=True` позволяет Pydantic прочитать данные **из обычного объекта** (нашего `dataclass`), а не только из словаря.

`le=40_000` — максимум 40 тонн, разумный потолок для одной фуры. Нижнее подчёркивание в числе (`40_000`) Python игнорирует, оно нужно для читаемости.

---

### Шаг 4. Репозиторий: контракт и реализация в памяти (7 мин)

📄 **Файл: `app/modules/shipments/repository.py`** (не `schemas.py`!). Замени всё его содержимое на этот код:

```python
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
```

**Разбор:**

- `dict[UUID, Shipment]` — словарь «id → груз». Это наша «таблица».
- `get` возвращает `Shipment | None`: «груз или ничего». Решать, что делать при `None`, будет **сервис**: репозиторий не знает, ошибка это или нормально. Для него это просто «не нашёл».
- `add` и `save` в памяти выглядят одинаково. В SQL они будут разные: `INSERT` и `UPDATE`. Поэтому в контракте они раздельные уже сейчас.
- Методы `async`, хотя в памяти ничего не ждём. Ради контракта: с базой данных они **будут** ждать, а сервис не должен узнать о замене.

---

### Шаг 5. Сервис (8 мин)

📄 **Файл: `app/modules/shipments/service.py`**. Замени всё его содержимое на этот код:

```python
"""Бизнес-правила модуля shipments: статусы, права, проверки. Не знает про HTTP."""

from uuid import UUID

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.shipments.models import Shipment, ShipmentStatus
from app.modules.shipments.repository import ShipmentRepository
from app.modules.shipments.schemas import ShipmentCreate


class ShipmentService:
    def __init__(self, repository: ShipmentRepository) -> None:
        self._repository = repository

    async def create(self, sender_id: UUID, data: ShipmentCreate) -> Shipment:
        shipment = Shipment(sender_id=sender_id, **data.model_dump())
        return await self._repository.add(shipment)

    async def get(self, shipment_id: UUID) -> Shipment:
        shipment = await self._repository.get(shipment_id)
        if shipment is None:
            raise NotFoundError("Shipment not found")
        return shipment

    async def list_all(self) -> list[Shipment]:
        return await self._repository.list_all()

    async def publish(self, shipment_id: UUID) -> Shipment:
        shipment = await self.get(shipment_id)
        if shipment.status != ShipmentStatus.DRAFT:
            raise ConflictError("Only draft shipment can be published")
        shipment.status = ShipmentStatus.PUBLISHED
        return await self._repository.save(shipment)
```

**Разбор:**

- **`__init__(self, repository: ShipmentRepository)`** — это и есть внедрение зависимости. Тип параметра — **контракт**, не конкретный класс.
- **`Shipment(sender_id=sender_id, **data.model_dump())`**: `model_dump()` превращает Pydantic-объект в словарь `{"title": ..., "weight_kg": ...}`, а `**` раскрывает словарь в именованные аргументы. Это то же самое, что `Shipment(sender_id=..., title=..., weight_kg=...)`, только короче.
- Откуда берётся `sender_id`? Не из тела запроса (клиент мог бы подставить чужой), а передаётся отдельным параметром: его определит сервер (по токену, в этапе 4).
- **`publish` вызывает `self.get(...)`**, а не `self._repository.get(...)`: так «не найден» обрабатывается в одном месте и не дублируется.
- Нигде нет слов `HTTP`, `status_code`, `Request`. Сервис можно вызвать откуда угодно.

---

### Шаг 6. Зависимости и роутер (10 мин)

**6.1.** 📄 **Новый файл: `app/modules/shipments/dependencies.py`**:

```python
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
```

> ⚠️ **У каждого алиаса своё имя.** Если назвать оба `ShipmentServiceDep`, `mypy` выдаст ошибку повторного определения. Хуже того, в Python 3.14 аннотации вычисляются лениво: FastAPI увидит второй вариант, и `get_shipment_service` окажется зависимым от самого себя. `ShipmentRepositoryDep` даёт репозиторий, `ShipmentServiceDep` даёт сервис.

> 💡 **Это единственное место во всём модуле, которое знает, что мы используем `InMemoryShipmentRepository`.** Чтобы перейти на PostgreSQL, на уроке 3.5 мы поменяем несколько строк здесь, и всё остальное не заметит подмены.

**6.2.** 📄 **Файл: `app/modules/shipments/router.py`** (замени всё содержимое):

```python
"""HTTP-слой модуля shipments: маршруты, коды ответов. Бизнес-логики и SQL здесь нет."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.shipments.dependencies import ShipmentServiceDep
from app.modules.shipments.models import Shipment
from app.modules.shipments.schemas import ShipmentCreate, ShipmentRead

router = APIRouter(prefix="/shipments", tags=["shipments"])

# ⚠️ Заглушка: настоящего пользователя будем брать из токена (этап 4).
CURRENT_SENDER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.post("", response_model=ShipmentRead, status_code=status.HTTP_201_CREATED)
async def create_shipment(
    data: ShipmentCreate, service: ShipmentServiceDep
) -> Shipment:
    return await service.create(CURRENT_SENDER_ID, data)


@router.get("", response_model=list[ShipmentRead])
async def list_shipments(service: ShipmentServiceDep) -> list[Shipment]:
    return await service.list_all()


@router.get("/{shipment_id}", response_model=ShipmentRead)
async def get_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.get(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.post("/{shipment_id}/publish", response_model=ShipmentRead)
async def publish_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.publish(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error
```

**Разбор:**

| Код | Зачем |
|---|---|
| `APIRouter(prefix="/shipments", ...)` | Все маршруты модуля начинаются с `/shipments`. Пути в декораторах короче: `""` вместо `"/shipments"` |
| `response_model=ShipmentRead` | FastAPI отфильтрует ответ по схеме (лишние поля не утекут) и опишет его в Swagger |
| `-> Shipment` (а не `ShipmentRead`) | Функция честно возвращает `Shipment` из сервиса. В `ShipmentRead` его превращает FastAPI |
| `status_code=201` | Создание ресурса → `201 Created` |
| `from error` | Сохраняет цепочку исключений для отладки. Ruff потребует его сам (правило B904) |
| `CURRENT_SENDER_ID` | Заглушка. После этапа 4 будет `Depends(get_current_user)` |

**Посмотри на повторение:** блоки `try/except NotFoundError` написаны дважды. После 5 эндпоинтов их будет 15. Это сигнал, что нужен общий обработчик: урок 2.3.

**6.3.** 📄 **Файл: `app/main.py`** (замени всё содержимое), подключаем роутер:

```python
from fastapi import FastAPI

from app.modules.shipments.router import router as shipments_router
from app.modules.system.router import router as system_router

app = FastAPI(
    title="Freight Marketplace API",
    version="0.1.0",
)

app.include_router(system_router)
app.include_router(shipments_router)
```

---

### Шаг 7. Запуск и проверка (7 мин)

Сначала проверки кода:

```powershell
poetry run ruff format .
poetry run ruff check .
poetry run mypy app
```

Запусти сервер:

```powershell
poetry run fastapi dev app/main.py
```

Открой http://127.0.0.1:8000/docs. Теперь там две группы: `system` и `shipments`. Пройди сценарий прямо в Swagger (**Try it out** → **Execute**):

| # | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `POST /shipments` с телом ниже | `201`, `"status": "draft"`, скопируй `id` |
| 2 | `POST /shipments` с `"weight_kg": 0` | `422` — Pydantic отклонил |
| 3 | `GET /shipments/{id}` с твоим id | `200` |
| 4 | `GET /shipments/{id}` с выдуманным id (например, заменить последнюю цифру) | `404` |
| 5 | `POST /shipments/{id}/publish` | `200`, `"status": "published"` |
| 6 | Тот же запрос ещё раз | `409` — правило сработало |
| 7 | `GET /shipments` | Список из одного груза |

Тело для шага 1:
```json
{
  "title": "Перевозка мебели",
  "weight_kg": 500,
  "origin_city": "Ташкент",
  "destination_city": "Самарканд"
}
```

**Обязательно проверь:** остановись (`Ctrl+C`), запусти заново и сделай `GET /shipments`. Список **пустой**. Данные хранились в памяти процесса и исчезли. Это ожидаемое поведение, и именно поэтому нам нужна база данных.

---

### Шаг 8. Зачем всё это: проверяем сервис без FastAPI и без базы (5 мин)

Покажем, что даёт DI. Создай **временный** файл `app/demo_service.py`:

```python
import asyncio
from uuid import UUID, uuid4

from app.core.exceptions import ConflictError
from app.modules.shipments.models import Shipment
from app.modules.shipments.schemas import ShipmentCreate
from app.modules.shipments.service import ShipmentService


class FakeRepository:
    """Поддельное хранилище: нигде не нужно подключаться."""

    def __init__(self) -> None:
        self.items: dict[UUID, Shipment] = {}

    async def add(self, shipment: Shipment) -> Shipment:
        self.items[shipment.id] = shipment
        return shipment

    async def get(self, shipment_id: UUID) -> Shipment | None:
        return self.items.get(shipment_id)

    async def list_all(self) -> list[Shipment]:
        return list(self.items.values())

    async def save(self, shipment: Shipment) -> Shipment:
        return shipment


async def main() -> None:
    service = ShipmentService(FakeRepository())
    data = ShipmentCreate(
        title="Мебель",
        weight_kg=500,
        origin_city="Ташкент",
        destination_city="Самарканд",
    )
    shipment = await service.create(uuid4(), data)
    await service.publish(shipment.id)
    try:
        await service.publish(shipment.id)
    except ConflictError as error:
        print("Правило сработало:", error)


asyncio.run(main())
```

Запусти:

```powershell
poetry run python -m app.demo_service
```

Вывод: `Правило сработало: Only draft shipment can be published`.

**Что здесь произошло.** Мы проверили бизнес-правило **без** HTTP, без Swagger, без базы данных и без запуска сервера. Мы дали сервису `FakeRepository`, а он этого даже не заметил: у «фальшивки» те же методы, что в контракте. Именно так на уроке 3.7 мы будем писать быстрые тесты.

Прогони `poetry run mypy app`: MyPy подтвердит, что `FakeRepository` подходит под контракт `ShipmentRepository`, хотя нигде не написано, что он от него наследуется (`Protocol` в действии).

**После проверки удали `app/demo_service.py`:** это был учебный файл, в репозиторий он не идёт.

---

## 🧑‍💻 Практика: добавь отмену груза (15 мин)

Теперь самостоятельно. Задача — повторить весь путь «правило → сервис → роутер» ещё раз.

**Задание.** Реализуй `POST /shipments/{shipment_id}/cancel`.

**Правила:**
- груз в статусе `draft` или `published` можно отменить → статус `cancelled`, ответ `200`;
- груз в любом другом статусе (например, уже `cancelled`) → `409 Conflict`;
- груз не найден → `404`.

**Где что менять:**
1. `service.py`: новый метод `cancel`. Построй по образцу `publish`: получить → проверить → изменить → сохранить.
2. `router.py`: новый эндпоинт. Скопируй `publish_shipment` и поменяй под отмену.
3. **Репозиторий и схемы трогать не нужно.** Если ты это сделал, остановись и подумай, почему это не требуется.

**Проверь в Swagger:** создай груз → `cancel` (200) → `cancel` ещё раз (409) → `publish` отменённого (409).

<details>
<summary>💡 Подсказка</summary>

Условие в сервисе можно записать как «статус **не входит** в допустимый набор»: `if shipment.status not in {ShipmentStatus.DRAFT, ShipmentStatus.PUBLISHED}:`. Так при появлении новых статусов (`assigned`, `completed`) отмена автоматически останется запрещённой для них.

</details>

<details>
<summary>✅ Решение (смотри после своей попытки)</summary>

**`service.py`**, добавь метод в класс `ShipmentService`:
```python
    async def cancel(self, shipment_id: UUID) -> Shipment:
        shipment = await self.get(shipment_id)
        if shipment.status not in {ShipmentStatus.DRAFT, ShipmentStatus.PUBLISHED}:
            raise ConflictError("Only draft or published shipment can be cancelled")
        shipment.status = ShipmentStatus.CANCELLED
        return await self._repository.save(shipment)
```

**`router.py`**, добавь в конец:
```python
@router.post("/{shipment_id}/cancel", response_model=ShipmentRead)
async def cancel_shipment(shipment_id: UUID, service: ShipmentServiceDep) -> Shipment:
    try:
        return await service.cancel(shipment_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error
```

Заметь: репозиторий не менялся совсем: он умеет `get` и `save`, и этого хватает любому правилу. Тот же `try/except` теперь в **третьем** эндпоинте. Скоро избавимся.

</details>

---

## 📦 Коммиты и Pull Request (в конце урока)

Проверки:
```powershell
poetry run ruff format .
poetry run ruff check .
poetry run mypy app
```

Коммиты (формат `тип: описание`, **без пробела** перед двоеточием):
```powershell
git add app/
git commit -m "feat: add shipments module with in-memory repository"

git add docs/
git commit -m "docs: add lesson 1.2"

git push -u origin feature/shipments-in-memory
```

Если ты сделал практику отдельно, лучше выделить её в свой коммит: `feat: add shipment cancellation`.

**Pull Request:** на GitHub → **Compare & pull request**:
- **Title:** `feat: shipments module with in-memory repository`
- **Description:**
  ```text
  - add Shipment entity, schemas, repository (Protocol + in-memory), service, router
  - business rules: publish draft, cancel draft/published
  - domain exceptions in core

  How to test: poetry run fastapi dev app/main.py → /docs → shipments
  ```
- **Files changed** → прочитай → **Squash and merge** → **Delete branch**.

```powershell
git switch main
git pull
git branch -D feature/shipments-in-memory
```

---

## 🏛️ Архитектурные решения урока

| Решение | Варианты | Выбор | Почему | Минус |
|---|---|---|---|---|
| Контракт репозитория | Абстрактный класс (`ABC`) / `Protocol` | `Protocol` | Реализации не обязаны наследоваться, проще тестовые заглушки | Контракт нигде не «прописан» в наследовании, нужно доверять MyPy |
| Начальное хранилище | Сразу PostgreSQL / в памяти | В памяти | Отлаживаем логику и API без базы; потом меняем только репозиторий | Данные пропадают при перезапуске |
| Сущность | SQLAlchemy-модель сразу / `dataclass` | `dataclass` | Не тянем БД в урок про архитектуру | Придётся заменить (но поля те же) |
| Ошибки сервиса | `HTTPException` / доменные исключения | Доменные исключения | Сервис не зависит от HTTP, его можно вызвать из Celery и тестов | Нужно переводить в HTTP (урок 2.3) |
| Схемы | Одна на всё / отдельные на вход и выход | Отдельные | Клиент не может подставить `id`, `status`, `sender_id` | Чуть больше кода |
| Сборка зависимостей | Вручную / `Depends` | `Depends` | Встроено в FastAPI, цепочки собираются сами, легко подменять в тестах | Нужно понять, как работает |

---

## ✅ Результаты урока

- [ ] Модуль `shipments` работает: create, list, get, publish, cancel.
- [ ] Публикация и отмена подчиняются бизнес-правилам (`409` при нарушении).
- [ ] Могу объяснить, что такое Repository, Service и DI своими словами.
- [ ] `FakeRepository` подошёл под контракт без изменения сервиса.
- [ ] Ruff и MyPy проходят без ошибок.
- [ ] Ветка слита через Pull Request.

## 🧠 Проверка знаний

**1. Зачем сервис принимает `ShipmentRepository` (контракт), а не `InMemoryShipmentRepository`?**
<details><summary>Ответ</summary>
Чтобы сервис не зависел от конкретного хранилища. Когда появится PostgreSQL, мы подставим другой репозиторий, а сервис менять не придётся. Это принцип инверсии зависимостей (D из SOLID). Ещё в тестах можно подставить поддельный репозиторий.
</details>

**2. Почему `_repository` в `dependencies.py` создаётся один раз при загрузке модуля, а не внутри `get_shipment_repository()`?**
<details><summary>Ответ</summary>
Функция вызывается на каждый запрос. Если бы хранилище создавалось внутри неё, на каждый запрос появлялся бы новый пустой словарь, и данные терялись бы между запросами. С PostgreSQL это не проблема: данные хранит база, а не объект.
</details>

**3. Почему сервис бросает `ConflictError`, а не `HTTPException(409)`?**
<details><summary>Ответ</summary>
Сервис выражает правила бизнеса и не должен знать про HTTP: тогда его можно вызвать из фоновой задачи Celery или из теста. Код 409 назначает верхний слой (роутер, позже общий обработчик ошибок).
</details>

**4. Почему две схемы, `ShipmentCreate` и `ShipmentRead`?**
<details><summary>Ответ</summary>
Поля `id`, `status`, `sender_id`, `created_at` определяет сервер, клиент не должен их присылать. Если бы схема была одна, он мог бы подставить `"status": "published"` и обойти бизнес-правило (уязвимость mass assignment).
</details>

**5. Что в коде повторяется и что с этим сделаем?**
<details><summary>Ответ</summary>
Блоки `try/except NotFoundError / ConflictError` в каждом эндпоинте. В уроке 2.3 заменим их одним общим обработчиком исключений, и роутеры станут короче.
</details>

## ➡️ Следующий урок

**Урок 1.3 — Проектирование REST API.**
Подумаем над API до написания кода: как называть ресурсы, какие методы и коды ответов использовать, как возвращать ошибки, как делать пагинацию и версионирование (`/api/v1`). Результат урока — документ `docs/architecture/api-design.md` со списком всех эндпоинтов MVP.

> 📚 **Источники**
>
> 🇷🇺 На русском:
> - FastAPI — «Классы как зависимости» (как работает `Depends`): https://fastapi.tiangolo.com/ru/tutorial/dependencies/classes-as-dependencies
> - FastAPI — «Тестирование зависимостей с переопределениями» (как подменять зависимости, пригодится в уроке 3.7): https://fastapi.tiangolo.com/ru/advanced/testing-dependencies/
> - Документация Python — `typing` (раздел про `Protocol`): https://docs.python.org/ru/3/library/typing.html
> - Tproger — «Принципы SOLID в Python на примерах» (2023): https://tproger.ru/articles/principy-solid-python
>
> 🇬🇧 Только на английском (перевода нет):
> - Martin Fowler — Repository: https://martinfowler.com/eaaCatalog/repository.html
> - Pydantic — Models: https://docs.pydantic.dev/latest/concepts/models/
