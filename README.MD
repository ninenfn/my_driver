# MyDriver

Сервис поиска личных водителей для вашего автомобиля. 

Веб-платформа связывает владельцев авто с проверенными водителями для разовых поездок или краткосрочных контрактов.

## Структура проекта

```text
my_driver/
├── backend/                    # FastAPI бекенд
│   ├── app/
│   │   ├── api/                # Роутеры (auth, orders, drivers, reviews, messages, payments, admin)
│   │   ├── models/             # SQLAlchemy модели
│   │   ├── schemas/            # Pydantic схемы
│   │   ├── services/           # Бизнес-логика
│   │   ├── middleware/         # Логирование, CORS
│   │   └── utils/              # Хелперы (security, geocoding, storage)
│   ├── tests/                  # Тесты
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # React + TypeScript + Vite
│   ├── src/
│   │   ├── api/                # Axios клиент
│   │   ├── components/         # Layout, ProtectedRoute, AvailableOrders
│   │   ├── pages/              # Home, Login, Register, Dashboard, Orders, Drivers, Profile...
│   │   ├── store/              # AuthContext
│   │   └── types/              # TypeScript типы
│   └── Dockerfile
├── docker-compose.yml          # PostgreSQL + MinIO + Backend + Frontend
└── README.md
```

## Запуск
**Через Docker**
```bash
docker-compose down -v
docker-compose up --build -d
```

**Только бекенд**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Только фронтенд**
```bash
cd frontend
npm install
npm run dev
```

**Доступ после запуска**
```
Фронтенд	http://localhost:5173
Бекенд API	http://localhost:8000
Swagger	http://localhost:8000/api/docs
MinIO (S3)	http://localhost:9001 (minioadmin/minioadmin)
PostgreSQL	localhost:5432
```

**Тестовые аккаунты**
```
Админ	admin@mydriver.com	admin123
Клиент	ivan@test.com	client123
Водитель	driver1@test.com	driver123
Также создано 10 клиентов и 10 водителей (client2@test.com ... driver10@test.com)
```

## Основной функционал
**Клиент**
- Регистрация 
- Вход
- Создание заказа с геокодингом адресов и построением маршрута на карте
- Указание своей цены за километр
- Просмотр откликов водителей, выбор понравившегося
- Чат с водителем
- Оплата заказа (демо-заглушка)
- Отзывы и рейтинг водителей
- История заказов
- Редактирование профиля и данных автомобиля
**Водитель**
- Регистрация 
- Вход
- Загрузка документов (права, паспорт) для верификации
- Просмотр доступных заказов
- Отклик на заказы
- Чат с клиентом
- Управление статусом поездки (начать, завершить)
- Отзывы о клиентах
- Профиль с рейтингом и историей
**Администратор**
- Верификация водителей (просмотр документов, подтверждение/отклонение)
- Просмотр всех пользователей с блокировкой
- Просмотр всех заказов, платежей, отзывов
- Статистика системы
- Просмотр логов

## Стек технологий
| Компонент           | Технологии                                                          |
|---------------------|---------------------------------------------------------------------|
| Бекенд              | FastAPI (Python), SQLAlchemy, Pydantic                              |
| Фронтенд            | React, TypeScript, Vite, Axios, Leaflet                             |
| База данных         | PostgreSQL                                                          |
| Файловое хранилище  | MinIO (S3-совместимое) / локальное                                  |
| Аутентификация      | JWT (access + refresh токены)                                       |
| Геокодинг           | Nominatim / OpenStreetMap / OSRM                                    |
| Контейнеризация     | Docker, Docker Compose                                              |

## Тесты	Pytest, pytest-asyncio

```bash
docker-compose exec backend python -m pytest tests/ -v
```
**Покрытие**
- Аутентификация (регистрация, вход, refresh, смена пароля)
- Заказы (создание, статусы, отмена, маршрут)
- Водители (поиск, фильтрация, nearby, top-rated)
- Отзывы (создание, дубликаты, статистика)
- Платежи (создание, оплата)
- Уведомления (список, отметка прочитанными)
- Админка (верификация, блокировка, статистика)
- Чат (отправка, получение сообщений)

