import os
import re
import secrets
import socket
import sqlite3
import threading
import webbrowser
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "cafeteria.db"

# Business rules (named constants instead of magic numbers / inline literals)
MAX_QUANTITY_PER_ITEM = 20
MAX_NAME_LENGTH = 80
MAX_NOTES_LENGTH = 240
DEFAULT_STATUS = "Placed"
KITCHEN_STATUSES = ("Preparing", "Ready", "Completed")
ORDER_STATUSES = (DEFAULT_STATUS,) + KITCHEN_STATUSES
PICKUP_PLACES = ("Main Cafeteria", "Library Kiosk", "Faculty Building")
PAYMENT_METHODS = ("Pay at counter", "Campus card")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")  # HH:MM, 24-hour
DEFAULT_PORT = 5000

app = Flask(__name__)

SEED_MENU = [
    ("Cheese Sandwich", "Fresh cheese sandwich", 35.00, "🥪", 1),
    ("Chicken Sandwich", "Grilled chicken with fresh vegetables", 55.00, "🥙", 1),
    ("French Fries", "Crispy golden fries", 30.00, "🍟", 1),
    ("Fresh Juice", "Seasonal fresh juice", 25.00, "🧃", 1),
    ("Bottled Water", "Cold bottled water", 10.00, "💧", 1),
    ("Chocolate Muffin", "Soft chocolate muffin", 28.00, "🧁", 0),
]

MENU_IMAGES = {
    "Cheese Sandwich": "images/menu/cheese-sandwich.jpg",
    "Chicken Sandwich": "images/menu/chicken-sandwich.jpg",
    "French Fries": "images/menu/french-fries.jpg",
    "Fresh Juice": "images/menu/fresh-juice.jpg",
    "Bottled Water": "images/menu/bottled-water.jpg",
    "Chocolate Muffin": "images/menu/chocolate-muffin.jpg",
}


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
@contextmanager
def get_db():
    """Open a connection, commit on success, roll back on error, always close."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:  # commit / rollback
            yield connection
    finally:
        connection.close()


def init_db():
    with get_db() as db:
        db.executescript(f"""
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                emoji TEXT NOT NULL,
                available INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                pickup_time TEXT NOT NULL,
                pickup_place TEXT NOT NULL,
                payment_method TEXT NOT NULL DEFAULT 'Pay at counter',
                notes TEXT NOT NULL DEFAULT '',
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT '{DEFAULT_STATUS}',
                tracking_token TEXT UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                unit_price REAL NOT NULL
            );
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(orders)")}
        if "tracking_token" not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN tracking_token TEXT")
        order_columns = {row["name"] for row in db.execute("PRAGMA table_info(orders)")}
        if "payment_method" not in order_columns:
            db.execute("ALTER TABLE orders ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'Pay at counter'")
        if "notes" not in order_columns:
            db.execute("ALTER TABLE orders ADD COLUMN notes TEXT NOT NULL DEFAULT ''")
        count = db.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0]
        if count == 0:
            db.executemany(
                """INSERT INTO menu_items
                   (name, description, price, emoji, available)
                   VALUES (?, ?, ?, ?, ?)""",
                SEED_MENU,
            )


