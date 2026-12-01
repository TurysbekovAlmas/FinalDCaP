import sqlite3

from src import config

QUERIES = [
    ("Rows per run", "SELECT run_id, rows_loaded, finished_at FROM pipeline_runs ORDER BY finished_at"),
    ("Products per subcategory", "SELECT category, subcategory, COUNT(*) AS n, ROUND(AVG(price), 2) AS avg_price FROM products GROUP BY category, subcategory"),
    ("Sample rows", "SELECT product_id, name, brand, price, reviews_count, rating FROM products ORDER BY id DESC LIMIT 10"),
]


def main():
    connection = sqlite3.connect(config.DB_PATH)
    try:
        for title, query in QUERIES:
            print(f"\n{title}")
            cursor = connection.execute(query)
            print(" | ".join(column[0] for column in cursor.description))
            for row in cursor.fetchall():
                print(" | ".join(str(value) for value in row))
        total = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        print(f"\nTotal rows in products: {total}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
