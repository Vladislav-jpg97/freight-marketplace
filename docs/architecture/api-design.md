# 🌐 Проектирование REST API — версия v1

> Документ описывает **договор** между сервером и клиентами (сайт, мобильное приложение, Swagger): какие адреса есть, кто может ими пользоваться и что возвращается. Код пишется **по этому документу**, а не наоборот.
>
> Статус: черновик урока 1.3. Если код и документ расходятся, сначала обсуждаем и правим документ.

---

## 1. Общие соглашения

| Тема | Решение |
|---|---|
| Базовый путь | `/api/v1`. Служебные эндпоинты (`/system/health`) живут **без** версии |
| Формат | JSON, кодировка UTF-8 |
| Имена ресурсов | Существительные во множественном числе: `/shipments`, `/orders`. Глаголов в адресах CRUD нет |
| Вложенность | Не глубже `коллекция/элемент/коллекция`: `/shipments/{id}/applications` |
| Имена полей | `snake_case` |
| Идентификаторы | UUID (v7), строкой |
| Время | ISO 8601 в UTC с буквой `Z`: `2026-12-21T12:00:00Z` |
| Деньги | Строка с точкой: `"1500.00"`, рядом `currency` (ISO 4217, например `UZS`, `USD`). Не `float` |
| Создание | `POST`, ответ `201` и созданный ресурс в теле (заголовок `Location` не добавляем) |
| Полное замещение | `PUT`: клиент присылает ресурс целиком. Используем только там, где ресурс один на пользователя (`PUT /drivers/me`) |
| Частичное изменение | `PATCH`: меняются только присланные поля |
| Действие над ресурсом | `POST /{ресурс}/{id}/{действие}`: `publish`, `cancel`, `withdraw`. Ответ `200` и обновлённый ресурс |
| Удаление | Физического `DELETE` нет, всё делается статусами. Исключение: `DELETE /vehicles/{id}` (скрывает машину, `is_active = false`) |
| Аутентификация | Заголовок `Authorization: Bearer <access_token>` |
| Маршруты «мои» | `me` — профиль текущего пользователя (`/users/me`, `/drivers/me`). `my` — «мои» в списке (`/shipments/my`) |

> ⚠️ **Порядок маршрутов важен.** `/drivers/me` и `/shipments/my` нужно объявлять **раньше**, чем `/drivers/{driver_id}` и `/shipments/{shipment_id}`. Иначе слово `me` попадёт в параметр `{driver_id}` и вернётся `422`.

---

## 2. Коды ответов

| Код | Когда | Пример |
|:---:|---|---|
| `200 OK` | Успешное чтение, изменение или действие | `GET /shipments/{id}`, `POST /shipments/{id}/publish` |
| `201 Created` | Создан новый ресурс | `POST /shipments` |
| `204 No Content` | Успех, тела нет | `POST /auth/logout`, `DELETE /vehicles/{id}` |
| `401 Unauthorized` | Нет токена, он просрочен или неверный. «Кто ты?» | Запрос без заголовка `Authorization` |
| `403 Forbidden` | Токен хороший, но **роли не хватает** или пользователь заблокирован. «Тебе сюда нельзя» | Водитель вызывает `POST /shipments` |
| `404 Not Found` | Ресурса нет **или он чужой**. О существовании чужого не сообщаем | Водитель читает чужой отклик |
| `409 Conflict` | Запрос правильный, но не подходит текущему **состоянию** | Публикация груза, который уже опубликован; повторный отклик |
| `422 Unprocessable Content` | Данные не прошли проверку (формат, диапазон, обязательные поля). Это поведение FastAPI/Pydantic по умолчанию | `weight_kg = -5`, `limit = 500` |
| `5xx` | Ошибка сервера. В теле нет внутренних подробностей | `503` у `/system/health`, если нет базы |

Код `400` мы **сознательно не используем**: ошибки в данных запроса FastAPI уже отдаёт как `422`, и второй код «про то же самое» только запутает.

**Какой код выбрать, если сомневаешься:**