# --------------------------------------------------------------------------
# Order helpers (small, single-purpose functions)
# --------------------------------------------------------------------------
class OrderError(Exception):
    """A problem with a submitted order; carries the HTTP status to return."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


class MenuService:
    """Encapsulates menu queries used by the HTTP layer."""

    def list_items(self, db):
        return [
            {**dict(row), "image": MENU_IMAGES.get(row["name"])}
            for row in db.execute("SELECT * FROM menu_items ORDER BY id").fetchall()
        ]

    def update_availability(self, db, item_id, available):
        return db.execute(
            "UPDATE menu_items SET available = ? WHERE id = ?",
            (int(available), item_id),
        )


class OrderService:
    """Owns order creation and kitchen-facing order operations."""

    def create(self, db, data):
        details = parse_pickup_details(data)
        quantities = parse_cart(data.get("items", []))
        by_id = load_menu_items(db, quantities)
        return save_order(db, details, quantities, by_id)

    def list(self, db):
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        items = db.execute(
            "SELECT order_id, item_name, quantity, unit_price "
            "FROM order_items ORDER BY id"
        ).fetchall()
        items_by_order = {}
        for item in items:
            items_by_order.setdefault(item["order_id"], []).append(
                {key: item[key] for key in ("item_name", "quantity", "unit_price")}
            )
        return [self._with_items(order, items_by_order) for order in orders]

    def track(self, db, tracking_token):
        order = db.execute(
            "SELECT id, student_name, pickup_time, pickup_place, total, status, created_at, notes "
            "FROM orders WHERE tracking_token = ?",
            (tracking_token,),
        ).fetchone()
        if order is None:
            raise OrderError("Order tracking link is invalid or expired.", status=404)
        items = db.execute(
            "SELECT item_name, quantity, unit_price FROM order_items "
            "WHERE order_id = ? ORDER BY id",
            (order["id"],),
        ).fetchall()
        return {
            **dict(order),
            "items": [
                {**dict(item), "image": MENU_IMAGES.get(item["item_name"])}
                for item in items
            ],
        }

    @staticmethod
    def _with_items(order, items_by_order):
        result = dict(order)
        result.pop("tracking_token", None)
        result["items"] = items_by_order.get(order["id"], [])
        return result

    def update_status(self, db, order_id, status):
        if status not in KITCHEN_STATUSES:
            raise OrderError("Choose " + ", ".join(KITCHEN_STATUSES) + ".")
        cursor = db.execute(
            "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
        )
        if cursor.rowcount == 0:
            raise OrderError("Order not found.", status=404)
        return status


menu_service = MenuService()
order_service = OrderService()


def parse_pickup_details(data):
    student_name = str(data.get("student_name", "")).strip()
    pickup_time = str(data.get("pickup_time", "")).strip()
    pickup_place = str(data.get("pickup_place", "")).strip()
    payment_method = str(data.get("payment_method", "Pay at counter")).strip()
    notes = str(data.get("notes", "")).strip()

    if not student_name or not pickup_time or not pickup_place:
        raise OrderError("Name, pickup time, and pickup place are required.")
    if len(student_name) > MAX_NAME_LENGTH:
        raise OrderError(f"Name must be {MAX_NAME_LENGTH} characters or fewer.")
    if not TIME_PATTERN.match(pickup_time):
        raise OrderError("Pickup time must be a valid time (HH:MM).")
    if pickup_place not in PICKUP_PLACES:
        raise OrderError("Please choose one of the available pickup points.")
    if payment_method not in PAYMENT_METHODS:
        raise OrderError("Please choose a valid payment method.")
    if len(notes) > MAX_NOTES_LENGTH:
        raise OrderError(f"Special instructions must be {MAX_NOTES_LENGTH} characters or fewer.")
    return student_name, pickup_time, pickup_place, payment_method, notes


def parse_cart(cart):
    """Return {menu_item_id: quantity}, merging duplicate lines."""
    if not isinstance(cart, list) or not cart:
        raise OrderError("Your cart is empty.")
    quantities = {}
    try:
        for entry in cart:
            item_id = int(entry["id"])
            quantity = int(entry["quantity"])
            if not 1 <= quantity <= MAX_QUANTITY_PER_ITEM:
                raise ValueError
            quantities[item_id] = quantities.get(item_id, 0) + quantity
    except (KeyError, TypeError, ValueError):
        raise OrderError("The cart contains an invalid item or quantity.")
    if any(qty > MAX_QUANTITY_PER_ITEM for qty in quantities.values()):
        raise OrderError(
            f"You can order at most {MAX_QUANTITY_PER_ITEM} of any single item."
        )
    return quantities


def load_menu_items(db, quantities):
    """Fetch ordered menu items and check they exist and are available."""
    placeholders = ",".join("?" for _ in quantities)
    rows = db.execute(
        f"SELECT * FROM menu_items WHERE id IN ({placeholders})",
        list(quantities),
    ).fetchall()
    by_id = {row["id"]: row for row in rows}
    if len(by_id) != len(quantities):
        raise OrderError("One or more menu items no longer exist.")
    unavailable = [row["name"] for row in rows if not row["available"]]
    if unavailable:
        raise OrderError(
            "Currently unavailable: " + ", ".join(unavailable) + ".", status=409
        )
    return by_id


def save_order(db, details, quantities, by_id):
    student_name, pickup_time, pickup_place, payment_method, notes = details
    total = sum(by_id[i]["price"] * qty for i, qty in quantities.items())
    tracking_token = secrets.token_urlsafe(24)
    cursor = db.execute(
        """INSERT INTO orders
           (student_name, pickup_time, pickup_place, payment_method, notes, total, tracking_token)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (student_name, pickup_time, pickup_place, payment_method, notes, total, tracking_token),
    )
    order_id = cursor.lastrowid
    db.executemany(
        """INSERT INTO order_items
           (order_id, menu_item_id, item_name, quantity, unit_price)
           VALUES (?, ?, ?, ?, ?)""",
        [
            (order_id, i, by_id[i]["name"], qty, by_id[i]["price"])
            for i, qty in quantities.items()
        ],
    )
    return order_id, round(total, 2), tracking_token


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.get("/")
def home():
    return render_template("index.html", pickup_places=PICKUP_PLACES)


