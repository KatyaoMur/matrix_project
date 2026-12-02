CREATE TABLE IF NOT EXISTS calculations (
    id INTEGER PRIMARY KEY,
    rows INTEGER NOT NULL CHECK (rows > 0),
    columns INTEGER NOT NULL CHECK (columns > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS calculation_results (
    calculation_id INTEGER PRIMARY KEY,
    positive_count INTEGER NOT NULL CHECK (positive_count >= 0),
    FOREIGN KEY (calculation_id) REFERENCES calculations (id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS matrix_elements (
    calculation_id INTEGER NOT NULL,
    row_index INTEGER NOT NULL CHECK (row_index >= 1),
    column_index INTEGER NOT NULL CHECK (column_index >= 1),
    value REAL NOT NULL CHECK (value BETWEEN -1.0 AND 1.0),
    PRIMARY KEY (calculation_id, row_index, column_index),
    FOREIGN KEY (calculation_id) REFERENCES calculation_results (calculation_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0)
);

CREATE TABLE IF NOT EXISTS calculation_tags (
    calculation_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    PRIMARY KEY (calculation_id, tag_id),
    FOREIGN KEY (calculation_id) REFERENCES calculations (id)
        ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags (id)
        ON DELETE CASCADE
);
