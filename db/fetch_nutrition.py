"""Fetches real nutrition facts for a few café products from USDA FoodData Central.

Each entry in MATCHES was chosen by hand after searching USDA FoodData Central
and reading the result, not by accepting the first search hit. Many café
products had no clear match and are left out on purpose: a plain latte, an
Americano, cold brew, chai latte, Earl Grey, matcha latte, a bagel with cream
cheese, avocado toast, a breakfast sandwich, a fruit cup, and a pumpkin scone.

Run with: uv run python db/fetch_nutrition.py
Writes db/data/nutrition_facts.csv.
"""

import csv
import os

import requests
from dotenv import load_dotenv

load_dotenv(".env", override=True)
api_key = os.environ["USDA_API_KEY"]

# product_id matches db/data/products.csv. serving_grams and serving_text
# come from USDA's own foodPortions for that food.
MATCHES = [
    {"product_id": 1, "fdc_id": 2710375, "serving_grams": 240, "serving_text": "1 cup (8 fl oz)"},
    {"product_id": 3, "fdc_id": 2710472, "serving_grams": 240, "serving_text": "1 cup (8 fl oz)"},
    {"product_id": 6, "fdc_id": 171917, "serving_grams": 245, "serving_text": "1 cup"},
    {"product_id": 9, "fdc_id": 2710517, "serving_grams": 360, "serving_text": "1 small drink (12 fl oz)"},
    {"product_id": 11, "fdc_id": 172765, "serving_grams": 113, "serving_text": "1 medium muffin"},
    {"product_id": 12, "fdc_id": 2707678, "serving_grams": 57, "serving_text": "1 medium croissant"},
    {"product_id": 16, "fdc_id": 2710708, "serving_grams": 507, "serving_text": "1 bottle (16.9 fl oz)"},
    {"product_id": 17, "fdc_id": 169098, "serving_grams": 248, "serving_text": "1 cup"},
    {"product_id": 18, "fdc_id": 167542, "serving_grams": 28, "serving_text": "1 bar (1 oz)"},
]

rows = []
for match in MATCHES:
    reply = requests.get(
        "https://api.nal.usda.gov/fdc/v1/food/" + str(match["fdc_id"]),
        params={"api_key": api_key},
        timeout=10,
    )
    food = reply.json()

    calories_per_100g = None
    sugar_per_100g = None
    caffeine_per_100g = None
    for nutrient in food["foodNutrients"]:
        name = nutrient["nutrient"]["name"]
        unit = nutrient["nutrient"]["unitName"]
        amount = nutrient.get("amount")
        # Only a direct kcal value is used; no unit conversion is done.
        if name == "Energy" and unit == "kcal":
            calories_per_100g = amount
        if name in ["Total Sugars", "Sugars, Total"]:
            sugar_per_100g = amount
        if name == "Caffeine":
            caffeine_per_100g = amount

    grams = match["serving_grams"]

    if calories_per_100g is None:
        calories = None
    else:
        calories = round(calories_per_100g * grams / 100, 2)

    if sugar_per_100g is None:
        sugar_g = None
    else:
        sugar_g = round(sugar_per_100g * grams / 100, 2)

    if caffeine_per_100g is None:
        caffeine_mg = None
    else:
        caffeine_mg = round(caffeine_per_100g * grams / 100, 2)

    rows.append({
        "product_id": match["product_id"],
        "fdc_id": match["fdc_id"],
        "food_name": food["description"],
        "calories": calories,
        "sugar_g": sugar_g,
        "caffeine_mg": caffeine_mg,
        "serving_size": match["serving_text"],
    })
    print(match["product_id"], "|", food["description"], "|", calories, "cal |", sugar_g, "g sugar |", caffeine_mg, "mg caffeine")

fieldnames = ["product_id", "fdc_id", "food_name", "calories", "sugar_g", "caffeine_mg", "serving_size"]
with open("db/data/nutrition_facts.csv", "w", newline="") as csv_file:
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

print(len(rows), "rows written to db/data/nutrition_facts.csv")
