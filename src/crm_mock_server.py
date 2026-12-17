"""Локальный эмулятор CRM для работы с заявками на расчёт."""

from flask import Flask, jsonify, request


app = Flask(__name__)
app.json.ensure_ascii = False

orders = {}


@app.get("/")
@app.get("/api/orders")
def get_orders():
    """Получить список всех заявок."""
    return jsonify({
        "count": len(orders),
        "orders": list(orders.values())
    })


@app.get("/api/orders/<int:calculation_id>")
def get_order(calculation_id):
    """Найти заявку по номеру расчёта."""
    if calculation_id not in orders:
        return jsonify({"error": "Заявка не найдена"}), 404

    return jsonify(orders[calculation_id])


@app.post("/api/orders")
def create_order():
    """Создать новую заявку на расчёт матрицы."""
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Неверный формат данных"}), 400

    fields = ("calculation_id", "rows", "columns", "created_at")

    for field in fields:
        if field not in data:
            return jsonify({"error": f"Отсутствует поле {field}"}), 400

    for field in ("calculation_id", "rows", "columns"):
        if type(data[field]) is not int or data[field] <= 0:
            return jsonify({"error": f"Неверное значение {field}"}), 400

    calculation_id = data["calculation_id"]

    if calculation_id in orders:
        return jsonify({"error": "Заявка уже существует"}), 409

    # Сохраняем новую заявку в CRM.
    order = {
        "calculation_id": calculation_id,
        "rows": data["rows"],
        "columns": data["columns"],
        "created_at": data["created_at"],
        "positive_count": None,
        "status": "Новая"
    }

    orders[calculation_id] = order
    return jsonify(order), 201


@app.put("/api/orders/<int:calculation_id>")
def update_order(calculation_id):
    """Записать результат расчёта и изменить статус заявки."""
    if calculation_id not in orders:
        return jsonify({"error": "Заявка не найдена"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Неверный формат данных"}), 400

    positive_count = data.get("positive_count")
    order = orders[calculation_id]

    if type(positive_count) is not int:
        return jsonify({"error": "Ожидается целое число"}), 400

    if not 0 <= positive_count <= order["rows"] * order["columns"]:
        return jsonify({"error": "Неверный результат расчёта"}), 400

    # Обновляем результат и статус заявки.
    order["positive_count"] = positive_count
    order["status"] = "Выполнена"

    return jsonify(order)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080)
