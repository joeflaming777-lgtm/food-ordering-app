import json
import os
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "food-ordering-demo-secret"
    app.config["DATABASE"] = resolve_database_path(app.root_path)

    database = DatabaseManager(app.config["DATABASE"])
    menu_repository = MenuRepository(database)
    promo_service = PromoService()
    payment_service = PaymentService()
    order_service = OrderService(database, menu_repository, promo_service, payment_service)
    database.initialize()

    @app.route("/")
    def home() -> str:
        active_orders = [
            order for order in order_service.list_orders(limit=6) if order["current_status"] != "Delivered"
        ]
        return render_template(
            "index.html",
            menu_items=menu_repository.list_items(),
            promos=promo_service.list_promos(),
            active_orders=active_orders,
            status_flow=OrderService.STATUS_FLOW,
        )

    @app.route("/orders", methods=["POST"])
    def place_order() -> Any:
        try:
            cart = json.loads(request.form.get("cart", "[]"))
            order_id = order_service.place_order(
                {
                    "customer_name": request.form.get("customer_name", ""),
                    "phone": request.form.get("phone", ""),
                    "address": request.form.get("address", ""),
                    "promo_code": request.form.get("promo_code", ""),
                    "payment_method": request.form.get("payment_method", ""),
                    "payment_reference": request.form.get("payment_reference", ""),
                    "cart": cart,
                }
            )
        except json.JSONDecodeError:
            flash("The cart data could not be read. Please add the items again.", "error")
            return redirect(url_for("home"))
        except FoodOrderingError as exc:
            flash(str(exc), "error")
            return redirect(url_for("home"))
        except Exception:
            flash("An unexpected error occurred while placing the order.", "error")
            return redirect(url_for("home"))

        session["clear_cart"] = True
        flash(f"Order #{order_id} placed successfully.", "success")
        return redirect(url_for("track_order", order_id=order_id))

    @app.route("/track/<int:order_id>")
    def track_order(order_id: int) -> str:
        try:
            order = order_service.get_order(order_id)
        except FoodOrderingError as exc:
            flash(str(exc), "error")
            return redirect(url_for("home"))

        return render_template(
            "track.html",
            order=order,
            status_flow=OrderService.STATUS_FLOW,
            clear_cart=session.pop("clear_cart", False),
        )

    @app.route("/history")
    def order_history() -> str:
        return render_template("history.html", orders=order_service.list_orders(limit=50))

    @app.route("/orders/<int:order_id>/status", methods=["POST"])
    def update_status(order_id: int) -> Any:
        next_status = request.form.get("status", "")
        try:
            order_service.update_status(order_id, next_status)
            flash(f"Order #{order_id} moved to {next_status}.", "success")
        except FoodOrderingError as exc:
            flash(str(exc), "error")
        except Exception:
            flash("The delivery status could not be updated.", "error")

        if request.referrer and f"/track/{order_id}" in request.referrer:
            return redirect(url_for("track_order", order_id=order_id))
        return redirect(url_for("home"))

    @app.route("/api/orders/<int:order_id>")
    def order_status_api(order_id: int) -> Any:
        try:
            return jsonify(order_service.get_order(order_id))
        except FoodOrderingError as exc:
            return jsonify({"error": str(exc)}), 404

    return app


def resolve_database_path(root_path: str) -> str:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        database_dir = os.path.join(local_app_data, "QuickBiteDelivery")
    else:
        database_dir = os.path.join(root_path, "data")

    os.makedirs(database_dir, exist_ok=True)
    return os.path.join(database_dir, "food_ordering.db")


class FoodOrderingError(Exception):
    """Base exception for user-facing food ordering errors."""


class ValidationError(FoodOrderingError):
    """Raised when submitted data is incomplete or invalid."""


class PaymentError(FoodOrderingError):
    """Raised when the payment details do not satisfy the rules."""


class PromoError(FoodOrderingError):
    """Raised when a promo code cannot be applied."""


