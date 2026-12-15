"""Generates simulated historical café orders for the project.

Uses the same simple approach as OIM7510/projects/db/make_data.py: a seeded
random generator, plain while loops, and random.choice/random.randint picks.

Run with: uv run python db/make_orders.py
Writes db/data/orders.csv and db/data/order_lines.csv.
"""

import csv
import random
from datetime import date, datetime, timedelta

random.seed(42)

AS_OF_DATE = date(2026, 11, 8)
START_DATE = AS_OF_DATE - timedelta(days=180)
ORDER_COUNT = 1400

DATA_FOLDER = "db/data"


def random_date(start, end):
    days_between = (end - start).days
    offset = random.randint(0, days_between)
    return start + timedelta(days=offset)


# Load the current product catalog so price_charged matches today's prices.
products = []
with open(DATA_FOLDER + "/products.csv", newline="") as f:
    for row in csv.DictReader(f):
        products.append(row)

product_ids = [int(p["product_id"]) for p in products]
price_by_product_id = {int(p["product_id"]): float(p["price"]) for p in products}

channels = ["counter", "app"]

orders = []
order_id = 1
while order_id <= ORDER_COUNT:
    order_date = random_date(START_DATE, AS_OF_DATE)
    order_time = datetime(
        order_date.year, order_date.month, order_date.day,
        random.randint(7, 19), random.randint(0, 59), 0,
    )
    channel = random.choice(channels)
    orders.append({
        "order_id": order_id,
        "member_id": "",
        "ordered_at": order_time.isoformat(sep=" "),
        "channel": channel,
    })
    order_id = order_id + 1

order_lines = []
order_line_id = 1
for order in orders:
    line_count = random.randint(1, 3)
    line_number = 1
    while line_number <= line_count:
        product_id = random.choice(product_ids)
        quantity = random.randint(1, 3)
        order_lines.append({
            "order_line_id": order_line_id,
            "order_id": order["order_id"],
            "product_id": product_id,
            "quantity": quantity,
            "price_charged": price_by_product_id[product_id],
        })
        order_line_id = order_line_id + 1
        line_number = line_number + 1

with open(DATA_FOLDER + "/orders.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["order_id", "member_id", "ordered_at", "channel"])
    writer.writeheader()
    writer.writerows(orders)

with open(DATA_FOLDER + "/order_lines.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["order_line_id", "order_id", "product_id", "quantity", "price_charged"])
    writer.writeheader()
    writer.writerows(order_lines)

print("orders:", len(orders), "order_lines:", len(order_lines))
