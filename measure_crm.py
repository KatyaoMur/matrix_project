"""Сравнение ручного переноса результатов и синхронизации с SQLite."""

import logging
from contextlib import contextmanager
from threading import Thread
from time import perf_counter
from unittest.mock import patch

from werkzeug.serving import make_server

from src.crm_client import create_order, update_order
from src.crm_mock_server import app, orders
from src.crm_sync import load_calculations, sync_order


@contextmanager
def local_server():
    """Запустить отдельный экземпляр эмулятора на свободном порту."""
    with make_server("127.0.0.1", 0, app) as server:
        config = {"crm_url": f"http://127.0.0.1:{server.server_port}/api",
                  "timeout": 10}
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch("src.crm_client.load_config", return_value=config):
                yield
        finally:
            server.shutdown()
            thread.join()


def manual_transfer(rows):
    for row in rows:
        values = (row["id"], row["rows"], row["columns"], row["positive_count"])
        print("Номер, строки, столбцы, положительные:", *values)
        while True:
            fields = input("Введите четыре числа через пробел: ").split()
            if fields == list(map(str, values)):
                break
            print("Проверьте значения и повторите ввод.")
        number, height, width, count = map(int, fields)
        if not create_order(number, height, width, row["created_at"]):
            raise RuntimeError("Заявка не создана.")
        if not update_order(number, count):
            raise RuntimeError("Результат не передан.")


def main():
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    rows = load_calculations()
    if not rows:
        raise RuntimeError("Нет расчётов для сравнения.")
    with local_server():
        print("Перенесите данные каждой строки. Дата подставляется автоматически.")
        input("Нажмите Enter для начала замера.")
        start = perf_counter()
        manual_transfer(rows)
        manual = perf_counter() - start
        saved = orders.copy()
        orders.clear()

        start = perf_counter()
        for row in load_calculations():
            if sync_order(row) != "передан":
                raise RuntimeError("Синхронизация не выполнена.")
        auto = perf_counter() - start
        if orders != saved or len(orders) != len(rows):
            raise RuntimeError("Результаты переноса не совпали.")

    print(f"Данные совпадают. Заявок в каждом режиме: {len(rows)}")
    for title, seconds in [("Вручную", manual), ("Скрипт", auto)]:
        avg = seconds / len(rows)
        print(f"{title}: всего {seconds:.4f} с, на заявку {avg:.4f} с, "
              f"на 100 заявок {100 * avg:.2f} с")
    print(f"Расчётная экономия на 100 заявок: {(manual-auto)*100/len(rows):.2f} с")
    print(f"Сокращение времени: {100*(manual-auto)/manual:.2f}%")


if __name__ == "__main__":
    main()
