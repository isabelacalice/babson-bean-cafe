# Babson Bean Café

## The Plan

**Who uses it.** The target user is a Babson student deciding what drink to order at the café. The person outside this course who tried it is Sri Turlapati, who is not part of this course, using the product as a café customer.

**What they choose or type, and what they see.** The student types a simple sentence, for example "I want a coffee under $5" or "I want a latte under $5." The Finder returns matching products, each with its price and category. Nutrition facts are shown separately, in a "Nutrition at a Glance" section, only for the menu items with a reliable match in the real USDA data.

**Real data.** A new `nutrition_facts` table holds real nutrition facts for drinks matching the café's menu items (calories, sugar, caffeine, serving size, FDC ID), pulled from the USDA FoodData Central API (https://fdc.nal.usda.gov/, an API key is required and goes in `.env`). The app shows calories, sugar, caffeine, and serving size when those values are available in the USDA source; a value missing from the source stays unavailable/null rather than being invented.

**Which tables hold real data vs. generated data.** `nutrition_facts` holds real data from the USDA FoodData Central API (source above). `products`, `orders`, and `order_lines` hold generated/simulated project data, used to stand in for a café's menu and sales history.

**The join.** The query joins `products` (the café's menu, with price and category) to the new `nutrition_facts` table (matched by product), so the results carry both café information and real nutrition facts.

**The AI step.** The model reads the student's sentence and extracts only two values: `product_keyword` (such as "coffee" or "latte"), which is required, and `max_price`, which is a number or null if the student does not mention a budget. Both "I want a latte" and "I want a latte under $5" are valid inputs. The model does not write SQL and does not rank or pick the final recommendation; it only extracts those two values, which are checked and then passed into the SQL query as parameters with `?`. The database query does the matching and returns the products.

## How to use it

The product's link: https://babson-bean-cafe-amvi.onrender.com/

A café customer types a sentence about what they want, such as `"tea"` or `"coffee under $5"`, and the page shows matching drinks, this week's most-ordered coffees, the full menu, options under $5, and nutrition facts for the menu items with a real USDA match.

To run it locally instead:

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run db/finder.py`

## The person who tried it

Sri Turlapati, who is not in this course, tried the deployed product on Render (https://babson-bean-cafe-amvi.onrender.com/). She searched for `"tea"` in the café finder, and the product returned the five tea options on the menu: Green Tea, Earl Grey, Chai Latte, Iced Tea, and Matcha Latte.

## How I know these numbers are right

The ["Budget-Friendly Picks" cell](https://github.com/isabelacalice/babson-bean-cafe/blob/e9ee7201ecc355198fb977ccab2412ef2eed7bda/db/finder.py#L386-L399) shows every available product priced under $5, and a customer sees the line "**14** options available under $5" directly above that table. The SQL query itself returns 14 products, the count is read off that same result with `.height` (a polars attribute taught in [notebooks/10-machine-learning.py](../OIM7510/notebooks/10-machine-learning.py) line 787), and nothing is hardcoded. I recomputed the same count in plain Python, with a loop over `products.csv` instead of SQL:

```python
import csv

with open("db/data/products.csv") as f:
    products = list(csv.DictReader(f))

count = 0
for product in products:
    if product["is_available"] == "True" and float(product["price"]) < 5:
        count = count + 1

count
```

Both give 14. The SQL query's `WHERE p.is_available AND p.price < 5` and the Python loop's `if` check the same two conditions, so the number displayed to the customer, the SQL result, and the independent Python count all agree: 14.

## Your SQL join and your AI step

**The join.** The ["Nutrition at a Glance" cell](https://github.com/isabelacalice/babson-bean-cafe/blob/f543867c29c933246d4275ff79df9d35f7b4ede8/db/finder.py#L305-L316) in `db/finder.py` joins `products` to `nutrition_facts` on `product_id`, so a customer sees a menu item's name beside its real USDA calories, sugar and caffeine:

```sql
SELECT p.name AS "Product", n.calories AS "Calories", n.sugar_g AS "Sugar (g)", n.caffeine_mg AS "Caffeine (mg)"
FROM products AS p
JOIN nutrition_facts AS n ON n.product_id = p.product_id
ORDER BY p.category, p.price
```

**The AI step.** The [`ask_for_values` cell](https://github.com/isabelacalice/babson-bean-cafe/blob/f543867c29c933246d4275ff79df9d35f7b4ede8/db/finder.py#L94-L126) in `db/finder.py` sends the customer's sentence to a model and asks it to pull out `product_keyword` and `max_price` as JSON. The product needs this step because a customer types in their own words ("I want something cheap and sweet"), not in the column names or categories the database uses, so a model turns that sentence into values a SQL query can filter on.

## The verification question

While building the ["Customer Favorites This Week" cells](https://github.com/isabelacalice/babson-bean-cafe/blob/f543867c29c933246d4275ff79df9d35f7b4ede8/db/finder.py#L220-L246), the agent's first draft of the query used `INTERVAL 7 DAY` to get a 7-day window ending on `as_of`. I did not accept that as-is: subtracting 7 days from `as_of` and keeping both endpoints gives November 1 through November 8, which is 8 calendar dates, one too many. I asked the agent to verify the definition of the window against the course's date-logic examples before committing anything, and we changed it to `INTERVAL 6 DAY`. I checked this with `date_diff('day', as_of - INTERVAL 6 DAY, as_of) + 1`, which gives 7, and the window is November 2 through November 8 — exactly 7 calendar dates, as the comment above the cell now states. The corrected query is what the deployed cell runs today.

As an additional note: I also tested the AI step with a sentence it was not designed around, `"a snack, not a drink, around three bucks"`. The model returned `{"product_keyword": "snack", "max_price": 3}`, which looked reasonable, but the search for `"snack"` returned zero rows: the `products` table has no category called "snack", only `coffee`, `tea`, `food` and `other`. I found this by running the [`find_products` cell](https://github.com/isabelacalice/babson-bean-cafe/blob/f543867c29c933246d4275ff79df9d35f7b4ede8/db/finder.py#L147-L178) as `find_products("snack", 3)` directly against `database.duckdb` and seeing an empty result. I identified this limitation and documented it here, rather than expanding the AI step's scope this late in the project.

## Going further

The bar for this project is one table of real data, one join of two tables, an interface, an AI step and a link on Render. I went past that bar by building two simulated tables, `orders` and `order_lines`, from scratch (in `db/make_orders.py`, 1,400 orders and about 2,800 order lines over a 180-day window), rather than stopping at a single real/generated pair of tables. The "Customer Favorites This Week" section runs a SQL query that joins three tables, not two: `order_lines`, `orders` and `products`, grouping and summing quantities to rank coffees dynamically, with ties broken alphabetically for a stable order. That ranking is a second, independent join beyond the one `products`/`nutrition_facts` join the bar requires, and it turns a static menu into something that reflects simulated customer behavior.
