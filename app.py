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
DB_PATH = Path(os.environ.get("BREADFAST_DB_PATH", BASE_DIR / "cafeteria.db"))
SLOT_CAPACITY = 30
LOYALTY_DISCOUNT = 0.15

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
        # Additive migrations preserve the original database and historical rows.
        migrations = {
            "menu_items": [("stock_qty", "INTEGER NOT NULL DEFAULT 100"), ("is_special", "INTEGER NOT NULL DEFAULT 0"), ("deleted", "INTEGER NOT NULL DEFAULT 0")],
            "orders": [("student_email", "TEXT NOT NULL DEFAULT ''"), ("subtotal", "REAL NOT NULL DEFAULT 0"), ("discount", "REAL NOT NULL DEFAULT 0"), ("loyalty_applied", "INTEGER NOT NULL DEFAULT 0")],
        }
        for table, additions in migrations.items():
            existing = {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}
            for column, declaration in additions:
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")
        db.execute("CREATE TABLE IF NOT EXISTS notifications (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL REFERENCES orders(id), student_email TEXT NOT NULL DEFAULT '', message TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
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

    def list_items(self, db, include_unavailable=False, special=False):
        sql = "SELECT * FROM menu_items WHERE deleted=0"
        if not include_unavailable:
            sql += " AND available=1 AND stock_qty>0"
        if special:
            sql += " AND is_special=1"
        return [{**dict(row), "image": MENU_IMAGES.get(row["name"])} for row in db.execute(sql + " ORDER BY id").fetchall()]

    def create(self, db, data):
        name = str(data.get("name", "")).strip()
        description = str(data.get("description", "")).strip()
        try:
            price=float(data["price"]); stock=int(data.get("stock_qty",100))
        except (KeyError, TypeError, ValueError): raise OrderError("Name and valid price are required.")
        if not name or len(name)>100 or price<0 or stock<0: raise OrderError("Invalid menu item details.")
        cur=db.execute("INSERT INTO menu_items(name,description,price,emoji,available,stock_qty,is_special) VALUES(?,?,?,?,?,?,?)",(name,description,price,str(data.get("emoji","🍽️")),int(data.get("available",True)),stock,int(data.get("is_special",False))))
        return cur.lastrowid

    def update(self, db, item_id, data):
        allowed={"name","description","price","emoji","available","stock_qty","is_special"}
        fields={k:v for k,v in data.items() if k in allowed}
        if not fields: raise OrderError("No editable fields supplied.")
        if "stock_qty" in fields and (not isinstance(fields["stock_qty"],int) or fields["stock_qty"]<0): raise OrderError("Stock must be a non-negative integer.")
        if "available" in fields and not isinstance(fields["available"],bool): raise OrderError("Availability must be true or false.")
        if "is_special" in fields and not isinstance(fields["is_special"],bool): raise OrderError("Special must be true or false.")
        if "price" in fields and (not isinstance(fields["price"],(int,float)) or fields["price"]<0): raise OrderError("Price must be non-negative.")
        cur=db.execute("UPDATE menu_items SET "+", ".join(f"{k}=?" for k in fields)+" WHERE id=? AND deleted=0",(*[int(v) if k in ("available","is_special") else v for k,v in fields.items()],item_id))
        if not cur.rowcount: raise OrderError("Menu item not found.",404)

    def delete(self, db, item_id):
        cur=db.execute("UPDATE menu_items SET deleted=1,available=0 WHERE id=?",(item_id,))
        if not cur.rowcount: raise OrderError("Menu item not found.",404)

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
        return save_order(db, details, quantities, by_id, data)

    def list(self, db, status=None, email=None):
        sql="SELECT * FROM orders WHERE 1=1"; args=[]
        if status: sql += " AND status=?"; args.append(status)
        if email: sql += " AND lower(student_email)=?"; args.append(email.strip().lower())
        orders = db.execute(sql+" ORDER BY id DESC",args).fetchall()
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
        if status not in KITCHEN_STATUSES: raise OrderError("Choose " + ", ".join(KITCHEN_STATUSES) + ".")
        row=db.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
        if row is None: raise OrderError("Order not found.",404)
        allowed={"Placed":"Preparing","Preparing":"Ready","Ready":"Completed"}
        if allowed.get(row["status"]) != status: raise OrderError("Invalid order status transition.",409)
        db.execute("UPDATE orders SET status=? WHERE id=?",(status,order_id))
        notify(db,row,status)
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
        f"SELECT * FROM menu_items WHERE deleted=0 AND id IN ({placeholders})",
        list(quantities),
    ).fetchall()
    by_id = {row["id"]: row for row in rows}
    if len(by_id) != len(quantities):
        raise OrderError("One or more menu items no longer exist.")
    unavailable = [row["name"] for row in rows if not row["available"] or row["stock_qty"] <= 0]
    if unavailable:
        raise OrderError(
            "Currently unavailable: " + ", ".join(unavailable) + ".", status=409
        )
    return by_id