```bash
time="2026-04-24T19:14:56+03:00" level=warning msg="C:\\Users\\Chikapushka\\Desktop\\K3\\my_driver\\docker-compose.yml: the attribute `version` is obsolete, it will be ignored, please remove it to avoid potential confusion"
/usr/local/lib/python3.12/site-packages/pytest_asyncio/plugin.py:208: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture caching scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to function scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session"

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
======================================================================== test session starts ========================================================================
platform linux -- Python 3.12.13, pytest-8.3.4, pluggy-1.6.0 -- /usr/local/bin/python
cachedir: .pytest_cache
rootdir: /app
configfile: pytest.ini
plugins: anyio-4.13.0, asyncio-0.24.0
asyncio: mode=Mode.AUTO, default_loop_scope=None
collected 36 items

tests/test_admin.py::TestAdmin::test_get_pending_drivers PASSED                                                                                               [  2%]
tests/test_admin.py::TestAdmin::test_verify_driver PASSED                                                                                                     [  5%]
tests/test_admin.py::TestAdmin::test_reject_driver PASSED                                                                                                     [  8%]
tests/test_admin.py::TestAdmin::test_get_all_users PASSED                                                                                                     [ 11%]
tests/test_admin.py::TestAdmin::test_block_user PASSED                                                                                                        [ 13%]
tests/test_admin.py::TestAdmin::test_unblock_user PASSED                                                                                                      [ 16%]
tests/test_admin.py::TestAdmin::test_admin_statistics PASSED                                                                                                  [ 19%]
tests/test_admin.py::TestAdmin::test_admin_access_denied PASSED                                                                                               [ 22%]
tests/test_admin.py::TestAdmin::test_get_logs PASSED                                                                                                          [ 25%]
tests/test_auth.py::TestAuth::test_register_client PASSED                                                                                                     [ 27%]
tests/test_auth.py::TestAuth::test_register_driver PASSED                                                                                                     [ 30%]
tests/test_auth.py::TestAuth::test_register_duplicate_email PASSED                                                                                            [ 33%]
tests/test_auth.py::TestAuth::test_login_success PASSED                                                                                                       [ 36%]
tests/test_auth.py::TestAuth::test_login_wrong_password PASSED                                                                                                [ 38%]
tests/test_auth.py::TestAuth::test_login_nonexistent_user PASSED                                                                                              [ 41%]
tests/test_auth.py::TestAuth::test_get_me PASSED                                                                                                              [ 44%]
tests/test_auth.py::TestAuth::test_get_me_unauthorized PASSED                                                                                                 [ 47%]
tests/test_auth.py::TestAuth::test_refresh_token PASSED                                                                                                       [ 50%]
tests/test_auth.py::TestAuth::test_change_password PASSED                                                                                                     [ 52%]
tests/test_drivers.py::TestDrivers::test_get_drivers PASSED                                                                                                   [ 55%]
tests/test_drivers.py::TestDrivers::test_get_drivers_with_filters PASSED                                                                                      [ 58%]
tests/test_drivers.py::TestDrivers::test_get_nearby_drivers PASSED                                                                                            [ 61%]
tests/test_drivers.py::TestDrivers::test_get_top_rated_drivers PASSED                                                                                         [ 63%]
tests/test_drivers.py::TestDrivers::test_get_driver_by_id PASSED                                                                                              [ 66%]
tests/test_notifications.py::TestNotifications::test_get_notifications PASSED                                                                                 [ 69%]
tests/test_notifications.py::TestNotifications::test_get_unread_count PASSED                                                                                  [ 72%]
tests/test_notifications.py::TestNotifications::test_mark_all_read PASSED                                                                                     [ 75%]
tests/test_orders.py::TestOrders::test_create_order PASSED                                                                                                    [ 77%]
tests/test_orders.py::TestOrders::test_get_my_orders PASSED                                                                                                   [ 80%]
tests/test_orders.py::TestOrders::test_create_order_unauthorized PASSED                                                                                       [ 83%]
tests/test_payments.py::TestPayments::test_create_and_pay PASSED                                                                                              [ 86%]
tests/test_payments.py::TestPayments::test_get_my_payments PASSED                                                                                             [ 88%]
tests/test_reviews.py::TestReviews::test_create_review PASSED                                                                                                 [ 91%]
tests/test_reviews.py::TestReviews::test_create_duplicate_review PASSED                                                                                       [ 94%]
tests/test_reviews.py::TestReviews::test_get_reviews_about_me PASSED                                                                                          [ 97%]
tests/test_reviews.py::TestReviews::test_get_rating_stats PASSED                                                                                              [100%]

======================================================================== 36 passed in 21.89s ========================================================================
```

