# BreadFast — Cafeteria Pre-Order Website (Sprint 1)

A Flask + SQLite full-stack prototype: a student ordering page and a kitchen dashboard.

## Quick start (one step)

| Your system | Do this |
|---|---|
| **macOS / Linux** | Double-click `run.command` (or run `./run.command` in a terminal) |
| **Windows** | Double-click `run.bat` |

The first run creates a virtual environment and installs Flask automatically; later runs start instantly. Your browser opens by itself, and the terminal prints the addresses:

- Student site: <http://127.0.0.1:5000>
- Kitchen dashboard: <http://127.0.0.1:5000/kitchen>

If port 5000 is busy (macOS uses it for AirPlay Receiver), BreadFast automatically picks the next free port and prints the address. Stop the server with `Ctrl+C`. The SQLite database (`cafeteria.db`) is created on first run; delete it to reset all data.

> macOS says "cannot be opened"? Run `chmod +x run.command` once, or just use `bash run.command`.

### Manual start (if you prefer)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

Requires Python 3.10 or newer.

## Run tests

```bash
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pytest -q
```

Tests use a temporary database, so they never touch your real orders.

## Features mapped to Jira

| Jira story | Feature | Implementation |
|---|---|---|
| SCRUM-6 | View menu and availability | `/` and `GET /api/menu` (`static/js/menu.js`) |
| SCRUM-11 | Add items to cart | Searchable menu and persistent browser cart in `static/js/cart.js` |
| SCRUM-12 | Select pickup time/place and place order | Validated checkout form (`static/js/checkout.js`) and `POST /api/orders` with private tracking token |
| SCRUM-16 | Kitchen incoming orders queue | Filterable dashboard, `GET /api/orders`, `PATCH /api/orders/<id>/status` |

## Project layout

```
app.py                  Flask routes, validation, SQLite, menu/order services
templates/              base.html, index.html (student), kitchen.html
static/js/              common.js (shared helpers), menu.js, cart.js, checkout.js, tracking.js, kitchen.js
static/css/style.css    Shared styles
tests/test_app.py       Automated tests
run.command / run.bat   One-click launchers
docs/lab6/              Lab 6 code-smells notes
team_members/           Per-member handoff copies (see TEAM_SPLIT.md)
```

## Order rules enforced by the API

- Name (max 80 chars), a valid `HH:MM` pickup time, and one of the listed pickup points are required.
- 1–20 of any single item; unavailable or unknown items are rejected.
- New orders start as `Placed`; the kitchen moves them to `Preparing`, `Ready`, then `Completed`.
- Menu search and category filters use the live menu API; no duplicate product data is kept in the browser.
- Cart contents persist in `localStorage` and are cleared after a successful order.
- Prices and totals are always read from SQLite and calculated on the server.
- Customer tracking uses `GET /api/orders/track/<tracking_token>` and polls every seven seconds until completion.
- Product artwork is served locally from `static/images/menu/`.

## Prototype limitations

This is a local demonstration app, not deployed online. It does not include student/staff login, payment, real-time push updates, admin authentication, or validation of pickup times against configured cafeteria slots. The kitchen dashboard is not access-controlled. Add those only if they are part of your actual acceptance criteria.