@dataclass
class MenuItem:
    id: int
    name: str
    category: str
    price: float
    description: str
    image: str
    prep_time: str


class DatabaseManager:
    def __init__(self, database_path: str) -> None:
        self.database_path = database_path

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL,
            image TEXT NOT NULL,
            prep_time TEXT NOT NULL,
            is_available INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            promo_code TEXT,
            discount_amount REAL NOT NULL DEFAULT 0,
            subtotal REAL NOT NULL,
            delivery_fee REAL NOT NULL,
            total_amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            payment_reference TEXT,
            payment_status TEXT NOT NULL,
            current_status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_item_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id)
        );

        CREATE TABLE IF NOT EXISTS order_status_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            note TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id)
        );
        """

        seed_menu = [
            (
                "Classic Veg Burger",
                "Burgers",
                149.0,
                "Crunchy veg patty, lettuce, tomato, cheese, and smoky sauce.",
                "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=80",
                "18 min",
            ),
            (
                "Paneer Tikka Wrap",
                "Wraps",
                189.0,
                "Grilled paneer, mint mayo, onion, and spiced peppers in a soft wrap.",
                "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=900&q=80",
                "20 min",
            ),
            (
                "Margherita Pizza",
                "Pizza",
                279.0,
                "Thin-crust pizza with basil, mozzarella, and house tomato sauce.",
                "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=900&q=80",
                "25 min",
            ),
            (
                "Chicken Biryani Bowl",
                "Rice Bowls",
                249.0,
                "Layered basmati rice, saffron chicken, and cooling raita on the side.",
                "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=900&q=80",
                "28 min",
            ),
            (
                "Peri Peri Fries",
                "Sides",
                99.0,
                "Crisp fries tossed in peri peri seasoning with garlic dip.",
                "https://images.unsplash.com/photo-1576107232684-1279f390859f?auto=format&fit=crop&w=900&q=80",
                "12 min",
            ),
            (
                "Cold Coffee",
                "Beverages",
                89.0,
                "Creamy chilled coffee with chocolate drizzle and crushed ice.",
                "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=900&q=80",
                "8 min",
            ),
            (
                "Chocolate Lava Cake",
                "Desserts",
                129.0,
                "Warm chocolate cake with a gooey center and vanilla sprinkle.",
                "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=900&q=80",
                "15 min",
            ),
            (
                "Family Combo",
                "Combos",
                599.0,
                "Two burgers, one pizza, fries, and two cold coffees for group orders.",
                "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80",
                "30 min",
            ),
        ]

        with self.connect() as connection:
            connection.executescript(schema)
            existing = connection.execute("SELECT COUNT(*) AS count FROM menu_items").fetchone()["count"]
            if existing == 0:
                connection.executemany(
                    """
                    INSERT INTO menu_items (name, category, price, description, image, prep_time)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    seed_menu,
                )
            connection.commit()


