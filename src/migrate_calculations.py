"""Миграция документов расчётов с версии 1 на версию 2."""

import os

from pymongo import MongoClient

from src.mongo_storage import COLLECTION_NAME, DATABASE_NAME, MONGO_URI


def migrate_v1_to_v2(collection):
    """Добавить время обновления только в документы версии 1."""
    result = collection.update_many(
        {"schema_version": 1},
        [{"$set": {"updated_at": "$created_at", "schema_version": 2}}],
    )
    return result.modified_count


def main():
    """Выполнить миграцию и показать итоговое состояние."""
    uri = os.getenv("MONGODB_URI", MONGO_URI)
    with MongoClient(uri, serverSelectionTimeoutMS=3000) as client:
        collection = client[DATABASE_NAME][COLLECTION_NAME]
        modified = migrate_v1_to_v2(collection)
        pending = collection.count_documents({"schema_version": 1})
        current = collection.count_documents({
            "schema_version": 2,
            "updated_at": {"$type": "date"},
        })

    print(f"Миграция 1 -> 2: изменено {modified}")
    print(f"Осталось документов версии 1: {pending}")
    print(f"Документов версии 2 с updated_at: {current}")


if __name__ == "__main__":
    main()
