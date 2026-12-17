"""Синхронизация сохранённых расчётов SQLite с CRM."""

import logging
import sqlite3
from contextlib import closing

from src.crm_client import NOT_FOUND, create_order, send_request, update_order


def load_calculations():
    """Прочитать параметры и результаты расчётов из базы ЛР №5."""
    path = "file:data/lab5.sqlite3?mode=ro"
    with closing(sqlite3.connect(path, uri=True)) as db:
        db.row_factory = sqlite3.Row
        return db.execute("""
            SELECT c.id, c.rows, c.columns, c.created_at, r.positive_count
            FROM calculations AS c
            JOIN calculation_results AS r ON c.id = r.calculation_id
            ORDER BY c.id
        """).fetchall()


def sync_order(row):
    """Проверить заявку по номеру расчёта перед отправкой."""
    number = row["id"]
    order = send_request("GET", f"/orders/{number}")
    if order is None:
        return "ошибка"

    # Только ответ 404 при поиске означает отсутствие заявки.
    if order is NOT_FOUND:
        order = create_order(number, row["rows"], row["columns"], row["created_at"])
        if order is None:
            return "ошибка"
    else:
        for field in ("rows", "columns", "created_at"):
            if order.get(field) != row[field]:
                logging.error("Заявка №%s: не совпадает поле %s", number, field)
                return "ошибка"

        if (order.get("status") == "Выполнена"
                and order.get("positive_count") == row["positive_count"]):
            logging.info("Заявка №%s уже передана", number)
            return "пропущен"

    # Если передача прервалась после создания, достаточно обновить результат.
    result = update_order(number, row["positive_count"])
    return "передан" if result is not None else "ошибка"


def main():
    """Передать расчёты в CRM и вывести итог."""
    logging.basicConfig(
        filename="crm_sync.log",
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8"
    )

    try:
        rows = load_calculations()
    except sqlite3.Error as error:
        logging.error("SQLite: %s", error)
        print(f"Ошибка чтения базы: {error}")
        return

    counts = {"передан": 0, "пропущен": 0, "ошибка": 0}
    for row in rows:
        status = sync_order(row)
        counts[status] += 1
        print(f"Расчёт №{row['id']}: {status}")

    print(f"Передано: {counts['передан']}, пропущено: {counts['пропущен']}, "
          f"ошибок: {counts['ошибка']}")


if __name__ == "__main__":
    main()
