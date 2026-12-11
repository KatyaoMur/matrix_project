"""Выбор структуры хранения данных матричных расчётов."""

from src.knowledge_base import STRUCTURES, add_rule, load_rules


def run_expert_system(facts):
    """Получить рекомендации и объяснения сработавших правил."""
    if not isinstance(facts, dict):
        raise ValueError("Факты должны быть переданы в словаре.")

    search_task = facts.get("search_task")
    if type(search_task) is not int:
        raise ValueError("Номер задачи должен быть целым числом.")

    rules = load_rules()
    recommendations = []
    applied_rules = []

    # Прямой вывод: проверяем условия правил по известным фактам.
    for rule in rules:
        if search_task == rule["search_task"]:
            recommendations.append(
                f'{rule["structure"]}: {rule["recommendation"]}'
            )
            applied_rules.append(
                f'{rule["id"]}: search_task = {search_task}. '
                f'Задача: {rule["task"]}. '
                f'Вывод: {rule["structure"]}. '
                f'Причина: {rule["reason"]}'
            )

    if not recommendations:
        raise ValueError("Выберите номер задачи из меню.")

    calculation = facts.get("calculation")
    if calculation is not None:
        applied_rules.append(
            f'Источник данных: расчёт ID {calculation["id"]} из SQLite; '
            f'размер {calculation["rows"]} x {calculation["columns"]}; '
            f'положительных элементов: {calculation["positive_count"]}.'
        )

    return recommendations, applied_rules


def input_rule():
    """Запросить поля нового продукционного правила."""
    print("\nДобавление правила")
    identifier = input("Идентификатор правила, например R9: ").strip()
    search_task = int(input("Новый номер задачи: "))
    task = input("Описание задачи: ").strip()

    print("\nДоступные структуры:")
    for number, structure in enumerate(STRUCTURES, start=1):
        print(f"{number}. {structure}")

    structure_number = int(input("Номер структуры (1–4): "))
    if not 1 <= structure_number <= len(STRUCTURES):
        raise ValueError("Выберите структуру от 1 до 4.")

    recommendation = input("Рекомендация: ").strip()
    reason = input("Причина выбора структуры: ").strip()

    return {
        "id": identifier,
        "search_task": search_task,
        "task": task,
        "structure": STRUCTURES[structure_number - 1],
        "recommendation": recommendation,
        "reason": reason,
    }


def main():
    """Выбрать задачу поиска или добавить правило через меню."""
    print("=== Экспертная система: структуры данных ===")
    print("Проект: расчёт матриц и хранение истории\n")

    try:
        rules = load_rules()
    except (OSError, ValueError) as error:
        print(f"Ошибка базы знаний: {error}")
        return 1

    for rule in rules:
        print(f'{rule["search_task"]}. {rule["task"]}')

    print("a. Добавить новое правило")
    print("0. Выход")
    choice = input("\nВыберите задачу или действие: ").strip().lower()

    if choice == "0":
        return 0

    if choice == "a":
        try:
            rule = input_rule()
            add_rule(rule)
        except (OSError, ValueError) as error:
            print(f"Ошибка добавления правила: {error}")
            return 1

        print(f'\nПравило {rule["id"]} сохранено в rules.json.')
        print("При следующем запуске новая задача появится в меню.")
        return 0

    try:
        search_task = int(choice)
    except ValueError:
        print("Ошибка: введите номер задачи, a или 0.")
        return 1

    facts = {"search_task": search_task}

    try:
        recommendations, applied_rules = run_expert_system(facts)
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}")
        return 1

    print("\nРекомендация системы:")
    for recommendation in recommendations:
        print(f"-> {recommendation}")

    print("\nОбъяснение решения:")
    for explanation in applied_rules:
        print(f"* {explanation}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
