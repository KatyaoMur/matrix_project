"""Выбор структуры хранения данных матричных расчётов."""

RULES = [
    {
        "id": "R1",
        "search_task": 1,
        "task": "Последовательный просмотр элементов матрицы",
        "structure": "Список",
        "recommendation": (
            "Используйте вложенный список: каждая строка матрицы "
            "содержит список элементов."
        ),
    },
    {
        "id": "R2",
        "search_task": 2,
        "task": "Доступ к элементу по номеру строки и столбца",
        "structure": "Список",
        "recommendation": (
            "Используйте вложенный список и доступ matrix[i][j]. "
            "Индексы списка Python начинаются с нуля."
        ),
    },
    {
        "id": "R3",
        "search_task": 3,
        "task": "Поиск расчёта по уникальному идентификатору",
        "structure": "Словарь",
        "recommendation": (
            "Используйте словарь: ключ — идентификатор расчёта, "
            "значение — запись расчёта."
        ),
    },
    {
        "id": "R4",
        "search_task": 4,
        "task": "Поиск расчётов по тегу",
        "structure": "Словарь",
        "recommendation": (
            "Используйте словарь: ключ — тег, "
            "значение — список расчётов с этим тегом."
        ),
    },
    {
        "id": "R5",
        "search_task": 5,
        "task": "Поиск по диапазону числа положительных элементов",
        "structure": "Дерево",
        "recommendation": (
            "Используйте сбалансированное дерево поиска. "
            "Ключ — число положительных элементов, "
            "значение — список расчётов с таким числом."
        ),
    },
    {
        "id": "R6",
        "search_task": 6,
        "task": "Организация расчётов по вложенным категориям",
        "structure": "Дерево",
        "recommendation": (
            "Используйте дерево категорий: дочерние узлы "
            "представляют вложенные категории и расчёты."
        ),
    },
    {
        "id": "R7",
        "search_task": 7,
        "task": "Хранение произвольных связей между расчётами",
        "structure": "Граф",
        "recommendation": (
            "Используйте граф в виде списка смежности: "
            "идентификатор расчёта связан со списком соседних расчётов."
        ),
    },
    {
        "id": "R8",
        "search_task": 8,
        "task": "Поиск цепочки связей между двумя расчётами",
        "structure": "Граф",
        "recommendation": (
            "Используйте граф и обход в ширину для поиска пути "
            "с минимальным числом переходов. Рёбра не имеют весов."
        ),
    },
]


def run_expert_system(facts):
    """Проверить исходный факт и применить подходящие правила."""
    if not isinstance(facts, dict):
        raise ValueError("Факты должны быть переданы в словаре.")

    search_task = facts.get("search_task")
    if type(search_task) is not int:
        raise ValueError("Номер задачи должен быть целым числом.")

    recommendations = []

    # Прямой вывод: от выбранной задачи к рекомендации.
    for rule in RULES:
        if search_task == rule["search_task"]:
            recommendations.append(
                f'{rule["structure"]}: {rule["recommendation"]}'
            )

    if not recommendations:
        raise ValueError("Выберите номер задачи от 1 до 8.")

    return recommendations


def main():
    """Запросить задачу пользователя и вывести рекомендацию."""
    print("=== Экспертная система: структуры данных ===")
    print("Проект: расчёт матриц и хранение истории\n")

    for rule in RULES:
        print(f'{rule["search_task"]}. {rule["task"]}')

    try:
        search_task = int(input("\nВыберите задачу (1–8): "))
    except ValueError:
        print("Ошибка: номер задачи должен быть целым числом.")
        return 1

    # Рабочая память текущего запуска.
    facts = {"search_task": search_task}

    try:
        recommendations = run_expert_system(facts)
    except ValueError as error:
        print(f"Ошибка: {error}")
        return 1

    print("\nРекомендация системы:")
    for recommendation in recommendations:
        print(f"-> {recommendation}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