```
Нет токена или он плохой?                  → 401
Токен есть, но роль не подходит?           → 403
Ресурс не существует или принадлежит другому? → 404
Данные кривые (тип, диапазон)?             → 422
Данные нормальные, но статус не позволяет? → 409
```

---

## 3. Формат ошибок

Все ошибки (кроме `422`, см. ниже) выглядят одинаково. За основу взят стандарт **RFC 9457 «Problem Details for HTTP APIs»**, заголовок `Content-Type: application/problem+json`.

```json
{
  "title": "Conflict",
  "status": 409,
  "detail": "Опубликовать можно только черновик, а сейчас груз в статусе published.",
  "code": "invalid_status_transition"
}
```

| Поле | Зачем |
|---|---|
| `title` | Короткое название кода по-английски (`Conflict`, `Not Found`) |
| `status` | Тот же HTTP-код, что и в ответе: удобно, если тело сохранили отдельно от ответа |
| `detail` | Человеческое объяснение. Может меняться, **клиент по нему не ветвится** |
| `code` | Стабильное машинное имя ошибки (`snake_case`). Клиент проверяет именно его |
| `type` | В стандарте необязательное поле. Нет — значит `about:blank`. Мы его не заполняем |

**Ошибка валидации (`422`)** получает дополнительное поле `errors` — список проблемных полей:

```json
{
  "title": "Unprocessable Content",
  "status": 422,
  "detail": "Запрос не прошёл проверку.",
  "code": "validation_error",
  "errors": [
    {"field": "weight_kg", "message": "Должно быть больше 0"}
  ]
}
```

**Каталог кодов ошибок (`code`) для MVP** (пополняется по мере работы):

| `code` | HTTP | Значение |
|---|:---:|---|
| `validation_error` | 422 | Данные запроса не прошли проверку |
| `not_authenticated` | 401 | Нет токена |
| `invalid_token` | 401 | Токен просрочен или подделан |
| `invalid_credentials` | 401 | Неверный email или пароль |
| `forbidden` | 403 | Роль не подходит |
| `user_blocked` | 403 | Пользователь заблокирован |
| `<ресурс>_not_found` | 404 | `shipment_not_found`, `application_not_found`, `order_not_found`, `vehicle_not_found`, `driver_profile_not_found` |
| `invalid_status_transition` | 409 | Из текущего статуса нельзя сделать это действие |
| `shipment_not_editable` | 409 | Груз можно менять только в статусе `draft` |
| `shipment_not_published` | 409 | Откликнуться можно только на опубликованный груз |
| `already_applied` | 409 | Отклик этого водителя на этот груз уже есть |
| `driver_profile_required` | 409 | Сначала нужно заполнить профиль водителя |
| `email_already_registered` | 409 | Email занят |
| `plate_already_registered` | 409 | Номер машины уже есть в системе |
| `order_not_completed` | 409 | Отзыв можно оставить только после `completed` |
| `review_already_exists` | 409 | На этот заказ отзыв уже оставлен |

> 🔗 **Связь с кодом урока 1.2.** `NotFoundError` превратится в `404`, `ConflictError` в `409`. Поле `code` и единый ответ добавим в уроке 2.3 (обработка ошибок), там же уберём `try/except` из роутеров.

---

## 4. Списки: пагинация, фильтры, сортировка

**Пагинация** — параметры `limit` и `offset`:

| Параметр | По умолчанию | Ограничение |
|---|:---:|---|
| `limit` | `20` | от 1 до 100; больше → `422` |
| `offset` | `0` | не меньше 0 |

Любой список возвращается в «конверте»:

```json
{
  "items": [ {"id": "…", "title": "…"} ],
  "total": 125,
  "limit": 20,
  "offset": 40
}
```

**Сортировка:** параметр `sort`. Имя поля — по возрастанию, с минусом (`-created_at`) — по убыванию. Допустимы только поля из белого списка конкретного эндпоинта, иначе `422`. По умолчанию — `-created_at` (новые сверху).

**Фильтры** — обычные query-параметры, названия совпадают с полями ресурса. Все необязательные, сочетаются через «И».

---

## 5. Эндпоинты

Пути в таблицах указаны **относительно `/api/v1`** (кроме `system`).

