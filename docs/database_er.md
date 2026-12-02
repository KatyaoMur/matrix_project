# ER-диаграмма хранилища расчётов матриц

    calculations (1) ── (0..1) calculation_results
    calculation_results (1) ── (N) matrix_elements
    calculations (1) ── (N) calculation_tags (N) ── (1) tags

| Таблица | Поля |
| --- | --- |
| calculations | id (PK), rows, columns, created_at |
| calculation_results | calculation_id (PK, FK), positive_count |
| matrix_elements | calculation_id (PK, FK), row_index (PK), column_index (PK), value |
| tags | id (PK), name (UNIQUE) |
| calculation_tags | calculation_id (PK, FK), tag_id (PK, FK) |
