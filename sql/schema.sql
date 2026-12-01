CREATE TABLE IF NOT EXISTS products (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        TEXT    NOT NULL,
    product_id    INTEGER NOT NULL,
    name          TEXT    NOT NULL,
    brand         TEXT,
    category      TEXT    NOT NULL,
    subcategory   TEXT    NOT NULL,
    price         REAL    NOT NULL CHECK (price > 0),
    description   TEXT,
    reviews_count INTEGER NOT NULL DEFAULT 0,
    rating        INTEGER NOT NULL DEFAULT 0 CHECK (rating BETWEEN 0 AND 5),
    url           TEXT    NOT NULL,
    scraped_at    TEXT    NOT NULL,
    UNIQUE (run_id, product_id)
);

CREATE INDEX IF NOT EXISTS idx_products_product_id ON products (product_id);
CREATE INDEX IF NOT EXISTS idx_products_category ON products (category, subcategory);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id      TEXT PRIMARY KEY,
    finished_at TEXT NOT NULL,
    rows_loaded INTEGER NOT NULL
);
