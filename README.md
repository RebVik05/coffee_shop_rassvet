# АИС «Управление заказами и учёт продаж в кофейне»

Курсовая работа по дисциплине «Системы управления базами данных», 10.05.01 «Компьютерная безопасность».

## Описание проекта

Автоматизированная информационная система предназначена для приёма и обработки заказов, ведения складского учёта с автоматическим списанием продуктов по технологическим картам, сбора отзывов гостей и формирования аналитической отчётности.

## Технологии

- Python 3
- PyQt5
- PostgreSQL
- psycopg2
- qtawesome

## Основные функции

- Регистрация и авторизация пользователей.
- Разграничение доступа по ролям: клиент, кассир, администратор.
- Меню с категориями, корзиной и оплатой заказа.
- Очередь заказов для кассира (канбан: новые / готовятся / завершены).
- Стоп-лист (управление доступностью позиций меню).
- Складской учёт: продукты, технологические карты, автоматическое списание при выдаче заказа.
- Отзывы гостей с модерацией.
- Аналитические отчёты: выручка, популярные позиции, расход продуктов, отзывы; экспорт в PDF.
- Управление пользователями.

## Архитектура приложения

```mermaid
flowchart TD
    C[Клиент] --> UI[Интерфейс PyQt5]
    K[Кассир] --> UI
    A[Администратор] --> UI
    UI --> B[Бизнес-логика Python]
    B --> D[db.py / psycopg2]
    D <--> PG[(PostgreSQL)]
    PG --- T[Таблицы и ограничения]
    PG --- TR[Триггеры T1–T4]
    PG --- PR[Хранимые процедуры]
```

## ER-диаграмма базы данных

На диаграмме представлены 12 таблиц базы данных, первичные и внешние ключи, а также связи между таблицами. Полная структура таблиц, типы данных и ограничения представлены в файле `sql/schema.sql`.

```mermaid
erDiagram
    ROLES ||--o{ USERS : role
    CATEGORIES ||--o{ MENU_ITEMS : category_id
    UNITS ||--o{ PRODUCTS : unit
    MENU_ITEMS ||--o{ RECIPES : menu_item_id
    PRODUCTS ||--o{ RECIPES : product_id
    USERS ||--o{ ORDERS : client_id
    USERS ||--o{ ORDERS : cashier_id
    ORDER_STATUSES ||--o{ ORDERS : status
    ORDER_STATUSES ||--o{ ORDER_STATUS_TRANSITIONS : from_status
    ORDER_STATUSES ||--o{ ORDER_STATUS_TRANSITIONS : to_status
    ORDERS ||--o{ ORDER_ITEMS : order_id
    MENU_ITEMS ||--o{ ORDER_ITEMS : menu_item_id
    ORDERS ||--o| REVIEWS : order_id

    USERS {
        integer id PK
        varchar login
        char password_hash
        varchar salt
        varchar last_name
        varchar first_name
        varchar middle_name
        varchar phone
        varchar role FK
        boolean is_active
        timestamp created_at
    }
    ROLES {
        varchar code PK
        varchar name
        smallint sort_order
    }
    CATEGORIES {
        integer id PK
        varchar name
        varchar icon
        varchar color
        integer sort_order
    }
    MENU_ITEMS {
        integer id PK
        integer category_id FK
        varchar name
        text description
        varchar portion
        numeric price
        boolean is_available
        timestamp created_at
    }
    UNITS {
        varchar code PK
        varchar name
    }
    PRODUCTS {
        integer id PK
        varchar name
        varchar unit FK
        numeric stock
        numeric min_stock
    }
    RECIPES {
        integer menu_item_id PK, FK
        integer product_id PK, FK
        numeric quantity
    }
    ORDER_STATUSES {
        varchar code PK
        varchar name
        smallint sort_order
    }
    ORDER_STATUS_TRANSITIONS {
        varchar from_status PK, FK
        varchar to_status PK, FK
    }
    ORDERS {
        integer id PK
        integer client_id FK
        integer cashier_id FK
        varchar status FK
        timestamp created_at
        timestamp issued_at
        varchar comment
    }
    ORDER_ITEMS {
        integer order_id PK, FK
        integer menu_item_id PK, FK
        integer quantity
        numeric price
    }
    REVIEWS {
        integer id PK
        integer order_id FK, UK
        smallint rating
        text text
        boolean is_published
        timestamp created_at
    }
```

## Безопасность

- Хеширование паролей: SHA-256 с индивидуальной солью.
- Параметризованные SQL-запросы.
- Разграничение доступа по ролям в приложении (клиент / кассир / администратор).
- Целостность данных: ограничения, триггеры, хранимые процедуры.
- Транзакции и откат при ошибках.

## Структура проекта

| Файл или каталог | Назначение |
|---|---|
| `app/` | Исходный код приложения |
| `sql/` | SQL-скрипты базы данных (`schema.sql`, `seed.sql`) |
| `tests/` | Автоматические модульные тесты |
| `config.ini.example` | Шаблон параметров подключения |
| `.gitignore` | Исключения для Git |
| `requirements.txt` | Зависимости Python |
| `README.md` | Описание проекта |

## Установка и настройка

### 1. Создание виртуального окружения

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Установка зависимостей

```powershell
python -m pip install -r requirements.txt
```

### 3. Настройка подключения к базе данных

Скопировать `config.ini.example` в `config.ini` и указать параметры подключения к PostgreSQL:

```ini
[database]
host = localhost
port = 5432
user = postgres
password =
dbname = rassvet
```

Файл `config.ini` содержит конфиденциальные данные и исключён из репозитория с помощью `.gitignore`.

### 4. Создание базы данных

1. Создать базу данных `rassvet` в PostgreSQL.
2. Подключиться к созданной базе данных.
3. Выполнить `sql/schema.sql`.
4. Выполнить `sql/seed.sql` для заполнения демонстрационными данными.

Демонстрационные учётные записи: `admin` / `admin123` (администратор), `kassir` / `kassir123` (кассир), `client` / `client123` (клиент). Остальные клиенты — пароль `12345`.

## Запуск приложения

```powershell
python main.py
```

## Автоматическое тестирование

Модульные тесты расположены в файле `tests/test_core.py` и реализованы с использованием стандартного модуля `unittest`.

Автоматические тесты проверяют:

- хеширование и проверку паролей;
- валидацию логинов и паролей;
- защиту имени БД от SQL-инъекций;
- экранирование `%` и `_` в `ILIKE`;
- обработку ошибок PostgreSQL (дубликаты, внешние ключи, check-ограничения).

Для запуска:

```powershell
python -m unittest discover -s tests -v
```

Модульные тесты не требуют подключения к PostgreSQL и запуска графического интерфейса.
