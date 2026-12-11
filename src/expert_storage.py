"""Применение экспертной системы к сохранённым расчётам SQLite."""

import argparse
import sqlite3
from pathlib import Path

from src.database import read_calculation
from src.expert_system import run_expert_system


DEFAULT_DATABASE = Path(__file__).resolve().parents[1] / "data" / "lab5.sqlite3"


def analyze_calculation(database_path, calculation_id, search_task):
    """Прочитать реальный расчёт и передать его в экспертную систему."""
    path = Path(database_path)

    if not path.is_file():
        raise FileNotFoundError(f"База данных не найдена: {path}")

    if type(calculation_id) is not int or calculation_id <= 0:
        raise ValueError("Идентификатор должен быть положительным целым числом.")

    calculation = read_calculation(path, calculation_id)
    if calculation is None:
        raise ValueError(
            f"Расчёт ID {calculation_id} или его результат не найден."
        )

    # Рабочая память объединяет задачу пользователя и запись из базы.
    facts = {
        "search_task": search_task,
        "calculation": calculation,
    }
    recommendations, applied_rules = run_expert_system(facts)

    return calculation, recommendations, applied_rules


def main():
    """Принять идентификатор расчёта и номер задачи через аргументы."""
    parser = argparse.ArgumentParser(
        description="Выбор структуры данных для расчёта из SQLite."
    )
    parser.add_argument("calculation_id", type=int, help="Идентификатор расчёта")
    parser.add_argument(
        "search_task",
        type=int,
        help="Номер задачи поиска из базы правил",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE,
        help="Путь к базе данных ЛР №5",
    )
    args = parser.parse_args()

    try:
        calculation, recommendations, applied_rules = analyze_calculation(
            args.database,
            args.calculation_id,
            args.search_task,
        )
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"Ошибка: {error}")
        return 1

    print("=== Экспертная система: анализ расчёта из SQLite ===")
    print(f"База данных: {args.database}")
    print(f'Идентификатор: {calculation["id"]}')
    print(f'Размеры: {calculation["rows"]} x {calculation["columns"]}')
    print(f'Положительных элементов: {calculation["positive_count"]}')
    tags = ", ".join(calculation["tags"]) or "нет"
    print(f"Теги: {tags}")
    print(f"Номер задачи поиска: {args.search_task}")

    print("\nРекомендация системы:")
    for recommendation in recommendations:
        print(f"-> {recommendation}")

    print("\nОбъяснение решения:")
    for explanation in applied_rules:
        print(f"* {explanation}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
