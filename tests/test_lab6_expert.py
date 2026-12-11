"""Проверки правил, объяснений и пополнения базы знаний."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.expert_system import run_expert_system
from src.knowledge_base import add_rule, load_rules


class TestExpertSystem(unittest.TestCase):
    def test_rules_return_expected_structures_and_explanations(self):
        cases = [
            (1, "Список", "R1"),
            (2, "Список", "R2"),
            (3, "Словарь", "R3"),
            (4, "Словарь", "R4"),
            (5, "Дерево", "R5"),
            (6, "Дерево", "R6"),
            (7, "Граф", "R7"),
            (8, "Граф", "R8"),
            (9, "Словарь", "R9"),
        ]

        for task, structure, identifier in cases:
            with self.subTest(task=task):
                recommendations, explanations = run_expert_system(
                    {"search_task": task}
                )
                self.assertEqual(len(recommendations), 1)
                self.assertTrue(recommendations[0].startswith(structure + ":"))
                self.assertEqual(len(explanations), 1)
                self.assertTrue(explanations[0].startswith(identifier + ":"))
                self.assertIn(f"search_task = {task}.", explanations[0])
                self.assertIn(f"Вывод: {structure}.", explanations[0])
                reason = explanations[0].split("Причина: ", 1)[1]
                self.assertTrue(reason.strip())

    def test_invalid_facts_are_rejected(self):
        cases = [
            [],
            {},
            {"search_task": True},
            {"search_task": "3"},
            {"search_task": 3.5},
            {"search_task": 0},
            {"search_task": -1},
        ]

        for facts in cases:
            with self.subTest(facts=facts):
                with self.assertRaises(ValueError):
                    run_expert_system(facts)

    def test_invalid_rule_files_are_rejected(self):
        valid = load_rules()[0]
        cases = [
            "{broken json",
            json.dumps({}),
            json.dumps([]),
            json.dumps([42]),
            json.dumps([{}]),
            json.dumps([dict(valid, search_task=True)]),
            json.dumps([dict(valid, structure="Неизвестная структура")]),
            json.dumps([dict(valid, reason="   ")]),
        ]

        with TemporaryDirectory() as folder:
            path = Path(folder) / "rules.json"

            for content in cases:
                with self.subTest(content=content):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_rules(path)

    def test_added_rule_is_saved_and_used_for_inference(self):
        initial_rules = [load_rules()[0]]
        new_rule = {
            "id": "R100",
            "search_task": 100,
            "task": "Поиск матрицы по имени",
            "structure": "Словарь",
            "recommendation": "Используйте имя матрицы как ключ словаря.",
            "reason": "Уникальное имя позволяет получить матрицу по ключу.",
        }

        with TemporaryDirectory() as folder:
            path = Path(folder) / "rules.json"
            path.write_text(
                json.dumps(initial_rules, ensure_ascii=False),
                encoding="utf-8",
            )

            add_rule(new_rule, path)
            saved_rules = load_rules(path)
            self.assertEqual(saved_rules, initial_rules + [new_rule])

            # Источник правил подменён временным файлом.
            # Сопоставление фактов и формирование ответа выполняются реально.
            with patch(
                "src.expert_system.load_rules",
                side_effect=lambda: load_rules(path),
            ):
                recommendations, explanations = run_expert_system(
                    {"search_task": 100}
                )

            self.assertEqual(
                recommendations,
                ["Словарь: Используйте имя матрицы как ключ словаря."],
            )
            self.assertEqual(len(explanations), 1)
            self.assertTrue(explanations[0].startswith("R100:"))
            self.assertIn(new_rule["reason"], explanations[0])

    def test_duplicate_rule_does_not_change_file(self):
        initial_rules = [load_rules()[0]]
        original = initial_rules[0]
        duplicates = [
            dict(original, search_task=100),
            dict(original, id="R100"),
        ]

        with TemporaryDirectory() as folder:
            path = Path(folder) / "rules.json"
            path.write_text(
                json.dumps(initial_rules, ensure_ascii=False),
                encoding="utf-8",
            )
            before = path.read_bytes()

            for rule in duplicates:
                with self.subTest(rule=rule):
                    with self.assertRaisesRegex(ValueError, "Повторяется"):
                        add_rule(rule, path)
                    self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
