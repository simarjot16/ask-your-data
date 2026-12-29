"""What the database contains, in words a model and a person can both use.

The business rules matter most. "Revenue" can mean several things, so it is defined once here.
"""

TABLES: dict[str, dict] = {
    "customers": {
        "about": "One row per customer.",
        "columns": {
            "customer_id": "primary key",
            "name": "full name; two customers can share a name",
            "country": "United States, United Kingdom, Germany, Canada or France",
            "channel": "how the customer found the shop: Search, Email, Social, Referral or Direct",
            "signup_date": "YYYY-MM-DD",
        },
    },
    "products": {
        "about": "One row per product.",
        "columns": {
            "product_id": "primary key",
            "name": "product name",
            "category": "Kitchen, Bedroom, Garden or Office",
            "list_price": "current full price in USD",
            "unit_cost": "cost to the shop in USD",
        },
    },
    "orders": {
        "about": "One row per order.",
        "columns": {
            "order_id": "primary key",
            "customer_id": "links to customers",
            "order_date": "YYYY-MM-DD",
            "status": "'completed' or 'cancelled'",
        },
    },
    "order_items": {
        "about": "One row per product in an order.",
        "columns": {
            "order_item_id": "primary key",
            "order_id": "links to orders",
            "product_id": "links to products",
            "quantity": "units ordered",
            "unit_price": "price paid per unit in USD, after any discount",
        },
    },
    "returns": {
        "about": "One row per return. An order item can be partly returned.",
        "columns": {
            "return_id": "primary key",
            "order_item_id": "links to order_items",
            "return_date": "YYYY-MM-DD",
            "quantity": "units returned",
            "reason": "Changed mind, Damaged, Wrong item or Not as described",
        },
    },
}

# Never readable, whatever SQL is written. The database guard enforces this.
BLOCKED_COLUMNS = {("customers", "email")}

RULES = [
    "Data runs from 2025-01-01 to 2026-12-31. Treat 2026-12-31 as today.",
    "Exclude cancelled orders unless the question is about cancellations.",
    "Revenue means quantity * order_items.unit_price, before returns.",
    "Net revenue means revenue minus returned units at the price paid.",
    "Average order value means revenue divided by the number of orders.",
    "Return rate means units returned divided by units sold.",
    "A repeat customer has two or more orders.",
    "Join returns through a subquery totalled by order_item_id, so sales are not counted twice.",
    "Group people by customer_id, not name.",
]


def describe() -> str:
    lines = ["SQLite database for an online shop.", ""]
    for table, info in TABLES.items():
        lines.append(f"{table}: {info['about']}")
        lines += [f"  - {column}: {about}" for column, about in info["columns"].items()]
    lines += ["", "Business rules:"] + [f"- {rule}" for rule in RULES]
    return "\n".join(lines)
