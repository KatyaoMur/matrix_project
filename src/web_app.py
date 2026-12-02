"""REST API для расчётов матриц."""

import os

from bson import ObjectId
from flask import Flask, abort, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException

from src.mongo_storage import (
    COLLECTION_NAME,
    DATABASE_NAME,
    MONGO_URI,
    create_calculation,
    delete_calculation,
    read_calculation,
    update_calculation,
)

SORT_FIELDS = {
    "recent": ("created_at", -1),
    "positive": ("positive_count", -1),
    "rows": ("rows", 1),
}


def serialize_calculation(document):
    """Преобразовать идентификатор и время в строки для JSON."""
    result = dict(document)
    result["id"] = str(result.pop("_id"))
    result["created_at"] = result["created_at"].isoformat()
    if "updated_at" in result:
        result["updated_at"] = result["updated_at"].isoformat()
    return result


def parse_id(calculation_id):
    """Проверить идентификатор из URL."""
    if not ObjectId.is_valid(calculation_id):
        abort(404, description="Расчёт не найден.")
    return ObjectId(calculation_id)


def read_payload():
    """Получить параметры расчёта из JSON."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        abort(400, description="Передай JSON-объект с размерами матрицы.")
    return payload.get("rows"), payload.get("columns"), payload.get("tags", [])


def create_app(collection=None):
    """Создать Flask-приложение с коллекцией расчётов."""
    app = Flask(__name__)
    app.json.ensure_ascii = False

    if collection is None:
        client = MongoClient(
            os.getenv("MONGODB_URI", MONGO_URI),
            serverSelectionTimeoutMS=3000,
            tz_aware=True,
        )
        collection = client[DATABASE_NAME][COLLECTION_NAME]

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()
        response.set_data(app.json.dumps({"error": error.description}))
        response.content_type = "application/json"
        return response

    @app.errorhandler(PyMongoError)
    def handle_database_error(error):
        app.logger.error("MongoDB error: %s", error)
        return {"error": "Хранилище временно недоступно."}, 503

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/calculations")
    def list_calculations():
        sort = request.args.get("sort", "recent")
        if sort not in SORT_FIELDS:
            abort(400, description="Неизвестный параметр сортировки.")
        tag = request.args.get("tag", "").strip()
        filters = {"tags": tag} if tag else {}
        documents = collection.find(filters, {"matrix": 0}).sort(
            [SORT_FIELDS[sort], ("_id", -1)]
        )
        return [serialize_calculation(document) for document in documents]

    @app.post("/api/calculations")
    def post_calculation():
        fields = read_payload()
        try:
            calculation_id = create_calculation(collection, *fields)
        except ValueError as error:
            abort(400, description=str(error))

        document = read_calculation(collection, calculation_id)
        location = url_for("get_calculation", calculation_id=str(calculation_id))
        return serialize_calculation(document), 201, {"Location": location}

    @app.get("/api/calculations/<calculation_id>")
    def get_calculation(calculation_id):
        document = read_calculation(collection, parse_id(calculation_id))
        if document is None:
            abort(404, description="Расчёт не найден.")
        return serialize_calculation(document)

    @app.put("/api/calculations/<calculation_id>")
    def put_calculation(calculation_id):
        object_id = parse_id(calculation_id)
        fields = read_payload()
        try:
            document = update_calculation(collection, object_id, *fields)
        except ValueError as error:
            abort(400, description=str(error))

        if document is None:
            abort(404, description="Расчёт не найден.")
        return serialize_calculation(document)

    @app.delete("/api/calculations/<calculation_id>")
    def remove_calculation(calculation_id):
        if not delete_calculation(collection, parse_id(calculation_id)):
            abort(404, description="Расчёт не найден.")
        return "", 204

    return app
