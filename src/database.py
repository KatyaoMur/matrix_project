"""Запись и чтение результатов расчёта матриц в SQLite."""

import sqlite3
from contextlib import closing
from pathlib import Path

from src.json_exchange import request_dimensions
from src.matrix_sin import build_matrix, count_positive

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(database_path):
    """Открыть базу и включить контроль внешних ключей."""
    db = sqlite3.connect(database_path)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize_database(database_path):
    """Создать таблицы хранилища."""
    with closing(connect(database_path)) as db:
        db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def save_calculation(database_path, rows, columns, tags=()):
    """Рассчитать матрицу и сохранить весь результат одной транзакцией."""
    rows, columns = request_dimensions({"n": rows, "m": columns})
    matrix = build_matrix(rows, columns)

    with closing(connect(database_path)) as db, db:
        cursor = db.execute(
            "INSERT INTO calculations (rows, columns) VALUES (?, ?)",
            (rows, columns),
        )
        calculation_id = cursor.lastrowid

        db.execute(
            "INSERT INTO calculation_results VALUES (?, ?)",
            (calculation_id, count_positive(matrix)),
        )
        db.executemany(
            "INSERT INTO matrix_elements VALUES (?, ?, ?, ?)",
            (
                (calculation_id, i, j, value)
                for i, row in enumerate(matrix, start=1)
                for j, value in enumerate(row, start=1)
            ),
        )

        for tag in sorted(set(tags)):
            db.execute(
                "INSERT INTO tags (name) VALUES (?) ON CONFLICT(name) DO NOTHING",
                (tag,),
            )
            db.execute(
                "INSERT INTO calculation_tags "
                "SELECT ?, id FROM tags WHERE name = ?",
                (calculation_id, tag),
            )

    return calculation_id


def read_calculation(database_path, calculation_id):
    """Прочитать размеры, результат, ячейки и теги расчёта."""
    with closing(connect(database_path)) as db:
        result = db.execute(
            "SELECT c.rows, c.columns, r.positive_count "
            "FROM calculations AS c JOIN calculation_results AS r "
            "ON r.calculation_id = c.id WHERE c.id = ?",
            (calculation_id,),
        ).fetchone()
        if result is None:
            return None

        rows, columns, positive_count = result
        values = db.execute(
            "SELECT value FROM matrix_elements WHERE calculation_id = ? "
            "ORDER BY row_index, column_index",
            (calculation_id,),
        ).fetchall()
        tags = db.execute(
            "SELECT t.name FROM tags AS t "
            "JOIN calculation_tags AS ct ON ct.tag_id = t.id "
            "WHERE ct.calculation_id = ? ORDER BY t.name",
            (calculation_id,),
        ).fetchall()

    matrix = [
        [value for (value,) in values[start:start + columns]]
        for start in range(0, len(values), columns)
    ]
    return {
        "id": calculation_id,
        "rows": rows,
        "columns": columns,
        "positive_count": positive_count,
        "matrix": matrix,
        "tags": [name for (name,) in tags],
    }
