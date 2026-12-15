# Babson Bean Café

## The Plan

**Who uses it.** The target user is a Babson student deciding what drink to order at the café. The person outside this course who will try it is Maria, a visiting speaker on campus who is not part of this course, using the product as a café customer.

**What they choose or type, and what they see.** The student types a simple sentence, for example "I want a coffee under $5" or "I want a latte under $5." The product shows a short list of matching drinks, each with its price, category, calories, sugar, and caffeine when the real data source reports it reliably; if caffeine is unavailable, it shows as unavailable rather than a guessed value.

**Real data.** A new `nutrition_facts` table holds real nutrition facts for drinks matching the café's menu items (calories, sugar, caffeine, serving size, FDC ID), pulled from the USDA FoodData Central API (an API key is required and goes in `.env`). The app shows calories, sugar, caffeine, and serving size when those values are available in the USDA source; a value missing from the source stays unavailable/null rather than being invented.

**Which tables hold real data vs. generated data.** `nutrition_facts` holds real data from the USDA FoodData Central API (source above). `products`, `orders`, and `order_lines` hold generated/simulated project data, used to stand in for a café's menu and sales history.

**The join.** The query joins `products` (the café's menu, with price and category) to the new `nutrition_facts` table (matched by product), so the results carry both café information and real nutrition facts.

**The AI step.** The model reads the student's sentence and extracts only two values: `product_keyword` (such as "coffee" or "latte"), which is required, and `max_price`, which is a number or null if the student does not mention a budget. Both "I want a latte" and "I want a latte under $5" are valid inputs. Those values are checked, then passed into the SQL query as parameters with `?`, which searches `products` and returns matching drinks. The recommendation itself comes from the database query, not from the model.

## How to use it

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
