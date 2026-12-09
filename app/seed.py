import csv
import json
from pathlib import Path

from app.database import engine, Base, SessionLocal
from app.models import (
    Parlour,
    User,
    Product,
    Order,
    OrderItem,
    Complaint
)
from app.security import hash_password
from app.triage import triage_complaint, get_embedding


# -------------------------
# CSV READER
# -------------------------

def read_csv(seed_path: Path, filename: str):
    file_path = seed_path / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Seed file not found: {file_path}"
        )

    with open(
        file_path,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


# -------------------------
# LOAD SEED DATA
# -------------------------

def load(seed_dir="seed_data"):

    seed_path = Path(seed_dir)

    if not seed_path.is_absolute():
        seed_path = Path.cwd() / seed_path

    if not seed_path.exists():
        raise FileNotFoundError(
            f"Seed directory not found: {seed_path}"
        )

    required_files = [
        "parlours.csv",
        "users.csv",
        "products.csv",
        "orders.csv",
        "order_items.csv",
        "complaints.csv"
    ]

    for filename in required_files:
        if not (seed_path / filename).exists():
            raise FileNotFoundError(
                f"Missing required file: {filename}"
            )

    # WARNING:
    # This resets all existing project tables and data.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:

        hashed_password = hash_password("Amul@2606")

        # -------------------------
        # 1. PARLOURS
        # -------------------------

        for row in read_csv(seed_path, "parlours.csv"):

            db.add(Parlour(
                id=int(row["id"]),
                name=row["name"],
                city=row["city"]
            ))

        db.flush()

        # -------------------------
        # 2. USERS
        # -------------------------

        for row in read_csv(seed_path, "users.csv"):

            parlour_id = row["parlour_id"].strip()

            db.add(User(
                id=int(row["id"]),
                full_name=row["full_name"],
                email=row["email"],
                role=row["role"],
                parlour_id=(
                    int(parlour_id)
                    if parlour_id
                    else None
                ),
                hashed_password=hashed_password
            ))

        db.flush()

        # -------------------------
        # 3. PRODUCTS
        # -------------------------

        for row in read_csv(seed_path, "products.csv"):

            db.add(Product(
                id=int(row["id"]),
                parlour_id=int(row["parlour_id"]),
                name=row["name"],
                category=row["category"],
                price_inr=int(row["price_inr"]),
                stock=int(row["stock"])
            ))

        db.flush()

        # -------------------------
        # 4. ORDERS
        # -------------------------

        for row in read_csv(seed_path, "orders.csv"):

            db.add(Order(
                id=int(row["id"]),
                customer_id=int(row["customer_id"]),
                parlour_id=int(row["parlour_id"]),
                pickup_slot=row["pickup_slot"],
                status=row["status"],
                placed_on=row["placed_on"],
                total_inr=int(row["total_inr"])
            ))

        db.flush()

        # -------------------------
        # 5. ORDER ITEMS
        # -------------------------

        for row in read_csv(seed_path, "order_items.csv"):

            db.add(OrderItem(
                order_id=int(row["order_id"]),
                product_id=int(row["product_id"]),
                quantity=int(row["quantity"]),
                unit_price_inr=int(row["unit_price_inr"])
            ))

        db.flush()

        # -------------------------
        # 6. COMPLAINTS
        # -------------------------

        for row in read_csv(seed_path, "complaints.csv"):

            complaint_text = row["text"]

            triage = triage_complaint(
                complaint_text
            )

            embedding = get_embedding(
                complaint_text
            )

            db.add(Complaint(
                id=int(row["id"]),
                customer_id=int(row["customer_id"]),
                parlour_id=int(row["parlour_id"]),
                text=complaint_text,
                true_category=row["true_category"],
                true_priority=row["true_priority"],
                created_on=row["created_on"],
                category=triage["category"],
                priority=triage["priority"],
                sentiment=triage["sentiment"],
                summary=triage["summary"],
                needs_review=triage["needs_review"],
                embedding=json.dumps(embedding)
            ))

        # -------------------------
        # COMMIT DATA
        # -------------------------

        db.commit()

        # -------------------------
        # DISPLAY TABLE COUNTS
        # -------------------------

        tables = [
            ("parlours", Parlour),
            ("users", User),
            ("products", Product),
            ("orders", Order),
            ("order_items", OrderItem),
            ("complaints", Complaint)
        ]

        print("\nDATABASE SEED REPORT")
        print("-------------------------")

        for name, model in tables:
            count = db.query(model).count()
            print(f"{name}: {count}")

        print("-------------------------")
        print("Seed data loaded successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# -------------------------
# RUN SEED SCRIPT
# -------------------------

if __name__ == "__main__":
    load("seed_data")