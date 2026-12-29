"""Create data/shop.db, a fictional online shop. The same seed always gives the same data."""

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "shop.db"
START, END = date(2025, 1, 1), date(2026, 12, 31)

SCHEMA = """
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
    country TEXT NOT NULL, channel TEXT NOT NULL, signup_date TEXT NOT NULL);
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    list_price REAL NOT NULL, unit_cost REAL NOT NULL);
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers,
    order_date TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('completed', 'cancelled')));
CREATE TABLE order_items (
    order_item_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders,
    product_id INTEGER NOT NULL REFERENCES products, quantity INTEGER NOT NULL, unit_price REAL NOT NULL);
CREATE TABLE returns (
    return_id INTEGER PRIMARY KEY, order_item_id INTEGER NOT NULL REFERENCES order_items,
    return_date TEXT NOT NULL, quantity INTEGER NOT NULL, reason TEXT NOT NULL);
CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_items_order ON order_items (order_id);
CREATE INDEX idx_returns_item ON returns (order_item_id);
"""

PRODUCTS = {
    "Kitchen": [("Chef Knife", 64), ("Cast Iron Pan", 48), ("Mixing Bowl Set", 32), ("Coffee Grinder", 79),
                ("Chopping Board", 27), ("Kettle", 55), ("Storage Jars", 24), ("Measuring Scales", 29)],
    "Bedroom": [("Cotton Sheet Set", 85), ("Wool Blanket", 110), ("Pillow Pair", 45), ("Bedside Lamp", 52),
                ("Linen Duvet Cover", 125), ("Laundry Basket", 34)],
    "Garden": [("Pruning Shears", 28), ("Watering Can", 31), ("Garden Chair", 95), ("Planter Trio", 58),
               ("Solar Lights", 42), ("Hand Trowel", 16)],
    "Office": [("Desk Lamp", 49), ("Monitor Stand", 62), ("Notebook Pack", 18), ("Desk Organiser", 26),
               ("Office Chair", 210), ("Whiteboard", 71)],
}
RETURN_RATE = {"Kitchen": 0.04, "Bedroom": 0.09, "Garden": 0.05, "Office": 0.07}
FIRST = "Ada Ben Cara Dev Elif Finn Grace Hugo Isla Jonas Kira Leo Maya Noor Omar Priya Quinn Rosa Sam Tara".split()
LAST = "Archer Bose Clark Diaz Evans Fischer Grant Hughes Iyer Jensen Khan Lopez Moore Novak Olsen Patel".split()
COUNTRIES = [("United States", 45), ("United Kingdom", 25), ("Germany", 12), ("Canada", 10), ("France", 8)]
CHANNELS = [("Search", 35), ("Email", 20), ("Social", 25), ("Referral", 12), ("Direct", 8)]
# How customers behave: share of customers, average days between orders, chance of stopping after an order.
HABITS = [("loyal", 18, 45, 0.03), ("regular", 32, 90, 0.12), ("one_off", 30, 200, 0.75), ("lapsed", 20, 50, 0.30)]
REASONS = [("Changed mind", 40), ("Damaged", 25), ("Wrong item", 15), ("Not as described", 20)]


def pick(rng, options):
    return rng.choices([o[0] for o in options], [o[1] for o in options])[0]


def build(path=OUT):
    rng = random.Random(42)
    path.parent.mkdir(exist_ok=True)
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)

    products = []
    for category, items in PRODUCTS.items():
        for name, price in items:
            products.append((len(products) + 1, name, category, float(price), round(price * rng.uniform(0.4, 0.62), 2)))
    db.executemany("INSERT INTO products VALUES (?,?,?,?,?)", products)
    popularity = [rng.uniform(0.5, 2.0) for _ in products]

    order_id = item_id = return_id = 0
    for customer_id in range(1, 601):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        signup = START + timedelta(days=int(rng.uniform(0, 725)))
        habit = rng.choices(HABITS, [h[1] for h in HABITS])[0]
        db.execute("INSERT INTO customers VALUES (?,?,?,?,?,?)", (
            customer_id, f"{first} {last}", f"{first}.{last}{customer_id}@example.com".lower(),
            pick(rng, COUNTRIES), pick(rng, CHANNELS), signup.isoformat()))

        day = signup + timedelta(days=rng.randint(0, 10))
        while day <= END:
            order_id += 1
            status = "cancelled" if rng.random() < 0.05 else "completed"
            db.execute("INSERT INTO orders VALUES (?,?,?,?)", (order_id, customer_id, day.isoformat(), status))
            basket = {rng.choices(products, popularity)[0] for _ in range(rng.choices([1, 2, 3], [55, 30, 15])[0])}
            for product in sorted(basket):
                item_id += 1
                quantity = rng.choices([1, 2, 3], [75, 18, 7])[0]
                discount = 0.8 if day.month == 11 else rng.choice([1, 1, 1, 0.9])
                db.execute("INSERT INTO order_items VALUES (?,?,?,?,?)",
                           (item_id, order_id, product[0], quantity, round(product[3] * discount, 2)))
                returned = day + timedelta(days=rng.randint(4, 25))
                if status == "completed" and returned <= END and rng.random() < RETURN_RATE[product[2]]:
                    return_id += 1
                    db.execute("INSERT INTO returns VALUES (?,?,?,?,?)",
                               (return_id, item_id, returned.isoformat(), rng.randint(1, quantity), pick(rng, REASONS)))
            if rng.random() < habit[3]:
                break
            gap = max(5, int(rng.gauss(habit[2], habit[2] * 0.35)))
            if day.month in (10, 11):
                gap = max(5, gap // 2)  # customers order more often before the holidays
            day += timedelta(days=gap)
    db.commit()
    db.execute("VACUUM")
    counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("customers", "products", "orders", "order_items", "returns")}
    db.close()
    return counts


if __name__ == "__main__":
    print(build())
