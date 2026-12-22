import csv
import os
import random
from datetime import date, timedelta


SIZES = [10000, 100000, 500000]
PRODUCT_COUNT = 1000
START_DATE = date(2025, 1, 1)


def write_sales(row_count):
    random.seed(42)
    filename = f"data/sales_{row_count}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        for sale_id in range(1, row_count + 1):
            sale_date = START_DATE + timedelta(days=random.randint(0, 364))
            product_id = random.randint(1, PRODUCT_COUNT)
            quantity = random.randint(1, 10)
            writer.writerow([sale_id, sale_date.isoformat(), product_id, quantity])
    print(f"Готово: {filename}")


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    for size in SIZES:
        write_sales(size)
