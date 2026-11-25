# Lab 6 — Code smells found in BreadFast and how they were fixed

| Smell | Where (before) | Fix |
|---|---|---|
| Long Method | `create_order()` in `app.py` did parsing, validation, stock checks and inserts in one function | Split into `parse_pickup_details()`, `parse_cart()`, `load_menu_items()` and `save_order()`; the route now only orchestrates |
| Magic Numbers / Strings | Quantity limit `20`, status list `{"Preparing", "Ready", "Completed"}`, pickup places hard-coded in HTML | Named constants `MAX_QUANTITY_PER_ITEM`, `KITCHEN_STATUSES`, `PICKUP_PLACES`; the template renders places from the backend list |
| Duplicated Code | `escapeHtml` copied in `menu.js` and `kitchen.js` | Single copy in `static/js/common.js` (also holds `money`) |
| Resource Leak | `with get_db()` committed but never closed SQLite connections | `get_db()` is now a context manager that commits/rolls back and always closes |
| N+1 Queries | `list_orders()` ran one query per order for its items | One query for orders, one for all items, grouped in Python |
| Inconsistent State Handling | New orders had status `Placed`, which the kitchen dropdown could not show | Kitchen UI shows a "Placed (new)" label; `status-placed` style added |
| Mixed Responsibilities | Routes handled database orchestration as well as business workflows | `MenuService` and `OrderService` encapsulate menu updates, order creation, listing, and status updates |
| Volatile Client State | Cart was lost whenever the page was refreshed | Cart quantities are serialized to `localStorage` and restored when the menu loads |
