#!/usr/bin/env python3
import csv
import random
import string
from datetime import datetime, timedelta
from pathlib import Path

try:
    from faker import Faker
    faker_available = True
    fake = Faker()
except Exception:  # pragma: no cover
    faker_available = False
    fake = None

random.seed(42)
BASE_DIR = Path(__file__).parent
OUTPUT_FILES = {
    "customers": "customers.csv",
    "products": "products.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "reviews": "reviews.csv",
}
COUNTRIES = {
    "United States": ["New York", "San Francisco", "Chicago", "Austin", "Seattle"],
    "India": ["Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Chennai"],
    "UK": ["London", "Manchester", "Birmingham", "Leeds", "Bristol"],
    "Canada": ["Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa"],
    "Australia": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide"],
    "Germany": ["Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne"],
}
LOYALTY_STATUSES = ["Bronze", "Silver", "Gold", "Platinum"]
CATEGORY_MAP = {
    "electronics": ["Smartphones", "Laptops", "Audio", "Wearables", "Accessories"],
    "fashion": ["Men", "Women", "Footwear", "Accessories", "Kids"],
    "groceries": ["Pantry", "Beverages", "Snacks", "Organic", "Household"],
    "home": ["Furniture", "Decor", "Kitchen", "Lighting", "Storage"],
    "sports": ["Outdoor", "Fitness", "Team Sports", "Cycling", "Accessories"],
    "beauty": ["Skincare", "Makeup", "Haircare", "Fragrance", "Wellness"],
}
PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Net Banking", "COD"]
ORDER_STATUSES = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]

START_DATE = datetime.now() - timedelta(days=365 * 3)
TODAY = datetime.now()


def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    if delta.days <= 0:
        return start
    rand_days = random.randint(0, delta.days)
    rand_seconds = random.randint(0, 86400 - 1)
    return start + timedelta(days=rand_days, seconds=rand_seconds)


def synthetic_name(idx: int) -> str:
    if faker_available:
        return fake.name()
    first_names = [
        "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Logan",
        "Avery", "Hayden", "Quinn", "Reese", "Sawyer", "Skyler", "Emerson",
    ]
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
        "Davis", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson",
    ]
    return f"{random.choice(first_names)} {random.choice(last_names)}"


def sanitize_for_email(name: str) -> str:
    cleaned = ''.join(ch for ch in name.lower() if ch.isalnum())
    if not cleaned:
        cleaned = 'user'
    suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=3))
    return f"{cleaned}{suffix}"


def generate_customers(num_customers=1000):
    customers = []
    used_emails = set()
    for idx in range(1, num_customers + 1):
        customer_id = f"CUST{idx:04d}"
        name = synthetic_name(idx)
        email_base = sanitize_for_email(name)
        email = f"{email_base}{idx}@example.com"
        # Ensure uniqueness
        while email in used_emails:
            email = f"{email_base}{idx}{random.randint(0, 999)}@example.com"
        used_emails.add(email)
        country = random.choice(list(COUNTRIES.keys()))
        city = random.choice(COUNTRIES[country])
        phone = ''.join(random.choices(string.digits, k=10))
        signup_date = random_date(START_DATE, TODAY)
        loyalty_status = random.choices(LOYALTY_STATUSES, weights=[0.45, 0.3, 0.2, 0.05])[0]
        customers.append({
            "customer_id": customer_id,
            "full_name": name,
            "email": email.lower(),
            "phone": phone,
            "country": country,
            "city": city,
            "signup_date": signup_date.strftime("%Y-%m-%d"),
            "loyalty_status": loyalty_status,
            "signup_dt": signup_date,
        })
    customers.sort(key=lambda c: c["customer_id"])
    return customers


def generate_products(num_products=500):
    products = []
    adjectives = [
        "Premium", "Eco", "Smart", "Classic", "Urban", "Compact", "Advanced",
        "Deluxe", "Essential", "Vibrant", "Active", "Heritage", "Modern", "Fusion",
    ]
    nouns = [
        "Speaker", "Sneakers", "Blender", "Backpack", "Watch", "Lamp", "Helmet",
        "Mixer", "Tablet", "Camera", "Jacket", "Mat", "Set", "Kit", "Chair",
    ]
    categories = list(CATEGORY_MAP.keys())
    for idx in range(1, num_products + 1):
        product_id = f"PROD{idx:04d}"
        category = categories[(idx - 1) % len(categories)]
        sub_category = random.choice(CATEGORY_MAP[category])
        product_name = f"{random.choice(adjectives)} {sub_category} {random.choice(nouns)}"
        price = round(random.uniform(0.5, 2000.0), 2)
        stock_quantity = random.randint(0, 2000)
        rating = round(random.uniform(1.0, 5.0), 1)
        products.append({
            "product_id": product_id,
            "product_name": product_name,
            "category": category,
            "sub_category": sub_category,
            "price": f"{price:.2f}",
            "price_value": price,
            "stock_quantity": stock_quantity,
            "rating": f"{rating:.1f}",
        })
    return products


