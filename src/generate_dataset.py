"""
Generate a realistic Food Delivery dataset (raw) with controlled data-quality issues
for testing cleaning, deduplication, missing ratings, and extreme delivery-time handling.

Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "food_delivery_orders_raw.csv"

RESTAURANTS = [
    ("REST_001", "Spice Garden Kitchen", "Bengaluru", "North Indian", 4.6, 16),
    ("REST_002", "Biryani Darbar", "Hyderabad", "Biryani", 4.7, 18),
    ("REST_003", "Coastal Curry House", "Mumbai", "Seafood", 4.5, 20),
    ("REST_004", "Dosa Plaza Express", "Chennai", "South Indian", 4.8, 12),
    ("REST_005", "Tandoor Flames", "Delhi", "North Indian", 4.3, 19),
    ("REST_006", "Wok & Roll", "Bengaluru", "Chinese", 4.4, 15),
    ("REST_007", "Pizza Craft Studio", "Pune", "Italian", 4.6, 17),
    ("REST_008", "Royal Mughlai", "Delhi", "Mughlai", 4.1, 24),
    ("REST_009", "Green Bowl Salads", "Mumbai", "Healthy", 4.7, 11),
    ("REST_010", "Noodle Nation", "Hyderabad", "Asian", 4.2, 16),
    ("REST_011", "Saffron Table", "Bengaluru", "North Indian", 4.8, 14),
    ("REST_012", "Bombay Pav Bhaji Co.", "Mumbai", "Street Food", 4.5, 13),
    ("REST_013", "Madras Filter Cafe", "Chennai", "South Indian", 4.6, 10),
    ("REST_014", "Deccan Spice Route", "Hyderabad", "Biryani", 4.0, 25),
    ("REST_015", "Punjabi Tadka Hub", "Pune", "North Indian", 4.3, 18),
    ("REST_016", "Kebab Central", "Delhi", "Mughlai", 3.9, 26),
    ("REST_017", "Pasta & Co.", "Bengaluru", "Italian", 4.5, 16),
    ("REST_018", "Urban Burger Bar", "Mumbai", "Fast Food", 4.4, 14),
    ("REST_019", "Chettinad Mess", "Chennai", "South Indian", 4.7, 15),
    ("REST_020", "Himalayan Momo House", "Pune", "Tibetan", 4.6, 13),
    ("REST_021", "Midnight Cravings", "Delhi", "Fast Food", 3.8, 22),
    ("REST_022", "Nizam Kitchen", "Hyderabad", "Biryani", 4.5, 19),
    ("REST_023", "Curry Leaf Bistro", "Bengaluru", "South Indian", 4.4, 14),
    ("REST_024", "Crust & Cheese", "Pune", "Italian", 4.2, 20),
    ("REST_025", "Marine Drive Grill", "Mumbai", "Seafood", 4.6, 18),
]

WEATHER_CONDITIONS = [
    ("Clear", 0.50, 0),
    ("Cloudy", 0.22, 3),
    ("Rainy", 0.16, 11),
    ("Stormy", 0.06, 18),
    ("Foggy", 0.06, 7),
]

TRAFFIC_LEVELS = [
    ("Low", 0.28, 0),
    ("Medium", 0.40, 6),
    ("High", 0.24, 14),
    ("Jam", 0.08, 24),
]

VEHICLES = ["Motorcycle", "Scooter", "Electric Scooter", "Bicycle"]
PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Wallet"]
DELAY_CAUSES = [
    "On Time",
    "Heavy Traffic",
    "Bad Weather",
    "Restaurant Prep Delay",
    "Rider Unavailability",
    "Peak Hour Surge",
    "Long Distance",
]


def weighted_choice(rng: random.Random, items: list[tuple[str, float, int]]) -> tuple[str, int]:
    labels = [x[0] for x in items]
    weights = [x[1] for x in items]
    extras = {x[0]: x[2] for x in items}
    chosen = rng.choices(labels, weights=weights, k=1)[0]
    return chosen, extras[chosen]


def generate_dataset(num_clean_orders: int = 5000, seed: int = SEED) -> Path:
    rng = random.Random(seed)
    RAW_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    start_date = datetime(2026, 1, 1, 8, 0, 0)
    rows: list[dict[str, object]] = []

    rider_ids = [f"RDR_{i:03d}" for i in range(1, 121)]
    customer_ids = [f"CUST_{i:04d}" for i in range(1, 1201)]

    for idx in range(1, num_clean_orders + 1):
        order_id = f"ORD_{idx:05d}"
        rest_id, rest_name, city, cuisine, base_rest_rating, base_prep = rng.choice(RESTAURANTS)
        customer_id = rng.choice(customer_ids)
        rider_id = rng.choice(rider_ids)

        day_offset = rng.randint(0, 179)
        # Peak lunch (12-14) and dinner (19-22) weighting
        hour = rng.choices(
            population=list(range(8, 24)),
            weights=[2, 3, 4, 6, 11, 12, 9, 5, 4, 4, 6, 12, 14, 12, 7, 4],
            k=1,
        )[0]
        minute = rng.randint(0, 59)
        order_dt = start_date + timedelta(days=day_offset, hours=hour - 8, minutes=minute)

        weather, weather_delay = weighted_choice(rng, WEATHER_CONDITIONS)
        traffic, traffic_delay = weighted_choice(rng, TRAFFIC_LEVELS)

        is_peak_hour = 1 if hour in (12, 13, 19, 20, 21) else 0
        peak_delay = rng.randint(3, 9) if is_peak_hour else 0

        vehicle = rng.choices(VEHICLES, weights=[0.45, 0.35, 0.14, 0.06], k=1)[0]
        distance_km = round(rng.uniform(1.0, 12.5), 2)
        if vehicle == "Bicycle":
            distance_km = round(rng.uniform(0.8, 4.5), 2)

        prep_noise = rng.randint(-3, 9)
        prep_time_min = max(6, base_prep + prep_noise)

        speed_km_per_min = {
            "Motorcycle": 0.55,
            "Scooter": 0.48,
            "Electric Scooter": 0.46,
            "Bicycle": 0.28,
        }[vehicle]

        travel_time_min = round(distance_km / speed_km_per_min)
        rider_wait_min = rng.choices([0, 1, 3, 7, 12], weights=[0.50, 0.25, 0.13, 0.08, 0.04], k=1)[0]

        delivery_time_min = int(
            max(12, prep_time_min + travel_time_min + int(weather_delay * 0.7) + int(traffic_delay * 0.65) + int(peak_delay * 0.6) + rider_wait_min + rng.randint(-2, 3))
        )
        promised_sla_min = 38 if distance_km <= 6.5 else 48
        delay_min = max(0, delivery_time_min - promised_sla_min)

        # Determine dominant delay cause when delayed
        if delay_min == 0:
            delay_cause = "On Time"
        else:
            cause_scores = {
                "Heavy Traffic": traffic_delay,
                "Bad Weather": weather_delay,
                "Restaurant Prep Delay": max(0, prep_time_min - base_prep) + 3,
                "Rider Unavailability": rider_wait_min,
                "Peak Hour Surge": peak_delay,
                "Long Distance": max(0, int((distance_km - 8.0) * 2.2)),
            }
            delay_cause = max(cause_scores, key=cause_scores.get)

        # Ratings correlated gently with delay and base restaurant quality
        delay_penalty = min(1.4, delay_min * 0.03)
        rest_rating = round(min(5.0, max(1.0, rng.gauss(base_rest_rating - delay_penalty * 0.45, 0.28))), 1)
        delivery_rating = round(min(5.0, max(1.0, rng.gauss(4.55 - delay_penalty * 0.75, 0.35))), 1)

        order_amount_inr = round(rng.uniform(140.0, 1450.0), 2)
        discount_inr = round(order_amount_inr * rng.choice([0.0, 0.0, 0.10, 0.15, 0.20]), 2)
        delivery_fee_inr = 0.0 if order_amount_inr >= 500 else float(rng.choice([25, 35, 45]))
        payment_method = rng.choice(PAYMENT_METHODS)
        order_status = "Delivered"

        rows.append(
            {
                "order_id": order_id,
                "order_timestamp": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "customer_id": customer_id,
                "restaurant_id": rest_id,
                "restaurant_name": rest_name,
                "city": city,
                "cuisine": cuisine,
                "rider_id": rider_id,
                "vehicle_type": vehicle,
                "distance_km": distance_km,
                "weather_condition": weather,
                "traffic_density": traffic,
                "is_peak_hour": is_peak_hour,
                "prep_time_min": prep_time_min,
                "delivery_time_min": delivery_time_min,
                "promised_sla_min": promised_sla_min,
                "delay_cause": delay_cause,
                "restaurant_rating": rest_rating,
                "delivery_rating": delivery_rating,
                "order_amount_inr": order_amount_inr,
                "discount_inr": discount_inr,
                "delivery_fee_inr": delivery_fee_inr,
                "payment_method": payment_method,
                "order_status": order_status,
            }
        )

    # --- Inject controlled real-world dirty records for Key Test Cases ---
    # 1. Missing ratings (~5% of rows: some missing restaurant_rating, some missing delivery_rating, some both)
    missing_indices = rng.sample(range(len(rows)), k=260)
    for i, idx in enumerate(missing_indices):
        if i % 3 == 0:
            rows[idx]["restaurant_rating"] = ""
        elif i % 3 == 1:
            rows[idx]["delivery_rating"] = ""
        else:
            rows[idx]["restaurant_rating"] = ""
            rows[idx]["delivery_rating"] = ""

    # 2. Very long / extreme & impossible delivery times
    outlier_indices = rng.sample(range(len(rows)), k=55)
    for i, idx in enumerate(outlier_indices):
        if i < 42:
            # Very long delivery times (135 to 360 mins)
            rows[idx]["delivery_time_min"] = rng.randint(135, 360)
            rows[idx]["delay_cause"] = rng.choice(["Heavy Traffic", "Bad Weather", "Rider Unavailability"])
        elif i < 50:
            # Negative or zero impossible delivery times
            rows[idx]["delivery_time_min"] = rng.choice([-12, -5, 0])
        else:
            # Blank/null delivery time
            rows[idx]["delivery_time_min"] = ""

    # 3. Formatting inconsistencies (extra whitespace / lowercase city or cuisine)
    messy_indices = rng.sample(range(len(rows)), k=80)
    for i, idx in enumerate(messy_indices):
        if i % 2 == 0:
            rows[idx]["city"] = f" {str(rows[idx]['city']).lower()} "
        else:
            rows[idx]["cuisine"] = f" {str(rows[idx]['cuisine']).upper()} "

    # 4. Duplicate orders (75 duplicate rows appended at mixed positions)
    dup_sample = rng.sample(rows, k=75)
    for dup in dup_sample:
        rows.append(dict(dup))

    rng.shuffle(rows)

    fieldnames = list(rows[0].keys())
    with RAW_DATA_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated raw dataset: {RAW_DATA_PATH} ({len(rows)} rows)")
    return RAW_DATA_PATH


if __name__ == "__main__":
    generate_dataset()
