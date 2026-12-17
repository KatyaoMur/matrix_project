"""Передача результатов расчёта матрицы в CRM."""

import json
import logging
from datetime import datetime

import requests

from src.matrix_sin import build_matrix, count_positive


NOT_FOUND = object()


def load_config():
    """Прочитать настройки подключения к CRM."""
    with open("config.json", "r", encoding="utf-8") as file:
        return json.load(file)


def send_request(method, path, data=None):
    """Отправить запрос к CRM и обработать ошибки соединения."""
    config = load_config()
    url = config["crm_url"] + path

    try:
        response = requests.request(
            method,
            url,
            json=data,
            timeout=config["timeout"]
        )
        logging.info("%s %s HTTP %s", method, path, response.status_code)
        if method == "GET" and response.status_code == 404:
            return NOT_FOUND
        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as error:
        logging.error("%s %s %s", method, path, error)
        print(f"Ошибка обращения к CRM: {error}")
        return None


def create_order(calculation_id, rows, columns, created_at=None):
    """Создать заявку на расчёт матрицы."""
    data = {
        "calculation_id": calculation_id,
        "rows": rows,
        "columns": columns,
        "created_at": created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    return send_request("POST", "/orders", data)


def update_order(calculation_id, positive_count):
    """Передать результат расчёта в CRM."""
    data = {
        "positive_count": positive_count
    }

    return send_request("PUT", f"/orders/{calculation_id}", data)


def main():
    """Выполнить расчёт матрицы и передать данные в CRM."""
    try:
        calculation_id = int(input("Введите номер расчёта: "))
        rows = int(input("Введите количество строк: "))
        columns = int(input("Введите количество столбцов: "))

        if calculation_id <= 0 or rows <= 0 or columns <= 0:
            print("Введите положительные целые числа.")
            return

    except ValueError:
        print("Ошибка ввода. Ожидаются целые числа.")
        return

    # Создаём заявку в CRM.
    order = create_order(calculation_id, rows, columns)

    if order is None:
        return

    print(f"Заявка №{calculation_id} создана.")
    print(f"Статус: {order['status']}")

    # Выполняем расчёт матрицы.
    matrix = build_matrix(rows, columns)
    positive_count = count_positive(matrix)

    print(f"Размер матрицы: {rows} x {columns}")
    print(f"Количество положительных элементов: {positive_count}")

    # Передаём результат расчёта в CRM.
    result = update_order(calculation_id, positive_count)

    if result is not None:
        print("Результат успешно передан в CRM.")
        print(f"Статус: {result['status']}")


if __name__ == "__main__":
    main()