@app.get("/kitchen")
def kitchen_page():
    return render_template("kitchen.html")


@app.get("/api/menu")
def menu():
    with get_db() as db:
        return jsonify(menu_service.list_items(db))


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid request."), 400
    try:
        with get_db() as db:
            order_id, total, tracking_token = order_service.create(db, data)
    except OrderError as error:
        return jsonify(error=error.message), error.status
    return jsonify(
        message="Order placed successfully.",
        order_id=order_id,
        total=total,
        tracking_token=tracking_token,
    ), 201


@app.get("/api/orders")
def list_orders():
    with get_db() as db:
        return jsonify(order_service.list(db))


@app.get("/api/orders/track/<string:tracking_token>")
def track_order(tracking_token):
    with get_db() as db:
        try:
            order = order_service.track(db, tracking_token)
        except OrderError as error:
            return jsonify(error=error.message), error.status
    return jsonify(order)


@app.patch("/api/orders/<int:order_id>/status")
def update_order_status(order_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    try:
        with get_db() as db:
            order_service.update_status(db, order_id, status)
    except OrderError as error:
        return jsonify(error=error.message), error.status
    return jsonify(message="Order status updated.", status=status)


@app.patch("/api/menu/<int:item_id>/availability")
def update_availability(item_id):
    data = request.get_json(silent=True) or {}
    available = data.get("available")
    if not isinstance(available, bool):
        return jsonify(error="Availability must be true or false."), 400
    with get_db() as db:
        cursor = menu_service.update_availability(db, item_id, available)
        if cursor.rowcount == 0:
            return jsonify(error="Menu item not found."), 404
    return jsonify(message="Availability updated.")


# Initialize the database whether the app is started with `python app.py`
# or with the Flask CLI (`flask --app app run`).
init_db()


# --------------------------------------------------------------------------
# Startup
# --------------------------------------------------------------------------
def find_free_port(start):
    """macOS reserves port 5000 for AirPlay Receiver, so fall back gracefully."""
    for port in range(start, start + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:  # nothing listening
                return port
    return start


if __name__ == "__main__":
    # The debug reloader re-runs this block in a child process; reuse the
    # port the parent already chose instead of searching again.
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        port = int(os.environ["BREADFAST_PORT"])
    else:
        port = find_free_port(int(os.environ.get("PORT", DEFAULT_PORT)))
        os.environ["BREADFAST_PORT"] = str(port)
        print(f"\n  BreadFast is running:\n"
              f"    Student site : http://127.0.0.1:{port}\n"
              f"    Kitchen      : http://127.0.0.1:{port}/kitchen\n"
              f"  Press Ctrl+C to stop.\n")
        if os.environ.get("BREADFAST_OPEN_BROWSER") == "1":
            threading.Timer(1.5, webbrowser.open, args=(f"http://127.0.0.1:{port}",)).start()
    app.run(host="127.0.0.1", port=port, debug=True)
