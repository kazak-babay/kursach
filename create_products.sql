-- Схема и справочник создаются один раз при запуске.
CREATE SCHEMA kursach_bench;

CREATE TABLE kursach_bench.products (
    id integer PRIMARY KEY,
    name text NOT NULL
);
