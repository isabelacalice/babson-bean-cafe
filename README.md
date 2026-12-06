# Babson Bean Café

## The Plan

**Who uses it.** The target user is a Babson student choosing a drink or snack at the campus café. The person outside this course who will try it is a visiting speaker on campus, using the product as a café customer.

**What they choose or type, and what they see.** The student types a sentence describing what they want, for example "Something with caffeine, not too sweet, and under $5." The product shows a short list of matching menu items, each with its price, category, calories, sugar and caffeine content.

**Real data.** A new `nutrition_facts` table holds real nutrition facts for foods matching the café's menu items (calories, sugar, caffeine, serving size, FDC ID), pulled from the USDA FoodData Central API (an API key is required and goes in `.env`).

**The join.** The query joins `products` (the café's menu, with price and category) to the new `nutrition_facts` table (matched by product name), so a recommendation can filter on both price/category and nutrition facts together.

**The AI step.** The model reads the student's sentence and turns it into structured preferences: caffeine (yes/no), max price, sugar preference (low/medium/high), and product category if mentioned. Those values are checked, then passed into the SQL query as parameters with `?`. The recommendation itself comes from the database query, not from the model.

## How to use it

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
