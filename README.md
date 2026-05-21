## Описание проекта

Функционал сервиса: можно создавать подразделения, добавлять сотрудников, смотреть и удалять.

Используется: FastAPI, PostgreSQL, Docker.

## Запуск

Нужен установленный Docker.

В папке проекта:

```bash
docker compose up --build
```

- Сайт API: http://localhost:8000
- Документация (можно нажимать кнопки и слать запросы): http://localhost:8000/docs


## API

Создать подразделение - `POST /departments/`
Создать сотрудника - `POST /departments/{id}/employees/`
Посмотреть подразделение и детей - `GET /departments/{id}`
Переименовать / перенести - `PATCH /departments/{id}`
Удалить - `DELETE /departments/{id}`

Удаление: в query передать `mode=cascade` (удалить всё поддерево) или `mode=reassign` и `reassign_to_department_id=...` (сотрудников перевести в другое подразделение, поддерево удалить).


## Тесты

```bash
docker compose --profile test run --rm --build test
```

## Структура папок (коротко)

- `app/api` — эндпоинты
- `app/services` — логика обработчиков
- `app/repositories` — запросы к БД
- `app/models` — модели SQLAlchemy
- `app/schemas` — pydantic схемы
- `tests` — тесты
- `alembic` — миграции БД