## API-основные эндпоинты

| Метод    | Путь                                   | Описание                                    |
|----------|----------------------------------------|---------------------------------------------|
| POST     | /api/auth/register                     | Регистрация                                 |
| POST     | /api/auth/login                        | Вход                                        |
| GET      | /api/auth/me                           | Текущий пользователь                        |
| GET      | /api/drivers                           | Список водителей с фильтрацией              |
| GET      | /api/drivers/nearby                    | Водители поблизости                         |
| POST     | /api/orders                            | Создать заказ                               |
| GET      | /api/orders                            | Мои заказы                                  |
| GET      | /api/orders/available                  | Доступные заказы (для водителя)             |
| POST     | /api/orders/{id}/respond               | Откликнуться на заказ                       |
| POST     | /api/orders/{id}/choose/{driver}       | Выбрать водителя                            |
| POST     | /api/orders/{id}/hire                  | Нанять водителя                             |
| POST     | /api/orders/{id}/start                 | Начать поездку                              |
| POST     | /api/orders/{id}/complete              | Завершить поездку                           |
| POST     | /api/reviews                           | Оставить отзыв                              |
| GET      | /api/reviews/about-me                  | Отзывы обо мне                              |
| GET      | /api/notifications                     | Уведомления                                 |
| POST     | /api/payments/order/{id}               | Создать платёж                              |
| POST     | /api/payments/{id}/pay                 | Оплатить (заглушка)                         |
| GET      | /api/admin/statistics                  | Статистика (админ)                          |
| PATCH    | /api/admin/drivers/{id}/verify         | Верифицировать водителя                     |
| GET      | /api/admin/logs                        | Логи (админ)                                |
| GET      | /api/geocode/suggest                   | Подсказки адресов                           |
| GET      | /api/geocode/route                     | Построение маршрута                         |


## Что реализовано
### Бэкенд (FastAPI)
- JWT аутентификация с refresh-токенами, ролевая модель (client, driver, admin)
- CRUD для пользователей, профилей, заказов, отзывов, сообщений, платежей
- Система откликов водителей на заказы
- Чат между клиентом и водителем с фильтрацией по driver_id
- Геокодинг адресов через Nominatim и маршруты через OSRM
- S3-совместимое хранилище (MinIO) для документов водителей
- Автоматический расчёт расстояния и стоимости поездки
- Система рейтинга и отзывов
- Уведомления с WebSocket и сохранением в БД
- Логирование всех запросов и действий
- Инициализация тестовых данных при первом запуске
- Docker-окружение PostgreSQL, MinIO, Backend, Frontend

### Фронтенд (React + TypeScript)
- Цветовая схема в стиле личного водителя
- Компонентная архитектура с React Router и защищёнными маршрутами
- Контекст авторизации AuthContext с JWT
- Axios клиент с автообновлением токена
- Адаптивный дашборд с картой Leaflet
- Автокомплит адресов с подсказками
- Построение маршрута с визуализацией на карте
- Форма создания заказа с геокодингом и расчётом стоимости
- Список доступных заказов для водителя с откликами
- Чат в реальном времени
- Страница профиля с загрузкой документов
- Админ-панель с верификацией, статистикой, логами
- Таблицы всех платежей и отзывов для админа
- Страницы профилей пользователей с отзывами

## Инфраструктура
- Docker Compose для запуска всех сервисов одной командой
- PostgreSQL для структурированных данных
- MinIO для хранения файлов документов
- Автоматическое создание таблиц и тестовых данных

*Примечания к проекту*
- Оплата — демо-режим, имитация платёжного шлюза
- Уведомления — хранятся в БД, WebSocket для реального времени
- Геокодинг — Без реги Api поэтому возможен бан от Nominatim, предусмотрен fallback на мок-данные
- Документы — загружаются в MinIO
- Тестовые данные — создаются автоматически при первом запуске