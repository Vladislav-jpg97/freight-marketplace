# 🗄️ Предварительная схема базы данных

> **Статус:** черновик. Финализируем в уроке 3.1 «Проектирование БД». Здесь — логическая модель, без индексов и деталей типов.

## Общие соглашения

| Решение | Выбор | Почему |
|---|---|---|
| Первичные ключи | `UUID` v7 | Не раскрывают количество записей (в отличие от `1, 2, 3`), упорядочены по времени → хорошо ложатся в B-tree индекс. Генерируются `uuid.uuid7()` (Python 3.14) |
| Время | `timestamptz`, UTC | Без путаницы с часовыми поясами |
| Деньги | `numeric(12, 2)` + `currency char(3)` | `float` для денег недопустим из-за ошибок округления |
| Статусы | PostgreSQL `ENUM` через SQLAlchemy | Валидация на уровне БД |
| Удаление | Мягкое только там, где нужна история (`users.is_active`); иначе — статусы (`cancelled`) | Простота |
| Служебные поля | `created_at`, `updated_at` во всех таблицах | Аудит, сортировка |

---

## MVP-таблицы

### `users`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| email | varchar(255) | unique, в нижнем регистре |
| hashed_password | varchar | Argon2 |
| full_name | varchar(150) | |
| phone | varchar(20) | nullable |
| role | enum(sender, driver, logistician, declarant, admin) | |
| is_active | bool | false = заблокирован |

### `refresh_tokens`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | = `jti` токена |
| user_id | FK → users | ON DELETE CASCADE |
| token_hash | varchar | храним хеш, не сам токен |
| expires_at | timestamptz | |
| revoked_at | timestamptz | nullable |

### `driver_profiles`
| Поле | Тип | Заметки |
|---|---|---|
| user_id | uuid PK, FK → users | 1:1 |
| license_number | varchar | |
| experience_years | smallint | |
| bio | text | nullable |
| rating_avg | numeric(3,2) | денормализация, пересчёт при новом отзыве |
| rating_count | int | |

### `vehicles`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| driver_id | FK → driver_profiles | |
| body_type | enum(tent, refrigerator, flatbed, container, tanker, van) | |
| capacity_kg | int | > 0 |
| volume_m3 | numeric(6,2) | |
| plate_number | varchar(20) | unique |
| is_active | bool | |

### `shipments`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| sender_id | FK → users | |
| title, description | varchar / text | |
| cargo_type | varchar | |
| weight_kg, volume_m3 | int / numeric | |
| required_body_type | enum | nullable |
| origin_city, origin_address | varchar | |
| destination_city, destination_address | varchar | |
| pickup_date_from, pickup_date_to | date | |
| budget, currency | numeric / char(3) | nullable — «договорная» |
| status | enum(draft, published, assigned, completed, cancelled, blocked) | |

### `applications`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| shipment_id | FK → shipments | |
| driver_id | FK → users | |
| vehicle_id | FK → vehicles | |
| proposed_price, currency | numeric / char(3) | |
| comment | text | nullable |
| status | enum(pending, accepted, rejected, withdrawn) | |
| — | UNIQUE(shipment_id, driver_id) | один отклик на груз |

### `orders`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| shipment_id | FK, unique | один заказ на груз |
| application_id | FK, unique | |
| sender_id, driver_id | FK → users | денормализация для быстрых выборок «мои заказы» |
| agreed_price, currency | numeric / char(3) | |
| status | enum(created, in_transit, delivered, completed, cancelled) | |

### `order_status_history`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| order_id | FK → orders | |
| from_status, to_status | enum | |
| changed_by | FK → users | |
| changed_at | timestamptz | |

### `reviews`
| Поле | Тип | Заметки |
|---|---|---|
| id | uuid PK | |
| order_id | FK, unique | один отзыв на заказ |
| author_id, driver_id | FK → users | |
| rating | smallint | CHECK 1..5 |
| text | text | nullable |
| is_hidden | bool | модерация |

---

## Post-MVP таблицы (этап 6)

| Таблица | Назначение |
|---|---|
| `routes`, `route_points` | Маршрут заказа с упорядоченными точками (логист) |
| `tracking_events` | История местоположений/событий заказа |
| `documents` | Метаданные загруженных файлов (путь, MIME, размер, владелец, к чему привязан) |
| `declarations` | Таможенные декларации по заказу (декларант) |
| `notifications` | Уведомления пользователю (тип, payload JSONB, прочитано) |