def save_order(db, details, quantities, by_id, data=None):
    data=data or {}
    student_name, pickup_time, pickup_place, payment_method, notes = details
    for item_id, qty in quantities.items():
        row=by_id[item_id]
        if row["stock_qty"] < qty: raise OrderError(f"Insufficient stock for {row['name']}.",409)
    booked=db.execute("SELECT COALESCE(SUM(oi.quantity),0) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE o.pickup_time=? AND o.status!='Cancelled'",(pickup_time,)).fetchone()[0]
    requested=sum(quantities.values())
    if booked+requested>SLOT_CAPACITY: raise OrderError("This pickup slot is full. Please choose another time.",409)
    subtotal = sum(by_id[i]["price"] * qty for i, qty in quantities.items())
    email=str(data.get("student_email", "")).strip().lower()
    prior=db.execute("SELECT COUNT(*) FROM orders WHERE lower(student_email)=? AND status!='Cancelled'",(email,)).fetchone()[0] if email else 0
    discount=round(subtotal*LOYALTY_DISCOUNT,2) if email and data.get("apply_loyalty") is True and (prior+1)%3==0 else 0
    total=round(subtotal-discount,2)
    tracking_token = secrets.token_urlsafe(24)
    cursor = db.execute(
        """INSERT INTO orders
           (student_name, pickup_time, pickup_place, payment_method, notes, total, tracking_token, student_email, subtotal, discount, loyalty_applied)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (student_name, pickup_time, pickup_place, payment_method, notes, total, tracking_token, email, subtotal, discount, int(discount>0)),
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
    for item_id, qty in quantities.items(): db.execute("UPDATE menu_items SET stock_qty=stock_qty-? WHERE id=?",(qty,item_id))
    row=db.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone(); notify(db,row,"Placed")
    return order_id, round(total, 2), tracking_token


def notify(db, order, status):
    messages={"Placed":"Your order has been placed.","Preparing":"Your order is being prepared.","Ready":"Your order is ready for pickup.","Completed":"Your order has been collected.","Cancelled":"Your order was cancelled."}
    db.execute("INSERT INTO notifications(order_id,student_email,message,status) VALUES(?,?,?,?)",(order["id"],order["student_email"] if "student_email" in order.keys() else "",messages[status],status))

# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.get("/")
def home(): return render_template("index.html", pickup_places=PICKUP_PLACES)

@app.get("/kitchen")
def kitchen_page(): return render_template("kitchen.html")

@app.get("/health")
def health():
    try:
        with get_db() as db: db.execute("SELECT 1")
        return jsonify(status="ok"),200
    except sqlite3.Error: return jsonify(status="error"),503

@app.get("/api/menu")
def menu():
    with get_db() as db: return jsonify(menu_service.list_items(db, request.args.get("include_unavailable")=="true", request.args.get("special")=="true"))

@app.post("/api/menu")
def add_menu_item():
    try:
        with get_db() as db: item_id=menu_service.create(db,request.get_json(silent=True) or {})
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(id=item_id),201

@app.patch("/api/menu/<int:item_id>")
def edit_menu_item(item_id):
    try:
        with get_db() as db: menu_service.update(db,item_id,request.get_json(silent=True) or {})
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Menu item updated.")

@app.delete("/api/menu/<int:item_id>")
def remove_menu_item(item_id):
    try:
        with get_db() as db: menu_service.delete(db,item_id)
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Menu item removed.")

@app.patch("/api/menu/<int:item_id>/availability")
def update_availability(item_id):
    data=request.get_json(silent=True) or {}; available=data.get("available")
    if not isinstance(available,bool): return jsonify(error="Availability must be true or false."),400
    try:
        with get_db() as db:
            cursor=menu_service.update_availability(db,item_id,available)
            if cursor.rowcount == 0: return jsonify(error="Menu item not found."),404
    except Exception: return jsonify(error="Menu item not found."),404
    return jsonify(message="Availability updated.")

@app.post("/api/orders")
def create_order():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): return jsonify(error="Invalid request."),400
    try:
        with get_db() as db:
            db.execute("BEGIN IMMEDIATE")
            order_id,total,tracking_token=order_service.create(db,data)
            row=db.execute("SELECT subtotal,discount FROM orders WHERE id=?",(order_id,)).fetchone()
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Order placed successfully.",order_id=order_id,total=total,subtotal=row["subtotal"],discount=row["discount"],tracking_token=tracking_token),201

@app.get("/api/orders")
def list_orders():
    with get_db() as db: return jsonify(order_service.list(db,request.args.get("status"),request.args.get("email")))

@app.get("/api/orders/track/<string:tracking_token>")
def track_order(tracking_token):
    try:
        with get_db() as db: order=order_service.track(db,tracking_token)
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(order)

@app.patch("/api/orders/<int:order_id>/status")
def update_order_status(order_id):
    status=(request.get_json(silent=True) or {}).get("status")
    try:
        with get_db() as db: order_service.update_status(db,order_id,status)
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Order status updated.",status=status)

@app.post("/api/orders/<int:order_id>/collect")
def collect_order(order_id): return _collect(order_id)

def _collect(order_id):
    try:
        with get_db() as db: order_service.update_status(db,order_id,"Completed")
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Order collected.",status="Completed")

@app.post("/api/orders/<int:order_id>/cancel")
def cancel_order(order_id):
    try:
        with get_db() as db:
            row=db.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
            if row is None: raise OrderError("Order not found.",404)
            if row["status"]!="Placed": raise OrderError("Only Placed orders can be cancelled.",409)
            db.execute("UPDATE orders SET status='Cancelled' WHERE id=?",(order_id,))
            for item in db.execute("SELECT menu_item_id,quantity FROM order_items WHERE order_id=?",(order_id,)):
                db.execute("UPDATE menu_items SET stock_qty=stock_qty+? WHERE id=?",(item["quantity"],item["menu_item_id"]))
            notify(db,row,"Cancelled")
    except OrderError as e: return jsonify(error=e.message),e.status
    return jsonify(message="Order cancelled.",status="Cancelled")

@app.get("/api/notifications")
def notifications():
    email=request.args.get("email","").strip().lower(); token=request.args.get("tracking_token")
    with get_db() as db:
        if token: row=db.execute("SELECT id FROM orders WHERE tracking_token=?",(token,)).fetchone(); ids=[row["id"]] if row else []
        elif email: ids=[r["id"] for r in db.execute("SELECT id FROM orders WHERE lower(student_email)=?",(email,))]
        else: return jsonify(error="Provide email or tracking_token."),400
        if not ids: return jsonify([])
        marks=','.join('?' for _ in ids); rows=db.execute(f"SELECT * FROM notifications WHERE order_id IN ({marks}) ORDER BY id DESC",ids).fetchall()
        return jsonify([dict(r) for r in rows])

@app.get("/api/slots")
@app.get("/api/slots/stats")
def slot_stats():
    with get_db() as db:
        booked={r["pickup_time"]:r["n"] for r in db.execute("SELECT o.pickup_time,SUM(i.quantity) n FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.status!='Cancelled' GROUP BY o.pickup_time")}
    times=sorted(set([f"{h:02d}:{m:02d}" for h in range(9,17) for m in (0,30) if not(h==16 and m==30)]+list(booked)))
    slots=[{"pickup_time":t,"booked_items":booked.get(t,0),"capacity":SLOT_CAPACITY,"remaining_capacity":max(0,SLOT_CAPACITY-booked.get(t,0)),"utilization_pct":round(booked.get(t,0)/SLOT_CAPACITY*100,1)} for t in times]
    busiest=max((slot for slot in slots if slot["booked_items"]>0),key=lambda x:x["booked_items"],default=None)
    return jsonify(slots=slots,busiest_slot=busiest)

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
