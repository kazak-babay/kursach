import csv
from contextlib import closing
from datetime import datetime
from getpass import getpass
from time import perf_counter

import psycopg2
from psycopg2.extras import execute_values

from gen_data import PRODUCT_COUNT, SIZES

BATCH_SIZE = 1000
METHODS = (
    "insert_one",
    "insert_batch",
    "copy",
    "copy_unlogged",
    "copy_index_after",
)


def insert_one(cursor, rows):
    for row in rows:
        cursor.execute("INSERT INTO kursach_bench.sales VALUES (%s, %s, %s, %s)", row)


def insert_batch(cursor, rows):
    execute_values(
        cursor, "INSERT INTO kursach_bench.sales VALUES %s", rows, page_size=BATCH_SIZE
    )


def copy_sales(cursor, filename):
    with open(filename, encoding="utf-8", newline="") as file:
        cursor.copy_expert(
            "COPY kursach_bench.sales FROM STDIN WITH (FORMAT CSV)", file
        )


def run_method(connection, cursor, method, sales_sql, rows, filename):
    if method == "copy_unlogged":
        sales_sql = sales_sql.replace("CREATE TABLE", "CREATE UNLOGGED TABLE", 1)
    cursor.execute(sales_sql)
    index_sql = "CREATE INDEX sales_product_idx ON kursach_bench.sales (product_id)"
    if method != "copy_index_after":
        cursor.execute(index_sql)
    connection.commit()

    start = perf_counter()
    if method == "insert_one":
        insert_one(cursor, rows)
    elif method == "insert_batch":
        insert_batch(cursor, rows)
    else:
        copy_sales(cursor, filename)
    load_end = perf_counter()

    # В последнем варианте учитываем построение индекса в общем времени.
    index_ms = 0.0
    if method == "copy_index_after":
        cursor.execute(index_sql)
        index_ms = (perf_counter() - load_end) * 1000
    connection.commit()
    total_ms = (perf_counter() - start) * 1000
    load_ms = (load_end - start) * 1000

    cursor.execute("SELECT COUNT(*) FROM kursach_bench.sales")
    actual_count = cursor.fetchone()[0]
    if actual_count != len(rows):
        raise RuntimeError(f"{method}: ожидалось {len(rows)}, получено {actual_count}")

    cursor.execute("DROP TABLE kursach_bench.sales")
    connection.commit()
    return actual_count, load_ms, index_ms, total_ms


def measure_all(connection, cursor, sales_sql, volumes, repeats, output_name):
    with open(output_name, "x", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow([
            "method", "rows", "repeat", "loaded_rows",
            "load_ms", "index_ms", "total_ms",
        ])
        print(f"Результаты: {output_name}", flush=True)

        for volume in volumes:
            filename = f"data/sales_{volume}.csv"
            with open(filename, encoding="utf-8", newline="") as file:
                rows = list(csv.reader(file))
            if len(rows) != volume:
                raise ValueError(f"{filename}: ожидалось {volume} строк, получено {len(rows)}")

            for repeat in range(1, repeats + 1):
                for method in METHODS:
                    loaded_rows, load_ms, index_ms, total_ms = run_method(
                        connection, cursor, method, sales_sql, rows, filename
                    )
                    writer.writerow([
                        method, volume, repeat, loaded_rows,
                        f"{load_ms:.3f}", f"{index_ms:.3f}", f"{total_ms:.3f}",
                    ])
                    output.flush()
                    print(f"{volume} строк, прогон {repeat}, {method}: {total_ms:.3f} мс", flush=True)


def run_benchmark(volumes, repeats, mode):
    with open("create_products.sql", encoding="utf-8") as file:
        products_sql = file.read()
    with open("create_sales.sql", encoding="utf-8") as file:
        sales_sql = file.read()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_name = f"results_{mode}_{stamp}.csv"

    connection = psycopg2.connect(
        host="127.0.0.1",
        port=5432,
        dbname="kursach_db",
        user="user_xixi",
        password=getpass("Пароль user_xixi: "),
        connect_timeout=5,
    )
    schema_created = False
    with closing(connection), connection.cursor() as cursor:
        try:
            cursor.execute(products_sql)
            products = [(i, f"Товар {i}") for i in range(1, PRODUCT_COUNT + 1)]
            execute_values(
                cursor, "INSERT INTO kursach_bench.products VALUES %s", products
            )
            connection.commit()
            schema_created = True
            measure_all(connection, cursor, sales_sql, volumes, repeats, output_name)
        except psycopg2.errors.DuplicateSchema:
            raise SystemExit("Схема kursach_bench уже существует. Запуск остановлен.") from None
        finally:
            connection.rollback()
            if schema_created:
                cursor.execute("DROP TABLE IF EXISTS kursach_bench.sales")
                cursor.execute("DROP TABLE kursach_bench.products")
                cursor.execute("DROP SCHEMA kursach_bench")
                connection.commit()


if __name__ == "__main__":
    run_benchmark([10000], 1, "quick")