def allocate_item_counts(num_orders, total_items):
    counts = [1] * num_orders
    remaining = total_items - num_orders
    while remaining > 0:
        idx = random.randrange(num_orders)
        if counts[idx] < 5:
            counts[idx] += 1
            remaining -= 1
    return counts


def generate_orders(customers, num_orders=3000):
    orders = []
    for idx in range(1, num_orders + 1):
        order_id = f"ORD{idx:06d}"
        customer = random.choice(customers)
        order_start = customer["signup_dt"]
        order_date = random_date(order_start, TODAY)
        order_status = random.choices(ORDER_STATUSES, weights=[0.1, 0.15, 0.25, 0.4, 0.1])[0]
        payment_method = random.choice(PAYMENT_METHODS)
        orders.append({
            "order_id": order_id,
            "customer_id": customer["customer_id"],
            "order_date": order_date.strftime("%Y-%m-%d"),
            "order_dt": order_date,
            "order_status": order_status,
            "payment_method": payment_method,
            "total_amount": 0.0,
        })
    orders.sort(key=lambda o: o["order_id"])
    return orders


def generate_order_items(orders, products, total_items=7000):
    product_lookup = {p["product_id"]: p for p in products}
    order_items = []
    counts = allocate_item_counts(len(orders), total_items)
    item_counter = 1
    for order, item_count in zip(orders, counts):
        order_total = 0.0
        for _ in range(item_count):
            item_id = f"ITEM{item_counter:06d}"
            product = random.choice(products)
            quantity = random.randint(1, 5)
            unit_price = product["price_value"]
            total_price = round(quantity * unit_price, 2)
            order_items.append({
                "item_id": item_id,
                "order_id": order["order_id"],
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": f"{unit_price:.2f}",
                "total_price": f"{total_price:.2f}",
            })
            order_total += total_price
            item_counter += 1
        order["total_amount"] = round(order_total, 2)
    return order_items


def generate_reviews(customers, products, num_reviews=2000):
    reviews = []
    review_templates = [
        "Great quality and fast shipping.",
        "Exactly as described, very satisfied.",
        "Solid value for the price.",
        "Could be better, but works fine.",
        "Exceeded expectations, would buy again.",
        "Packaging was neat and delivery was prompt.",
        "Customer support was responsive and helpful.",
        "Design looks sleek and modern.",
        "Performs well for daily use.",
        "Worth recommending to friends.",
    ]
    for idx in range(1, num_reviews + 1):
        review_id = f"REV{idx:06d}"
        customer = random.choice(customers)
        product = random.choice(products)
        rating = random.randint(1, 5)
        review_date = random_date(customer["signup_dt"], TODAY)
        text = random.choice(review_templates)
        extra_sentence = "" if random.random() < 0.5 else " " + random.choice(review_templates)
        reviews.append({
            "review_id": review_id,
            "customer_id": customer["customer_id"],
            "product_id": product["product_id"],
            "rating": rating,
            "review_text": (text + extra_sentence).strip(),
            "review_date": review_date.strftime("%Y-%m-%d"),
        })
    reviews.sort(key=lambda r: r["review_id"])
    return reviews


def write_csv(filename, fieldnames, rows):
    with open(BASE_DIR / filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in fieldnames})


def main():
    customers = generate_customers()
    products = generate_products()
    orders = generate_orders(customers)
    order_items = generate_order_items(orders, products)
    reviews = generate_reviews(customers, products)

    write_csv(
        OUTPUT_FILES["customers"],
        ["customer_id", "full_name", "email", "phone", "country", "city", "signup_date", "loyalty_status"],
        customers,
    )
    write_csv(
        OUTPUT_FILES["products"],
        ["product_id", "product_name", "category", "sub_category", "price", "stock_quantity", "rating"],
        products,
    )
    write_csv(
        OUTPUT_FILES["orders"],
        ["order_id", "customer_id", "order_date", "order_status", "payment_method", "total_amount"],
        orders,
    )
    write_csv(
        OUTPUT_FILES["order_items"],
        ["item_id", "order_id", "product_id", "quantity", "unit_price", "total_price"],
        order_items,
    )
    write_csv(
        OUTPUT_FILES["reviews"],
        ["review_id", "customer_id", "product_id", "rating", "review_text", "review_date"],
        reviews,
    )


if __name__ == "__main__":
    main()