**Условные обозначения.** Роли: `public` — без токена; `any` — любой вошедший; `sender`, `driver`, `admin`; «(свой)» — только владелец ресурса. Колонка «Ошибки» не повторяет общие: у каждого не-`public` эндпоинта возможны `401` и `403`.

### 5.1 Модуль `system`

| Метод и путь | Что делает | Кто | Успех | Ошибки |
|---|---|---|:---:|---|
| `GET /system/health` | Приложение живо, база доступна | public | 200 | 503 |

### 5.2 Модуль `auth`

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `POST /auth/register` | Регистрация. В теле `email`, `password`, `full_name`, `phone`, `role` (`sender` или `driver`) | public | 201 | 409 `email_already_registered`, 422 | S1, D1 |
| `POST /auth/login` | Вход, в ответе пара токенов `access_token` + `refresh_token` | public | 200 | 401 `invalid_credentials`, 403 `user_blocked`, 422 | S1, D1 |
| `POST /auth/refresh` | Обмен refresh-токена на новую пару | public | 200 | 401 `invalid_token`, 422 | S1, D1 |
| `POST /auth/logout` | Отзыв refresh-токена | any | 204 | 422 | S1, D1 |

> Роль `admin` через API **не создаётся**: первого администратора заводим скриптом (этап 4).

### 5.3 Модуль `users`

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `GET /users/me` | Мой профиль | any | 200 | — | S1, D1 |
| `PATCH /users/me` | Изменить `full_name`, `phone` | any | 200 | 422 | S1, D1 |
| `GET /users` | Список пользователей. Фильтры: `role`, `is_active` | admin | 200 (страница) | 422 | A1 |
| `POST /users/{user_id}/block` | Заблокировать | admin | 200 | 404 `user_not_found`, 409 `invalid_status_transition` | A2 |
| `POST /users/{user_id}/unblock` | Разблокировать | admin | 200 | 404 `user_not_found`, 409 `invalid_status_transition` | A2 |

### 5.4 Модуль `drivers` (профиль и машины)

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `GET /drivers/me` | Мой профиль водителя с рейтингом | driver | 200 | 404 `driver_profile_not_found` | D1, D6 |
| `PUT /drivers/me` | Создать или заменить профиль (идемпотентно, всегда 200) | driver | 200 | 422 | D1 |
| `GET /drivers/{driver_id}` | Публичный профиль водителя с рейтингом | any | 200 | 404 `driver_profile_not_found` | S4 |
| `POST /vehicles` | Добавить машину | driver | 201 | 409 `driver_profile_required`, 409 `plate_already_registered`, 422 | D1 |
| `GET /vehicles` | Мои машины | driver | 200 (страница) | — | D1 |
| `PATCH /vehicles/{vehicle_id}` | Изменить машину | driver (свой) | 200 | 404 `vehicle_not_found`, 422 | D1 |
| `DELETE /vehicles/{vehicle_id}` | Скрыть машину (`is_active = false`) | driver (свой) | 204 | 404 `vehicle_not_found` | D1 |

> 💡 `driver_id` — это `id` пользователя (у профиля водителя нет собственного ключа, он 1:1 с пользователем).

### 5.5 Модуль `shipments`

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `POST /shipments` | Создать груз (статус `draft`) | sender | 201 | 422 | S2 |
| `GET /shipments` | Поиск **опубликованных** грузов. Фильтры: `origin_city`, `destination_city`, `pickup_from`, `pickup_to`, `min_weight_kg`, `max_weight_kg`, `required_body_type`. Сортировка: `created_at`, `pickup_date_from`, `budget` | any | 200 (страница) | 422 | D2 |
| `GET /shipments/my` | Мои грузы во всех статусах. Фильтр `status` | sender | 200 (страница) | 422 | S2, S3 |
| `GET /shipments/{shipment_id}` | Один груз | any | 200 | 404 `shipment_not_found` | D2, S4 |
| `PATCH /shipments/{shipment_id}` | Изменить груз, пока он `draft` | sender (свой) | 200 | 404, 409 `shipment_not_editable`, 422 | S2 |
| `POST /shipments/{shipment_id}/publish` | `draft` → `published` | sender (свой) | 200 | 404, 409 `invalid_status_transition` | S3 |
| `POST /shipments/{shipment_id}/cancel` | `draft` / `published` → `cancelled` | sender (свой) | 200 | 404, 409 `invalid_status_transition` | S7 |
| `POST /shipments/{shipment_id}/block` | `published` → `blocked` (модерация) | admin | 200 | 404, 409 `invalid_status_transition` | A3 |

