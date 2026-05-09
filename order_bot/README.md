# 🛒 Order Bot — Менеджер заказов для ИП

Telegram-бот для автоматизации приёма заказов в кофейне или небольшом магазине.  
Стек: **Python 3.11 · aiogram 3.x · PostgreSQL · SQLAlchemy 2.0 (async) · Alembic · Docker**

---

## 📐 Архитектура проекта

```
order_bot/
├── main.py                  # Точка входа, сборка Dispatcher
├── config.py                # Настройки через pydantic-settings
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
│
├── database/
│   ├── models.py            # SQLAlchemy ORM-модели (User, Category, Product, Order, …)
│   ├── engine.py            # Async engine + session factory
│   └── requests.py          # Весь слой доступа к данным (CRUD)
│
├── handlers/
│   ├── client/
│   │   ├── common.py        # /start, О нас
│   │   ├── catalog.py       # Каталог → категории → товары
│   │   ├── cart.py          # Корзина: добавить / удалить / очистить
│   │   └── checkout.py      # FSM оформления заказа + история заказов
│   └── admin/
│       ├── common.py        # /admin команда, меню
│       ├── orders.py        # Просмотр и смена статуса заказов
│       └── products.py      # CRUD товаров (FSM добавления/редактирования)
│
├── keyboards/
│   ├── client.py            # ReplyKeyboard + InlineKeyboard для клиента
│   └── admin.py             # Клавиатуры администратора
│
├── middlewares/
│   ├── database.py          # Инъекция AsyncSession + авторегистрация User
│   └── admin_filter.py      # Фильтр IsAdmin (config + DB role)
│
├── utils/
│   ├── states.py            # FSM States: CheckoutFSM, AddProductFSM, EditProductFSM
│   └── helpers.py           # Форматирование корзины/заказа, валидация
│
└── migrations/
    ├── env.py               # Alembic async environment
    └── versions/            # Файлы миграций (генерируются командой alembic revision)
```

---

## 🗄 Схема базы данных

```
users          categories       products
──────────     ──────────────   ────────────────
id (PK, TG)   id (PK)          id (PK)
username       name             category_id (FK)
full_name      description      name
phone          is_active        description
role           sort_order       price
is_active                       photo_file_id
created_at                      is_available
                                created_at
                                updated_at

cart_items         orders             order_items
──────────────     ──────────────     ───────────────
id (PK)            id (PK)            id (PK)
user_id (FK)       user_id (FK)       order_id (FK)
product_id (FK)    status (enum)      product_id (FK)
quantity           phone              product_name
added_at           address            product_price
                   comment            quantity
                   total_price
                   created_at
                   updated_at
```

> `order_items` содержит **снимок** данных товара на момент заказа, чтобы история не изменялась при редактировании каталога.

---

## 🚀 Быстрый старт (Docker Compose)

### 1. Клонировать / распаковать проект

```bash
git clone https://github.com/yourname/order-bot.git
cd order-bot
```

### 2. Создать `.env` из шаблона

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_IDS=[123456789]          # ваш Telegram ID

DB_NAME=orderbot
DB_USER=postgres
DB_PASS=strongpassword
```

### 3. Запустить

```bash
docker compose up -d --build
```

Docker поднимет два контейнера:
- `orderbot_db` — PostgreSQL 16
- `orderbot_app` — Python-бот

Таблицы создаются автоматически при старте (`Base.metadata.create_all`).

### 4. Применить миграции Alembic (опционально, для продакшна)

```bash
# Внутри контейнера:
docker compose exec bot alembic revision --autogenerate -m "init"
docker compose exec bot alembic upgrade head

# Или локально (нужен .env):
alembic revision --autogenerate -m "init"
alembic upgrade head
```

### 5. Проверить логи

```bash
docker compose logs -f bot
```

---

## 🔧 Локальная разработка (без Docker)

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Убедитесь, что PostgreSQL запущен и .env настроен
python main.py
```

---

## 👤 Роли и доступ

| Действие | Client | Admin |
|---|---|---|
| Просматривать каталог | ✅ | ✅ |
| Добавлять в корзину | ✅ | ✅ |
| Оформлять заказы | ✅ | ✅ |
| Просматривать свои заказы | ✅ | ✅ |
| Управлять товарами (CRUD) | ❌ | ✅ |
| Видеть все заказы / менять статус | ❌ | ✅ |

Администратор определяется по `ADMIN_IDS` в `.env` **или** по полю `role = admin` в таблице `users`.

---

## 🔔 Уведомления

При смене статуса заказа клиент получает автоматическое уведомление в Telegram.

---

## 📦 Основные зависимости

| Пакет | Версия | Назначение |
|---|---|---|
| aiogram | 3.7 | Telegram Bot Framework |
| sqlalchemy | 2.0 | ORM (async) |
| asyncpg | 0.29 | PostgreSQL async driver |
| alembic | 1.13 | Миграции БД |
| pydantic-settings | 2.3 | Конфигурация из .env |
| psycopg2-binary | 2.9 | Sync driver для Alembic |
