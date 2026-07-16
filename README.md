# Distributed User Session Storage

**Distributed User Session Storage** — REST API на FastAPI и Apache Cassandra для хранения пользователей, заметок, категорий и комментариев с упором на query-oriented проектирование таблиц.

Проект показывает, как моделировать данные под ширококолоночную СУБД: вместо JOIN и универсальных таблиц сервис записывает заметку сразу в несколько Cassandra-таблиц, каждая из которых оптимизирована под конкретный пользовательский запрос.

![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?logo=fastapi&logoColor=white)
![Apache Cassandra](https://img.shields.io/badge/Apache_Cassandra-4.1-1287B1?logo=apachecassandra&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Preview

### Обзор API

![Swagger API overview](docs/screenshots/swagger-api-overview.png)

### Моделирование данных Cassandra

![Chebotko physical model](docs/screenshots/chebotko-physical-model.png)

### ER-модель

![ER diagram](docs/screenshots/er-diagram.png)

## Что реализовано

- Регистрация и авторизация пользователя по email.
- CRUD-операции для персональных заметок.
- Отдельные read-модели для выборки заметок по пользователю, категории, дате и точному `note_id`.
- Комментарии к заметкам.
- Денормализация в стиле Cassandra: одна операция записи обновляет несколько таблиц под разные запросы.
- Swagger-документация FastAPI для всех endpoint'ов.
- Docker Compose для локального запуска Cassandra.

## Architecture

```text
Browser demo client
        |
        | HTTP / JSON
        v
FastAPI application
        |
        | cassandra-driver / CQL
        v
Apache Cassandra
```

## Query-First Cassandra Model

Таблицы Cassandra спроектированы от пользовательских запросов. Одна и та же заметка хранится в нескольких таблицах, чтобы каждая операция чтения выполнялась по первичному ключу без JOIN и дополнительных фильтров.

| Запрос | Таблица Cassandra | Ключевой паттерн доступа |
| --- | --- | --- |
| Авторизация по email | `users_by_email` | `email` |
| Получить заметку по id | `note_by_id` | `user_id + note_id` |
| Получить все заметки пользователя | `notes_by_user` | `user_id`, сортировка по `created_at` |
| Отфильтровать заметки по категории | `notes_by_category` | `user_id + category` |
| Получить заметки по дате | `notes_by_date` | `user_id`, сортировка по `created_at` |
| Получить комментарии к заметке | `comments_by_note` | `user_id + note_id` |

Фрагмент основной CQL-схемы:

```sql
CREATE TABLE IF NOT EXISTS notes_by_category (
  user_id uuid,
  category text,
  created_at timestamp,
  note_id uuid,
  title text,
  content text,
  PRIMARY KEY ((user_id), category, created_at, note_id)
) WITH CLUSTERING ORDER BY (category ASC, created_at DESC);
```

Полная CQL-схема находится в [cassandra/schema.cql](cassandra/schema.cql).

## Скриншоты Cassandra Workflow

| Создание keyspace | Таблица пользователей |
| --- | --- |
| ![Keyspace creation](docs/screenshots/cassandra-keyspace.png) | ![Users table](docs/screenshots/cassandra-users-table.png) |

| Регистрация пользователя | Создание заметки | Запрос по категории |
| --- | --- | --- |
| ![Register user](docs/screenshots/swagger-register.png) | ![Create note](docs/screenshots/swagger-create-note.png) | ![Query by category](docs/screenshots/swagger-category-query.png) |

Полный исходный отчёт со схемами и тестовыми скриншотами лежит в [docs/Практика_5_Cassandra_Report.docx](docs/Практика_5_Cassandra_Report.docx).

## Quick Start

### 1. Запустить Cassandra

```bash
docker compose up -d
```

После старта контейнера Cassandra может понадобиться около минуты, чтобы полностью подняться.

### 2. Применить CQL-схему

```bash
docker exec -i notes-cassandra cqlsh < cassandra/schema.cql
```

### 3. Установить зависимости Python

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Запустить API

```bash
uvicorn main:app --reload
```

После запуска доступны:

| Сервис | URL |
| --- | --- |
| Demo client | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| OpenAPI JSON | http://127.0.0.1:8000/openapi.json |

## API Endpoints

| Метод | Endpoint | Назначение |
| --- | --- | --- |
| `POST` | `/register` | Создать пользователя |
| `POST` | `/login` | Авторизоваться по email и паролю |
| `POST` | `/notes` | Создать заметку |
| `GET` | `/notes/{user_id}` | Получить заметки пользователя |
| `GET` | `/notes/date/{user_id}` | Получить заметки по дате создания |
| `GET` | `/notes/category/{user_id}/{category}` | Получить заметки по категории |
| `GET` | `/notes/{user_id}/{note_id}` | Получить одну заметку |
| `PUT` | `/notes/{user_id}/{note_id}` | Обновить заметку |
| `DELETE` | `/notes/{user_id}/{note_id}` | Удалить заметку |
| `GET` | `/notes/{user_id}/{note_id}/comments` | Получить комментарии |
| `POST` | `/notes/{user_id}/{note_id}/comments` | Добавить комментарий |
| `PUT` | `/comments/{user_id}/{note_id}/{comment_id}` | Обновить комментарий |
| `DELETE` | `/comments/{user_id}/{note_id}/{comment_id}` | Удалить комментарий |

## Example Request

```bash
curl -X POST http://127.0.0.1:8000/notes \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "<user_id>",
    "title": "Cassandra data model",
    "content": "Query-first schema design with duplicated read tables.",
    "category": "database"
  }'
```

## Project Structure

```text
.
├── cassandra/
│   └── schema.cql
├── docs/
│   ├── screenshots/
│   └── Практика_5_Cassandra_Report.docx
├── docker-compose.yml
├── index.html
├── main.py
├── README.md
└── requirements.txt
```

## Notes

Проект сфокусирован на моделировании данных в Cassandra и интеграции REST API с ширококолоночной СУБД. Пароли хранятся как демонстрационные значения, чтобы не раздувать пример: для production-версии потребовались бы хеширование паролей, токены авторизации, миграции, расширенная валидация и управление секретами.
