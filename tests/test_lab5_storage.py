"""Проверки SQLite и REST API с локальной MongoDB."""

import os
import sqlite3
from uuid import uuid4

import pytest

from src.database import initialize_database, read_calculation, save_calculation
from src.matrix_sin import build_matrix

API = "/api/calculations"


@pytest.fixture
def sqlite_path(tmp_path):
    path = tmp_path / "calculations.sqlite3"
    initialize_database(path)
    return path


@pytest.fixture(scope="module")
def mongo_client():
    pymongo = pytest.importorskip("pymongo")
    pytest.importorskip("flask")

    uri = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017/")
    with pymongo.MongoClient(
        uri, serverSelectionTimeoutMS=3000, tz_aware=True
    ) as client:
        client.admin.command("ping")
        yield client


@pytest.fixture
def api_client(mongo_client):
    from src.web_app import create_app

    collection = mongo_client["matrix_project_tests"][f"lab5_{uuid4().hex}"]
    app = create_app(collection)
    app.testing = True

    try:
        yield app.test_client()
    finally:
        collection.drop()


def test_sqlite_round_trip(sqlite_path):
    calculation_id = save_calculation(sqlite_path, 3, 3, ["демо", "квадратная"])
    result = read_calculation(sqlite_path, calculation_id)

    assert result["rows"] == result["columns"] == 3
    assert result["matrix"] == build_matrix(3, 3)
    assert result["positive_count"] == 5
    assert result["tags"] == ["демо", "квадратная"]


def test_sqlite_rolls_back_invalid_tag(sqlite_path):
    with pytest.raises(sqlite3.IntegrityError):
        save_calculation(sqlite_path, 3, 3, [""])

    assert read_calculation(sqlite_path, 1) is None


def test_api_create_read_update_delete(api_client):
    response = api_client.post(API, json={"rows": 3, "columns": 3})
    assert response.status_code == 201
    url = response.headers["Location"]
    assert response.json["schema_version"] == 2
    created_at = response.json["created_at"]
    assert response.json["updated_at"] == created_at

    response = api_client.get(url)
    assert response.status_code == 200
    assert response.json["matrix"] == build_matrix(3, 3)
    assert response.json["positive_count"] == 5

    response = api_client.put(url, json={
        "rows": 1, "columns": 2, "tags": ["изменённый"],
    })
    assert response.status_code == 200
    assert response.json["positive_count"] == 2
    assert response.json["created_at"] == created_at
    assert response.json["updated_at"] >= created_at
    assert api_client.get(url).json["tags"] == ["изменённый"]

    response = api_client.delete(url)
    assert response.status_code == 204
    assert response.data == b""
    assert api_client.get(url).status_code == 404


def test_api_filters_and_sorts_history(api_client):
    for rows, columns, tag in [
        (1, 1, "демо"),
        (3, 3, "демо"),
        (1, 2, "другой"),
    ]:
        response = api_client.post(API, json={
            "rows": rows, "columns": columns, "tags": [tag],
        })
        assert response.status_code == 201

    response = api_client.get(
        API, query_string={"tag": "демо", "sort": "positive"}
    )

    assert response.status_code == 200
    assert [item["positive_count"] for item in response.json] == [5, 1]
    assert all("matrix" not in item for item in response.json)


@pytest.mark.parametrize("payload", [
    {"rows": 0, "columns": 2},
    {"rows": 101, "columns": 2},
    {"rows": "3", "columns": 2},
    {"rows": 3},
    {"rows": 3, "columns": 2, "tags": "демо"},
])
def test_api_rejects_invalid_input(api_client, payload):
    response = api_client.post(API, json=payload)

    assert response.status_code == 400
    assert response.json["error"]
    assert api_client.get(API).json == []


def test_migration_is_repeatable(mongo_client):
    from datetime import datetime, timezone

    from src.migrate_calculations import migrate_v1_to_v2

    collection = mongo_client["matrix_project_tests"][f"lab5_{uuid4().hex}"]
    created_at = datetime(2026, 12, 1, tzinfo=timezone.utc)
    old_record = {
        "schema_version": 1,
        "created_at": created_at,
        "matrix": [[0.997]],
        "positive_count": 1,
        "tags": ["демо"],
    }

    try:
        inserted = collection.insert_one(old_record.copy())
        assert migrate_v1_to_v2(collection) == 1

        migrated = collection.find_one({"_id": inserted.inserted_id})
        assert migrated["schema_version"] == 2
        assert migrated["updated_at"] == migrated["created_at"] == created_at
        for key in ("matrix", "positive_count", "tags"):
            assert migrated[key] == old_record[key]

        assert migrate_v1_to_v2(collection) == 0
        assert collection.find_one({"_id": inserted.inserted_id}) == migrated
    finally:
        collection.drop()


@pytest.fixture
def summarize_history():
    pytest.importorskip("pandas")
    pytest.importorskip("pymongo")
    from src.analytics import summarize

    return summarize


def test_analysis_empty_history(summarize_history):
    report = summarize_history([])
    assert report["total_calculations"] == 0
    assert report["positive_share_percent"] is None
    assert report["forecast_next_day"] is None


def test_analysis_forecast_includes_days_without_calculations(summarize_history):
    records = [
        dict(rows=1, columns=1, positive_count=1, created_at="2026-12-01"),
        dict(rows=3, columns=3, positive_count=5, created_at="2026-12-01"),
        dict(rows=1, columns=2, positive_count=2, created_at="2026-12-03"),
    ]

    assert summarize_history(records[:2])["forecast_next_day"] is None
    report = summarize_history(records)
    assert report["total_elements"] == 12
    assert report["total_positive"] == 8
    assert report["positive_share_percent"] == 66.67
    assert report["forecast_next_day"] == {
        "date": "2026-12-04",
        "calculations": 1.0,
    }
