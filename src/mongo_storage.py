"""Хранение результатов расчёта матриц в MongoDB."""

from datetime import datetime, timezone

from pymongo import ReturnDocument

from src.json_exchange import request_dimensions
from src.matrix_sin import build_matrix, count_positive

DATABASE_NAME = "matrix_project"
COLLECTION_NAME = "calculations"
MONGO_URI = "mongodb://127.0.0.1:27017/"


def calculation_fields(rows, columns, tags):
    """Проверить входные данные и сформировать поля результата."""
    rows, columns = request_dimensions({"n": rows, "m": columns})
    if rows > 100 or columns > 100:
        raise ValueError("Размеры матрицы должны быть от 1 до 100.")

    if not isinstance(tags, (list, tuple)) or any(
        not isinstance(tag, str) or not tag.strip() for tag in tags
    ):
        raise ValueError("Теги должны быть списком непустых строк.")

    matrix = build_matrix(rows, columns)
    return {
        "rows": rows,
        "columns": columns,
        "matrix": matrix,
        "positive_count": count_positive(matrix),
        "tags": sorted({tag.strip() for tag in tags}),
    }


def create_calculation(collection, rows, columns, tags=()):
    """Сохранить новый расчёт и вернуть его идентификатор."""
    document = calculation_fields(rows, columns, tags)
    document["created_at"] = datetime.now(timezone.utc)
    document["updated_at"] = document["created_at"]
    document["schema_version"] = 2
    return collection.insert_one(document).inserted_id


def read_calculation(collection, calculation_id):
    """Найти расчёт по идентификатору."""
    return collection.find_one({"_id": calculation_id})


def update_calculation(collection, calculation_id, rows, columns, tags=()):
    """Пересчитать матрицу и вернуть обновлённый документ."""
    fields = calculation_fields(rows, columns, tags)
    fields["updated_at"] = datetime.now(timezone.utc)
    fields["schema_version"] = 2
    return collection.find_one_and_update(
        {"_id": calculation_id},
        {"$set": fields},
        return_document=ReturnDocument.AFTER,
    )


def delete_calculation(collection, calculation_id):
    """Удалить расчёт по идентификатору."""
    return collection.delete_one({"_id": calculation_id}).deleted_count == 1
