# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = [
#     "marimo[sql]",
#     "duckdb",
#     "polars",
#     "altair",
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

    import altair as alt
    import duckdb

    return alt, duckdb, json, os


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Babson Bean Café ☕
    **Find the right pick for your mood and budget.**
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
    ## What are you in the mood for today?
    Try: `"coffee under $5"`, `"a cappuccino"`, or `"tea"`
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


@app.cell
def _(ask):
    def find_products(keyword, max_price):
        pattern = "%" + keyword + "%"
        if max_price is None:
            return ask(
                """
                SELECT p.name AS "Product",
                       p.price AS "Price",
                       p.category AS "Category"
                FROM products AS p
                WHERE p.name ILIKE ? OR p.category ILIKE ?
                ORDER BY p.price
                """,
                [pattern, pattern],
            )
        else:
            return ask(
                """
                SELECT p.name AS "Product",
                       p.price AS "Price",
                       p.category AS "Category"
                FROM products AS p
                WHERE (p.name ILIKE ? OR p.category ILIKE ?)
                  AND p.price <= ?
                ORDER BY p.price
                """,
                [pattern, pattern, max_price],
            )

    return (find_products,)


@app.cell
def _(ask_for_values, check_values, find_products):
    def find(sentence):
        values = ask_for_values(sentence)
        problems = check_values(values)
        if problems:
            return "The AI step could not read that: " + "; ".join(problems)
        return find_products(values.get("product_keyword"), values.get("max_price"))

    return (find,)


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


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Menu at a Glance
    """)
    return


@app.cell
def _(ask):
    menu_items_count = ask("SELECT count(*) AS c FROM products WHERE is_available")["c"][0]
    category_count = ask(
        "SELECT count(DISTINCT category) AS c FROM products WHERE is_available"
    )["c"][0]
    usda_match_count = ask("SELECT count(*) AS c FROM nutrition_facts")["c"][0]
    return category_count, menu_items_count, usda_match_count


@app.cell
def _(ask):
    under5_result = ask("""
        SELECT p.name AS "Product",
               p.price AS "Price"
        FROM products AS p
        WHERE p.is_available AND p.price < 5
        ORDER BY p.price
    """)
    return (under5_result,)


@app.cell
def _(ask):
    # The 7th calendar day back from as_of, so the window holds exactly 7 dates.
    as_of = ask("SELECT max(ordered_at)::DATE AS as_of FROM orders")["as_of"][0]
    return (as_of,)


@app.cell
def _(as_of, ask):
    favorites_result = ask(
        """
        SELECT p.name AS name,
               sum(ol.quantity) AS units
        FROM order_lines AS ol
        JOIN orders AS o ON o.order_id = ol.order_id
        JOIN products AS p ON p.product_id = ol.product_id
        WHERE p.category = 'coffee'
          AND o.ordered_at >= ? - INTERVAL 6 DAY
        GROUP BY p.name
        ORDER BY units DESC, p.name
        LIMIT 5
        """,
        [as_of],
    )
    return (favorites_result,)


@app.cell
def _(
    category_count,
    favorites_result,
    menu_items_count,
    mo,
    under5_result,
    usda_match_count,
):
    mo.vstack([
        mo.md(f"**{menu_items_count}**\n\nMenu Items\n\n*Across {category_count} categories*"),
        mo.md(f"**{under5_result.height}**\n\nUnder $5\n\n*Budget-friendly options*"),
        mo.md(f"**{usda_match_count}**\n\nUSDA Matches\n\n*Real nutrition matches*"),
        mo.md(
            f"**{favorites_result.height}**\n\nCustomer Favorites\n\n*Latest simulated week*"
        ),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Customer Favorites This Week ☕
    *Based on simulated café orders.*
    """)
    return


@app.cell
def _(favorites_result, mo):
    _lines = []
    _rank = 1
    for _row in favorites_result.iter_rows(named=True):
        _lines.append(f"{_rank}. {_row['name']}")
        _rank = _rank + 1
    mo.md("\n".join(_lines))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Caffeine Guide ⚡
    *Compare caffeine levels before you choose.*
    """)
    return


@app.cell
def _(ask):
    caffeine_result = ask("""
        SELECT p.name AS "Product",
               n.caffeine_mg AS "Caffeine (mg)"
        FROM products AS p
        JOIN nutrition_facts AS n ON n.product_id = p.product_id
        WHERE n.caffeine_mg > 0
        ORDER BY n.caffeine_mg DESC
    """)
    return (caffeine_result,)


@app.cell
def _(alt, caffeine_result, mo):
    mo.ui.altair_chart(
        caffeine_result.plot.bar(
            y=alt.Y("Product", sort="-x", title="Product"),
            x=alt.X("Caffeine (mg)", title="Caffeine (mg)"),
        ).properties(title="Caffeine by menu item")
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Explore the Menu
    *Browse café options by category.*
    """)
    return


@app.cell
def _(ask):
    menu_result = ask("""
        SELECT p.name AS "Product",
               p.category AS "Category",
               p.price AS "Price"
        FROM products AS p
        WHERE p.is_available
        ORDER BY p.category, p.price
    """)
    return (menu_result,)


@app.cell
def _(menu_result, mo):
    _icon_by_category = {
        "coffee": "☕ Coffee",
        "tea": "🍵 Tea",
        "food": "🥐 Food",
        "other": "🥤 Other",
    }
    _blocks = []
    for _category, _label in _icon_by_category.items():
        _lines = [f"**{_label}**"]
        for _row in menu_result.iter_rows(named=True):
            if _row["Category"] == _category:
                _lines.append(f"{_row['Product']} — ${_row['Price']:.2f}")
        _blocks.append(mo.md("\n\n".join(_lines)))
    mo.vstack(_blocks)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""## Budget-Friendly Picks 💚""")
    return


@app.cell
def _(mo, under5_result):
    _lines = []
    for _row in under5_result.iter_rows(named=True):
        _lines.append(f"{_row['Product']} — ${_row['Price']:.2f}")
    mo.vstack([
        mo.md(f"**{under5_result.height}** options available under $5"),
        mo.md("\n\n".join(_lines)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Nutrition at a Glance
    *Nutrition information is based on matched USDA FoodData Central entries.*
    """)
    return


@app.cell
def _(ask):
    ask("""
        SELECT p.name AS "Product",
               n.calories AS "Calories",
               n.sugar_g AS "Sugar (g)",
               n.caffeine_mg AS "Caffeine (mg)"
        FROM products AS p
        JOIN nutrition_facts AS n ON n.product_id = p.product_id
        ORDER BY p.category, p.price
    """)
    return


if __name__ == "__main__":
    app.run()
