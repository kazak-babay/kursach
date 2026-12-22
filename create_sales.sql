-- Пустая таблица продаж создаётся перед каждым замером.
CREATE TABLE kursach_bench.sales (
    id integer PRIMARY KEY,
    sale_date date NOT NULL,
    product_id integer NOT NULL REFERENCES kursach_bench.products(id),
    quantity integer NOT NULL CHECK (quantity > 0)
);
