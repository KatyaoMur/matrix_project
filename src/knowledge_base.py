"""Чтение и проверка внешней базы правил экспертной системы."""

import json
from pathlib import Path


RULES_PATH = Path(__file__).resolve().parents[1] / "rules.json"
STRUCTURES = ("Список", "Словарь", "Дерево", "Граф")


def validate_rules(rules):
    """Проверить структуру правил и отсутствие повторяющихся условий."""
    if not isinstance(rules, list) or not rules:
        raise ValueError("База знаний должна быть непустым списком правил.")

    identifiers = set()
    tasks = set()
    text_fields = ("id", "task", "structure", "recommendation", "reason")

    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError("Каждое правило должно быть словарём.")

        for field in text_fields:
            value = rule.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Поле {field} должно быть непустой строкой.")

        search_task = rule.get("search_task")
        if type(search_task) is not int or search_task <= 0:
            raise ValueError("Номер задачи должен быть положительным целым числом.")

        if rule["structure"] not in STRUCTURES:
            raise ValueError("Неизвестная структура данных в правиле.")

        if rule["id"] in identifiers:
            raise ValueError(f'Повторяется идентификатор правила: {rule["id"]}.')

        if search_task in tasks:
            raise ValueError(f"Повторяется номер задачи: {search_task}.")

        identifiers.add(rule["id"])
        tasks.add(search_task)


def load_rules(path=RULES_PATH):
    """Прочитать JSON и проверить базу знаний перед использованием."""
    content = Path(path).read_text(encoding="utf-8")
    rules = json.loads(content)
    validate_rules(rules)
    return rules


def add_rule(rule, path=RULES_PATH):
    """Проверить новое правило и сохранить дополненную базу знаний."""
    rules = load_rules(path)
    updated_rules = rules + [rule]

    # Проверка выполняется до записи, включая поиск повторов.
    validate_rules(updated_rules)

    content = json.dumps(updated_rules, ensure_ascii=False, indent=2)
    Path(path).write_text(content + "\n", encoding="utf-8")
