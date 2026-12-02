# Хранилище расчётов матриц

## Структура данных

SQLite используется на базовом уровне. Схема состоит из пяти таблиц:
`calculations`, `calculation_results`, `matrix_elements`, `tags`
и `calculation_tags`. Связи показаны в [ER-диаграмме](database_er.md).
Определения таблиц и ограничений находятся в [schema.sql](../src/schema.sql).

API Flask работает с коллекцией `matrix_project.calculations` в MongoDB.
Документ хранит `_id`, `rows`, `columns`, `matrix`, `positive_count`,
`tags`, `created_at`, `updated_at` и `schema_version`. API выдаёт
идентификатор как `id`. См. [порядок миграции](database_migration.md).
Размеры матрицы задаются целыми числами от 1 до 100.

## REST API

| Метод | Путь | Результат |
| --- | --- | --- |
| GET | `/api/calculations` | 200 и список расчётов без значений ячеек |
| POST | `/api/calculations` | 201, созданный расчёт и заголовок `Location` |
| GET | `/api/calculations/{id}` | 200 и расчёт со значениями ячеек |
| PUT | `/api/calculations/{id}` | 200 и обновлённый расчёт |
| DELETE | `/api/calculations/{id}` | 204, пустое тело ответа |

Для списка `tag` задаёт точное совпадение с тегом, а `sort` задаёт порядок:
`recent` — сначала новые, `positive` — по убыванию числа положительных,
`rows` — по возрастанию числа строк.

### Пример создания расчёта

    curl -i -X POST http://127.0.0.1:5000/api/calculations \
      -H "Content-Type: application/json" \
      -d '{"rows":1,"columns":2,"tags":["demo"]}'

Пример тела ответа с кодом 201:

    {
      "id": "507f1f77bcf86cd799439011",
      "rows": 1,
      "columns": 2,
      "matrix": [[0.9974949866040544, 0.9092974268256817]],
      "positive_count": 2,
      "tags": ["demo"],
      "created_at": "2026-12-03T00:00:00+00:00",
      "updated_at": "2026-12-03T00:00:00+00:00",
      "schema_version": 2
    }

### Пример фильтрации и сортировки

    curl "http://127.0.0.1:5000/api/calculations?tag=demo&sort=positive"

При неверных входных данных API возвращает 400, при отсутствии расчёта —
404, при недоступности MongoDB — 503. Тело ошибки содержит поле `error`.

После запуска Flask интерактивная документация доступна по адресу
`http://127.0.0.1:5000/static/api-docs.html`.