**Кто видит груз (`GET /shipments/{id}`):** статус `published` — все. Остальные статусы — владелец, админ и водитель, у которого есть отклик на этот груз. Всем остальным — `404`.

> ⚠️ В коде урока 1.2 `GET /shipments` пока отдаёт **все** грузы без фильтров. Это временно: правильное поведение появится на этапе 5.

### 5.6 Модуль `applications` (отклики)

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `POST /shipments/{shipment_id}/applications` | Откликнуться на груз. В теле `vehicle_id`, `proposed_price`, `currency`, `comment` | driver | 201 | 404 `shipment_not_found`, 404 `vehicle_not_found` (машина чужая), 409 `shipment_not_published`, 409 `already_applied`, 409 `driver_profile_required`, 422 | D3 |
| `GET /shipments/{shipment_id}/applications` | Отклики на мой груз. Фильтр `status` | sender (свой), admin | 200 (страница) | 404 `shipment_not_found` | S4 |
| `GET /applications` | Мои отклики. Фильтр `status` | driver | 200 (страница) | 422 | D4 |
| `GET /applications/{application_id}` | Один отклик | driver (свой), sender груза, admin | 200 | 404 `application_not_found` | D4, S4 |
| `POST /applications/{application_id}/withdraw` | `pending` → `withdrawn` | driver (свой) | 200 | 404 `application_not_found`, 409 `invalid_status_transition` | D4 |

> 🧩 Эндпоинта `accept` здесь **нет** — «выбрать отклик» это `POST /orders` (см. 5.7).

### 5.7 Модуль `orders` (заказы)

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `POST /orders` | Выбрать отклик: создать заказ. В теле `application_id` | sender | 201 | 404 `application_not_found` (отклик на чужой груз), 409 `invalid_status_transition` (отклик не `pending` или груз не `published`), 422 | S5 |
| `GET /orders` | Мои заказы (я отправитель или водитель). Фильтр `status` | sender, driver | 200 (страница) | 422 | D5 |
| `GET /orders/{order_id}` | Один заказ | участник заказа, admin | 200 | 404 `order_not_found` | D5 |
| `POST /orders/{order_id}/start` | `created` → `in_transit` | driver (свой) | 200 | 404, 409 `invalid_status_transition` | D5 |
| `POST /orders/{order_id}/deliver` | `in_transit` → `delivered` | driver (свой) | 200 | 404, 409 `invalid_status_transition` | D5 |
| `POST /orders/{order_id}/confirm` | `delivered` → `completed`, груз → `completed` | sender (свой) | 200 | 404, 409 `invalid_status_transition` | S6 |
| `POST /orders/{order_id}/cancel` | `created` → `cancelled`, груз → `published` | sender (свой) или driver (свой) | 200 | 404, 409 `invalid_status_transition` | D5 |

**`POST /orders` делает в одной транзакции** четыре вещи: отклик → `accepted`, остальные `pending`-отклики этого груза → `rejected`, груз → `assigned`, создаётся заказ с ценой из отклика. Подробности и защита от гонки (`SELECT … FOR UPDATE`) — на этапе 3.

### 5.8 Модуль `reviews` (отзывы)

| Метод и путь | Что делает | Кто | Успех | Ошибки | US |
|---|---|---|:---:|---|---|
| `POST /orders/{order_id}/reviews` | Оставить отзыв водителю. В теле `rating` (1–5), `text` | sender (свой заказ) | 201 | 404 `order_not_found`, 409 `order_not_completed`, 409 `review_already_exists`, 422 | S6 |
| `GET /drivers/{driver_id}/reviews` | Отзывы о водителе (скрытые модератором, `is_hidden`, не показываются) | any | 200 (страница) | 404 `driver_profile_not_found` | D6, S4 |

