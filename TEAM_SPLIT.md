# BreadFast — 5-member file ownership


| Member | Jira story / responsibility | Owned files in the complete app |
|---|---|---|
| 1 | SCRUM-6 — Menu and availability | `templates/index.html`, `static/js/menu.js` |
| 2 | SCRUM-11 — Cart | `static/js/cart.js` |
| 3 | SCRUM-12 — Checkout and place order | `static/js/checkout.js` |
| 4 | SCRUM-16 — Kitchen queue | `templates/kitchen.html`, `static/js/kitchen.js` |
| 5 | Backend, database, integration and tests | `app.py`, `tests/test_app.py`, `requirements.txt`, `templates/base.html`, `static/css/style.css`, `static/js/common.js`, `run.command`, `run.bat` |

## Shared integration contract
- Menu: `GET /api/menu` returns items with `id`, `name`, `description`, `price`, `emoji`, and `available`.
- Checkout: `POST /api/orders` accepts `student_name`, `pickup_time`, `pickup_place`, and `items` (`id`, `quantity`).
- Kitchen: `GET /api/orders` returns the order queue; `PATCH /api/orders/<id>/status` updates status.
- `common.js` is loaded on every page (from `base.html`) and provides `window.BreadFast.escapeHtml` and `money`. Student scripts then load in this order: `menu.js`, `cart.js`, `checkout.js`; `menu.js` stores `window.BreadFast.menuItems`, which cart and checkout use.



## Run the full application
Double-click `run.command` (macOS/Linux) or `run.bat` (Windows); see `README.md`. Run tests with `python -m pytest -q`.
