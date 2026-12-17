"""Проверки обмена с CRM без подключения к серверу."""

import unittest
from unittest.mock import Mock, call, patch

import requests

from src.crm_sync import sync_order


def make_response(code, data):
    """Подготовить ответ сервера для проверки клиента."""
    response = Mock(spec=requests.Response)
    response.status_code = code
    response.json.return_value = data
    if code >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(code))
    return response


class TestCrmSync(unittest.TestCase):
    def setUp(self):
        self.row = {
            "id": 1, "rows": 3, "columns": 3,
            "created_at": "2026-12-02 21:22:44", "positive_count": 5
        }
        self.data = {
            "calculation_id": 1, "rows": 3, "columns": 3,
            "created_at": self.row["created_at"]
        }
        self.new = dict(self.data, status="Новая", positive_count=None)
        self.done = dict(self.data, status="Выполнена", positive_count=5)

        config = {"crm_url": "http://crm.test/api", "timeout": 10}
        self.url = config["crm_url"] + "/orders"
        self.get = call("GET", self.url + "/1", json=None, timeout=10)
        self.put = call("PUT", self.url + "/1", json={"positive_count": 5}, timeout=10)

        settings = patch("src.crm_client.load_config", return_value=config)
        settings.start()
        self.addCleanup(settings.stop)
        request = patch("src.crm_client.requests.request")
        self.request = request.start()
        self.addCleanup(request.stop)

    def test_create_order(self):
        """Если заявки нет, создать её и передать результат."""
        self.request.side_effect = [
            make_response(404, {"error": "Заявка не найдена"}),
            make_response(201, self.new),
            make_response(200, self.done)
        ]
        self.assertEqual(sync_order(self.row), "передан")
        post = call("POST", self.url, json=self.data, timeout=10)
        self.assertEqual(self.request.call_args_list, [self.get, post, self.put])

    def test_skip_duplicate(self):
        """Готовая заявка не требует повторной отправки."""
        self.request.return_value = make_response(200, self.done)
        self.assertEqual(sync_order(self.row), "пропущен")
        self.assertEqual(self.request.call_args_list, [self.get])

    def test_update_order(self):
        """Завершить передачу результата без повторного создания заявки."""
        self.request.side_effect = [
            make_response(200, self.new), make_response(200, self.done)
        ]
        self.assertEqual(sync_order(self.row), "передан")
        self.assertEqual(self.request.call_args_list, [self.get, self.put])

    def test_different_matrix(self):
        """Не изменять заявку с другим размером матрицы."""
        self.request.return_value = make_response(200, dict(self.done, rows=2))
        with self.assertLogs(level="ERROR") as log:
            self.assertEqual(sync_order(self.row), "ошибка")
        self.assertIn("rows", log.output[0])
        self.assertEqual(self.request.call_args_list, [self.get])

    def test_connection_error(self):
        """При сбое связи не создавать новую заявку."""
        self.request.side_effect = requests.ConnectionError("Нет соединения")
        with self.assertLogs(level="ERROR") as log, patch("builtins.print"):
            self.assertEqual(sync_order(self.row), "ошибка")
        self.assertIn("Нет соединения", log.output[0])
        self.assertEqual(self.request.call_args_list, [self.get])


if __name__ == "__main__":
    unittest.main()
