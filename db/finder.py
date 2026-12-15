# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = [
#     "marimo[sql]",
#     "duckdb",
#     "polars",
#     "anthropic",
#     "python-dotenv",
# ]
# ///
"""Babson Bean Café Finder.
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
    import json
    import os

    import duckdb

    return duckdb, json, os


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Babson Bean Café Finder

    Type what you want, such as "I want a coffee under $5" or "I want a cappuccino". The AI step reads your sentence and pulls out a product keyword and an optional max price. The code checks those values, then a parameterized SQL query joins `products` with `nutrition_facts` and returns matches.

    Only products that have a real USDA nutrition match are returned, so this first version does not cover the whole menu.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Set it up once**, as notebook 9 describes: `.env` in the root folder needs `OPENROUTER_API_KEY`, and `.gitignore` needs to list `.env`.
    """)
    return


@app.cell
def _(mo, os):
    _env_file = mo.notebook_dir().parent / ".env"
    _gitignore = mo.notebook_dir().parent / ".gitignore"
    mo.stop(
        not _gitignore.exists() or ".env" not in _gitignore.read_text().split(),
        "Add the line .env to .gitignore in the root folder and commit it.",
    )
    from dotenv import load_dotenv

    # On Render, .env does not exist; OPENROUTER_API_KEY comes from the dashboard instead.
    if _env_file.exists():
        load_dotenv(_env_file, override=True)
    mo.stop(
        not os.environ.get("OPENROUTER_API_KEY"),
        "Set OPENROUTER_API_KEY, either in .env locally or as an environment variable.",
    )
    import anthropic

    MODEL = "deepseek/deepseek-v4.1-flash-1017"
    client = anthropic.Anthropic(
        auth_token=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api",
    )
    "The client is ready."
    return MODEL, client


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The database.** Every query goes through `ask`, which opens `database.duckdb` only to read, runs one query with its parameters, and closes the file again.
    """)
    return


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "database.duckdb"

    def ask(sql, params=None):
        with duckdb.connect(database, read_only=True) as _con:
            return _con.sql(sql, params=params).pl()

    return (ask,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The AI step.** Instructions ask the model for JSON with two keys: `product_keyword`, required, and `max_price`, a number or null. `text_of` reads the reply's text, and `read_json` turns it into a dictionary.
    """)
    return


@app.cell
def _(MODEL, client, json):
    INSTRUCTIONS = (
        "Read what a café customer wrote. Reply with JSON only, with two keys: "
        '"product_keyword", a single word or short phrase for the kind of drink or '
        'food they want, and "max_price", the most they want to pay in dollars as '
        "a number, or null if they do not mention a budget."
    )

    def text_of(model_reply):
        return "".join(block.text for block in model_reply.content if block.type == "text")

    def read_json(text):
        text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        return json.loads(text)

    def ask_for_values(sentence):
        model_reply = client.messages.create(
            model=MODEL,
            max_tokens=300,
            thinking={"type": "disabled"},
            system=INSTRUCTIONS,
            messages=[{"role": "user", "content": sentence}],
        )
        try:
            values = read_json(text_of(model_reply))
        except json.JSONDecodeError:
            return {"not JSON": text_of(model_reply)}
        if not isinstance(values, dict):
            return {"not a JSON object": text_of(model_reply)}
        return values

    return (ask_for_values,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Checking the values.** `product_keyword` must be text. `max_price` must be a number or missing/null; anything else is a problem. `check_values` returns a list of problems, and an empty list means the reply can be used.
    """)
    return


@app.cell
def _():
    def check_values(values):
        problems = []
        keyword = values.get("product_keyword")
        if not isinstance(keyword, str) or keyword.strip() == "":
            problems.append(f"product_keyword is not usable text: {keyword!r}")
        price = values.get("max_price")
        if price is not None:
            if not isinstance(price, int | float) or isinstance(price, bool):
                problems.append(f"max_price is not a number: {price!r}")
            elif price <= 0:
                problems.append(f"max_price is not above zero: {price}")
        return problems

    return (check_values,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The query.** `ILIKE` with `%` matches the keyword anywhere in the product's name or category, case-insensitively. `JOIN` keeps only products that have a nutrition match. Every value from the student's sentence goes in as a `?` parameter, never built into the SQL text.
    """)
    return


@app.cell
def _(ask):
    def find_products(keyword, max_price):
        pattern = "%" + keyword + "%"
        if max_price is None:
            return ask(
                """
                SELECT p.name,
                       p.price,
                       p.category,
                       n.calories,
                       n.sugar_g,
                       n.caffeine_mg,
                       n.serving_size
                FROM products AS p
                JOIN nutrition_facts AS n ON n.product_id = p.product_id
                WHERE p.name ILIKE ? OR p.category ILIKE ?
                ORDER BY p.price
                """,
                [pattern, pattern],
            )
        else:
            return ask(
                """
                SELECT p.name,
                       p.price,
                       p.category,
                       n.calories,
                       n.sugar_g,
                       n.caffeine_mg,
                       n.serving_size
                FROM products AS p
                JOIN nutrition_facts AS n ON n.product_id = p.product_id
                WHERE (p.name ILIKE ? OR p.category ILIKE ?)
                  AND p.price <= ?
                ORDER BY p.price
                """,
                [pattern, pattern, max_price],
            )

    return (find_products,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The whole step.** The sentence goes to the model, the reply is read and checked, and only then do the values reach the query.
    """)
    return


@app.cell
def _(ask_for_values, check_values, find_products):
    def find(sentence):
        values = ask_for_values(sentence)
        problems = check_values(values)
        if problems:
            return "The AI step could not read that: " + "; ".join(problems)
        return find_products(values.get("product_keyword"), values.get("max_price"))

    return (find,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Try it

    Type a sentence and press the button.
    """)
    return


@app.cell
def _(mo):
    sentence_box = mo.ui.text(
        value="I want a coffee under $5",
        label="What are you looking for?",
        full_width=True,
    )
    search_button = mo.ui.run_button(label="Find it")
    mo.vstack([sentence_box, search_button])
    return search_button, sentence_box


@app.cell
def _(find, mo, search_button, sentence_box):
    mo.stop(not search_button.value, "Click the button to search.")
    find(sentence_box.value)
    return


if __name__ == "__main__":
    app.run()