class MenuRepository:
    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def list_items(self) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, name, category, price, description, image, prep_time
                FROM menu_items
                WHERE is_available = 1
                ORDER BY category, name
                """
            ).fetchall()

        return [asdict(MenuItem(**row)) for row in rows]

    def get_items_by_ids(self, item_ids: list[int]) -> dict[int, dict[str, Any]]:
        if not item_ids:
            return {}

        placeholders = ",".join("?" for _ in item_ids)
        with self.database.connect() as connection:
            rows = connection.execute(
                f"""
                SELECT id, name, category, price, description, image, prep_time
                FROM menu_items
                WHERE is_available = 1 AND id IN ({placeholders})
                """,
                item_ids,
            ).fetchall()

        return {row["id"]: asdict(MenuItem(**row)) for row in rows}


class PromoService:
    PROMOS = {
        "SAVE10": {
            "type": "percentage",
            "value": 10,
            "minimum_order": 400,
            "description": "10% off on orders above Rs. 400",
        },
        "FLAT50": {
            "type": "fixed",
            "value": 50,
            "minimum_order": 300,
            "description": "Flat Rs. 50 off on orders above Rs. 300",
        },
    }

    def list_promos(self) -> list[dict[str, Any]]:
        promos = []
        for code, details in self.PROMOS.items():
            promos.append({"code": code, **details})
        return promos

    def apply(self, code: str, subtotal: float) -> tuple[str, float]:
        normalized = code.strip().upper()
        if not normalized:
            return "", 0.0

        promo = self.PROMOS.get(normalized)
        if not promo:
            raise PromoError("Promo code not found. Try SAVE10 or FLAT50.")

        if subtotal < promo["minimum_order"]:
            raise PromoError(
                f"{normalized} needs a minimum order of Rs. {promo['minimum_order']:.0f}."
            )

        if promo["type"] == "percentage":
            discount = subtotal * promo["value"] / 100
        else:
            discount = promo["value"]

        return normalized, round(discount, 2)


class PaymentService:
    METHODS = {
        "cash": "Cash on Delivery",
        "card": "Card Payment",
        "upi": "UPI Payment",
    }

    def validate(self, method: str, reference: str, amount: float) -> tuple[str, str]:
        normalized = method.strip().lower()
        if normalized not in self.METHODS:
            raise PaymentError("Select a valid payment method.")

        if amount <= 0:
            raise PaymentError("The order total must be greater than zero.")

        cleaned_reference = reference.strip()
        if normalized == "card" and len(cleaned_reference.replace(" ", "")) < 12:
            raise PaymentError("Enter the last digits of the card used for payment.")

        if normalized == "upi" and "@" not in cleaned_reference:
            raise PaymentError("Enter a valid UPI reference such as name@bank.")

        if normalized == "cash":
            cleaned_reference = "Cash on Delivery"

        payment_status = "Pending" if normalized == "cash" else "Paid"
        return self.METHODS[normalized], payment_status


class OrderService:
    STATUS_FLOW = ["Placed", "Preparing", "Out for Delivery", "Delivered"]

    def __init__(
        self,
        database: DatabaseManager,
        menu_repository: MenuRepository,
        promo_service: PromoService,
        payment_service: PaymentService,
    ) -> None:
        self.database = database
        self.menu_repository = menu_repository
        self.promo_service = promo_service
        self.payment_service = payment_service

    def place_order(self, payload: dict[str, Any]) -> int:
        customer_name = payload.get("customer_name", "").strip()
        phone = payload.get("phone", "").strip()
        address = payload.get("address", "").strip()
        promo_code = payload.get("promo_code", "")
        cart = payload.get("cart", [])

        if not customer_name:
            raise ValidationError("Customer name is required.")
        if len(phone) < 10:
            raise ValidationError("Phone number must be at least 10 digits.")
        if len(address) < 12:
            raise ValidationError("Delivery address is too short.")
        if not isinstance(cart, list) or not cart:
            raise ValidationError("Add at least one food item to the cart.")

        sanitized_cart = self._sanitize_cart(cart)
        menu_map = self.menu_repository.get_items_by_ids([item["menu_item_id"] for item in sanitized_cart])

        if len(menu_map) != len(sanitized_cart):
            raise ValidationError("One or more selected menu items are unavailable.")

        subtotal = 0.0
        order_lines = []
        for item in sanitized_cart:
            menu_item = menu_map[item["menu_item_id"]]
            quantity = item["quantity"]
            line_total = quantity * float(menu_item["price"])
            subtotal += line_total
            order_lines.append(
                {
                    "menu_item_id": menu_item["id"],
                    "item_name": menu_item["name"],
                    "quantity": quantity,
                    "unit_price": float(menu_item["price"]),
                    "line_total": round(line_total, 2),
                }
            )

        normalized_promo, discount_amount = self.promo_service.apply(promo_code, subtotal)
        delivery_fee = 0.0 if subtotal >= 500 else 40.0
        total_amount = round(subtotal + delivery_fee - discount_amount, 2)
        payment_method, payment_status = self.payment_service.validate(
            payload.get("payment_method", ""),
            payload.get("payment_reference", ""),
            total_amount,
        )

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.database.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO orders (
                    customer_name, phone, address, promo_code, discount_amount,
                    subtotal, delivery_fee, total_amount, payment_method,
                    payment_reference, payment_status, current_status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    customer_name,
                    phone,
                    address,
                    normalized_promo,
                    discount_amount,
                    round(subtotal, 2),
                    delivery_fee,
                    total_amount,
                    payment_method,
                    payload.get("payment_reference", "").strip() or "N/A",
                    payment_status,
                    "Placed",
                    timestamp,
                    timestamp,
                ),
            )
            order_id = cursor.lastrowid

            connection.executemany(
                """
                INSERT INTO order_items (
                    order_id, menu_item_id, item_name, quantity, unit_price, line_total
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        order_id,
                        line["menu_item_id"],
                        line["item_name"],
                        line["quantity"],
                        line["unit_price"],
                        line["line_total"],
                    )
                    for line in order_lines
                ],
            )

            connection.execute(
                """
                INSERT INTO order_status_log (order_id, status, updated_at, note)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, "Placed", timestamp, "Order received and confirmed."),
            )
            connection.commit()

        return int(order_id)

    def list_orders(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM orders
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            orders = []
            for row in rows:
                items = connection.execute(
                    """
                    SELECT item_name, quantity, unit_price, line_total
                    FROM order_items
                    WHERE order_id = ?
                    ORDER BY id ASC
                    """,
                    (row["id"],),
                ).fetchall()
                orders.append({**dict(row), "items": [dict(item) for item in items]})

        return orders

    def get_order(self, order_id: int) -> dict[str, Any]:
        with self.database.connect() as connection:
            order = connection.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order:
                raise ValidationError(f"Order #{order_id} does not exist.")

            items = connection.execute(
                """
                SELECT item_name, quantity, unit_price, line_total
                FROM order_items
                WHERE order_id = ?
                ORDER BY id ASC
                """,
                (order_id,),
            ).fetchall()
            status_log = connection.execute(
                """
                SELECT status, updated_at, note
                FROM order_status_log
                WHERE order_id = ?
                ORDER BY id ASC
                """,
                (order_id,),
            ).fetchall()

        return {
            **dict(order),
            "items": [dict(item) for item in items],
            "status_log": [dict(entry) for entry in status_log],
        }

    def update_status(self, order_id: int, next_status: str) -> None:
        normalized = next_status.strip()
        if normalized not in self.STATUS_FLOW:
            raise ValidationError("Choose a valid delivery status.")

        order = self.get_order(order_id)
        current_index = self.STATUS_FLOW.index(order["current_status"])
        next_index = self.STATUS_FLOW.index(normalized)
        if next_index == current_index:
            return
        if next_index < current_index:
            raise ValidationError("Delivery status cannot move backwards.")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE orders
                SET current_status = ?, updated_at = ?
                WHERE id = ?
                """,
                (normalized, timestamp, order_id),
            )
            connection.execute(
                """
                INSERT INTO order_status_log (order_id, status, updated_at, note)
                VALUES (?, ?, ?, ?)
                """,
                (
                    order_id,
                    normalized,
                    timestamp,
                    f"Order moved to {normalized}.",
                ),
            )
            connection.commit()

    def _sanitize_cart(self, cart: list[dict[str, Any]]) -> list[dict[str, int]]:
        quantities: dict[int, int] = {}
        for item in cart:
            try:
                menu_item_id = int(item["menu_item_id"])
                quantity = int(item["quantity"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValidationError("Each cart item must have a valid quantity.") from exc

            if quantity < 1 or quantity > 10:
                raise ValidationError("Quantity for each item must be between 1 and 10.")
            quantities[menu_item_id] = min(10, quantities.get(menu_item_id, 0) + quantity)

        return [
            {"menu_item_id": menu_item_id, "quantity": quantity}
            for menu_item_id, quantity in quantities.items()
        ]


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