---

## 6. Покрытие user stories

| Story | Эндпоинты |
|---|---|
| S1 Регистрация и вход | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET/PATCH /users/me` |
| S2 Создать груз | `POST /shipments`, `PATCH /shipments/{id}`, `GET /shipments/my` |
| S3 Опубликовать груз | `POST /shipments/{id}/publish` |
| S4 Смотреть отклики | `GET /shipments/{id}/applications`, `GET /drivers/{id}`, `GET /drivers/{id}/reviews` |
| S5 Выбрать водителя | `POST /orders` |
| S6 Подтвердить доставку и оценить | `POST /orders/{id}/confirm`, `POST /orders/{id}/reviews` |
| S7 Отменить груз | `POST /shipments/{id}/cancel` |
| D1 Профиль и машины | `PUT/GET /drivers/me`, `POST/GET/PATCH/DELETE /vehicles` |
| D2 Искать грузы | `GET /shipments`, `GET /shipments/{id}` |
| D3 Откликнуться | `POST /shipments/{id}/applications` |
| D4 Отозвать отклик | `GET /applications`, `POST /applications/{id}/withdraw` |
| D5 Вести заказ | `GET /orders`, `POST /orders/{id}/start`, `/deliver`, `/cancel` |
| D6 Рейтинг и отзывы | `GET /drivers/me`, `GET /drivers/{id}/reviews` |
| A1 Список пользователей | `GET /users` |
| A2 Блокировка | `POST /users/{id}/block`, `/unblock` |
| A3 Снять груз с публикации | `POST /shipments/{id}/block` |

**Итого:** 38 бизнес-эндпоинтов + 1 служебный (`/system/health`).

---

## 7. Где какой эндпоинт живёт (по модулям)

Правило из `system-design.md`: эндпоинт принадлежит модулю, который **зависит от других**, а не наоборот.

| Модуль | Пути |
|---|---|
| `auth` | `/auth/*` |
| `users` | `/users/*` |
| `drivers` | `/drivers/me`, `/drivers/{id}`, `/vehicles*` |
| `shipments` | `/shipments`, `/shipments/my`, `/shipments/{id}`, `…/publish`, `…/cancel`, `…/block` |
| `applications` | `/shipments/{id}/applications` (GET, POST), `/applications*` |
| `orders` | `/orders*` (кроме отзывов) |
| `reviews` | `/orders/{id}/reviews`, `/drivers/{id}/reviews` |

Новые связи между модулями, которые обнаружились при проектировании API:

- `orders → shipments`: при выборе отклика и при отмене заказа меняется статус груза.
- `reviews → drivers`: после отзыва пересчитывается рейтинг водителя.

Обе связи идут «вниз», циклов нет.

---

## 8. Открытые вопросы

| # | Вопрос | Когда решаем |
|:---:|---|---|
| 1 | **Побочный эффект `cancel` / `block` груза:** отклонить все `pending`-отклики. Но `shipments` не может вызывать `applications` (получится цикл: `applications → shipments`). Варианты: (A) оркестрирующий код живёт в модуле выше, (Б) простые внутренние события, (В) отклики не трогаем, а «мёртвыми» считаем по статусу груза | Этап 5 |
| 2 | `UNIQUE(shipment_id, driver_id)` в `applications` мешает повторному отклику после `withdrawn`, а также `rejected`-водителю после отмены заказа. Варианты: частичный уникальный индекс по активным статусам или «оживление» старого отклика | Урок 3.1 |
| 3 | Формат входа: JSON или OAuth2-форма (`OAuth2PasswordRequestForm`, удобна для кнопки Authorize в Swagger) | Этап 4 |
| 4 | Ответ `POST /orders` отдаёт заказ целиком или только `id`? | Этап 5 |
| 5 | `orders.shipment_id UNIQUE` («один заказ на груз») противоречит правилу урока 0.1: после отмены заказа груз снова `published`, и на него создаётся **второй** заказ. Вариант: частичный уникальный индекс `WHERE status <> 'cancelled'` (один **активный** заказ на груз) | Урок 3.1 |
