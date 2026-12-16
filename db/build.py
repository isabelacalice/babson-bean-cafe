# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = [
#     "marimo[sql]",
#     "duckdb",
#     "polars",
# ]
# ///
"""Builds the Babson Bean Café Finder database.
"""

import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium", sql_output="polars")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    import duckdb
    import polars as pl

    return duckdb, pl


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Babson Bean Café Finder Database — The Build

    This notebook builds `database.duckdb` from nothing every time it runs, from the CSV files in `data/`.

    `products` comes from the Babson Bean Café database project. `nutrition_facts` is new, and holds real nutrition data from USDA FoodData Central once `fetch_nutrition.py` has loaded it into `data/nutrition_facts.csv`; until then, it is created empty. `orders` and `order_lines` come from `make_orders.py`, which simulates past sales for the "Most Ordered Coffees" section.
    """)
    return


@app.cell
def _(mo, pl):
    _data_folder = mo.notebook_dir() / "data"
    products_rows = pl.read_csv(_data_folder / "products.csv")

    _nutrition_file = _data_folder / "nutrition_facts.csv"
    if not _nutrition_file.exists():
        _nutrition_file.write_text(
            "product_id,fdc_id,food_name,serving_size,calories,protein_g,"
            "carbohydrates_g,total_fat_g,sugar_g,sodium_mg,caffeine_mg\n"
        )
    nutrition_facts_rows = pl.read_csv(_nutrition_file, null_values=[""])

    orders_rows = pl.read_csv(_data_folder / "orders.csv", null_values=[""])
    order_lines_rows = pl.read_csv(_data_folder / "order_lines.csv")
    return nutrition_facts_rows, order_lines_rows, orders_rows, products_rows


@app.cell
def _(duckdb, mo, nutrition_facts_rows, order_lines_rows, orders_rows, products_rows):
    _file = mo.notebook_dir() / "database.duckdb"
    _file.unlink(missing_ok=True)

    with duckdb.connect(_file) as _con:
        _con.execute("""
            CREATE TABLE products (
                product_id   INTEGER PRIMARY KEY,
                name         VARCHAR NOT NULL,
                category     VARCHAR NOT NULL CHECK (category IN ('coffee', 'tea', 'food', 'other')),
                price        DECIMAL(10,2) NOT NULL CHECK (price > 0),
                cost         DECIMAL(10,2) NOT NULL CHECK (cost >= 0),
                is_available BOOLEAN NOT NULL,
                CHECK (price >= cost)
            )
        """)
        _con.execute("""
            CREATE TABLE nutrition_facts (
                product_id       INTEGER PRIMARY KEY REFERENCES products(product_id),
                fdc_id           INTEGER,
                food_name        VARCHAR,
                serving_size     VARCHAR,
                calories         DECIMAL(10,2),
                protein_g        DECIMAL(10,2),
                carbohydrates_g  DECIMAL(10,2),
                total_fat_g      DECIMAL(10,2),
                sugar_g          DECIMAL(10,2),
                sodium_mg        DECIMAL(10,2),
                caffeine_mg      DECIMAL(10,2)
            )
        """)
        # member_id has no members table here, so it is kept as plain data, not a foreign key.
        _con.execute("""
            CREATE TABLE orders (
                order_id   INTEGER PRIMARY KEY,
                member_id  INTEGER,
                ordered_at TIMESTAMP NOT NULL,
                channel    VARCHAR NOT NULL CHECK (channel IN ('counter', 'app'))
            )
        """)
        _con.execute("""
            CREATE TABLE order_lines (
                order_line_id INTEGER PRIMARY KEY,
                order_id      INTEGER NOT NULL REFERENCES orders(order_id),
                product_id    INTEGER NOT NULL REFERENCES products(product_id),
                quantity      INTEGER NOT NULL CHECK (quantity > 0),
                price_charged DECIMAL(10,2) NOT NULL CHECK (price_charged >= 0)
            )
        """)

        _con.execute("INSERT INTO products SELECT * FROM products_rows")
        _con.execute("INSERT INTO nutrition_facts SELECT * FROM nutrition_facts_rows")
        _con.execute("INSERT INTO orders SELECT * FROM orders_rows")
        _con.execute("INSERT INTO order_lines SELECT * FROM order_lines_rows")

    database = _file
    database.name
    return (database,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Every other cell asks through `ask`.** It opens the file only to read, runs one query, hands back the result as a table, and closes the file again.
    """)
    return


@app.cell
def _(database, duckdb):
    def ask(sql):
        with duckdb.connect(database, read_only=True) as _con:
            return _con.sql(sql).pl()

    return (ask,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Row Counts

    *Expected: 20 products. `nutrition_facts` is 0 until the USDA fetch step runs. `orders` and `order_lines` are the copied simulated data.*
    """)
    return


@app.cell
def _(ask):
    ask("""
        SELECT 'products' AS table_name, count(*) AS rows FROM products
        UNION ALL SELECT 'nutrition_facts', count(*) FROM nutrition_facts
        UNION ALL SELECT 'orders', count(*) FROM orders
        UNION ALL SELECT 'order_lines', count(*) FROM order_lines
    """)
    return


if __name__ == "__main__":
    app.run()
