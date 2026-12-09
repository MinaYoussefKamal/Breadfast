# BreadFast — Cafeteria Pre-Order Application

A Flask and SQLite cafeteria pre-order application with a student ordering experience and a kitchen/manager dashboard. The final integrated version preserves the original BreadFast interface while adding inventory, pickup-slot capacity, loyalty rewards, order tracking, notifications, and kitchen menu management.

> **Project status:** The application code, automated test suites, CI workflow, and Render deployment configuration are included. A passing full test run, browser acceptance review, and successful live deployment have **not** yet been verified; see [Verification status](docs/verification_status.md).

## Features

### Student experience
- Browse the menu, search items, filter categories, and view daily specials.
- Unavailable and out-of-stock items are hidden from the normal student menu.
- Add items to a browser-persisted cart; the cart is cleared after a successful order.
- Select an available pickup time and pickup point, choose a supported payment option, and add special instructions.
- Receive a private tracking token and follow order status.
- Look up order history and saved status notifications using the email entered at checkout.
- View pickup-slot occupancy, remaining capacity, utilization, and the busiest slot.

### Kitchen and menu management
- View and filter incoming orders.
- Move orders through `Placed → Preparing → Ready → Completed` using the required sequence.
- Cancel an order only while it is `Placed`; cancellation restores item stock and releases the slot capacity.
- Add, edit, and soft-delete menu items; update stock, availability, and daily-special flags.
- View pickup-slot statistics.

### Server-side rules
- The server reads item prices from SQLite and calculates order totals; client-submitted prices/totals are not trusted.
- A single item may be ordered in quantities from 1 to 20 per order.
- Orders are rejected if an item is unavailable, out of stock, or has insufficient stock.
- Each pickup-time slot has a capacity of 30 **items** (not 30 orders).
- A 15% loyalty discount is applied on every third non-cancelled order for the same normalized email address, only when the student opts in.
- Supported payment selections are `Pay at counter` and `Campus card`; the app does not process payments.
- Student name is limited to 80 characters and special instructions to 240 characters.

## Quick start

### One-click launch

| Operating system | Start the application |
|---|---|
| Windows | Double-click `run.bat` |
| macOS / Linux | Double-click `run.command`, or run `./run.command` in a terminal |

The launcher creates `.venv`, installs the packages in `requirements.txt`, and starts the Flask app. Python 3.10 or newer is required. The browser is opened automatically by the launchers.

The terminal prints the local addresses:

- Student website: `http://127.0.0.1:5000`
- Kitchen dashboard: `http://127.0.0.1:5000/kitchen`

If port 5000 is already occupied, the local launcher searches the next available port and prints the address it selected. Stop the server with `Ctrl+C`. The SQLite database is created as `cafeteria.db` in the project directory on first run. Delete that file while the app is stopped to reset local demonstration data.

### Manual setup

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

To open the app manually, visit the local addresses printed in the terminal. The app binds to `127.0.0.1` when started with `python app.py`.

## Tests and quality checks

Install the development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the checks from the repository root (the directory containing `app.py`):

```bash
ruff check
python -m pytest -q
pytest --cov=app --cov-fail-under=80
behave features/
```

The pytest fixtures use temporary SQLite databases. The Behave scenarios also create a temporary database for each scenario. The GitHub Actions workflow runs Ruff, pytest with the 80% coverage threshold, and Behave on pushes and pull requests.

**Do not report these checks as passing until they have actually completed successfully in the team's environment or GitHub Actions.** Current verification results and outstanding checks are recorded in [docs/verification_status.md](docs/verification_status.md).

## Jira story coverage

The implementation and acceptance scenarios are documented for SCRUM-5 through SCRUM-24 in [docs/jira_and_evaluation.md](docs/jira_and_evaluation.md). The table below summarizes the main functional areas; Jira issue status, estimates, sprint dates, Product Owner acceptance, burndown, and velocity must be updated from the team's actual Jira board.

| Jira stories | Scope |
|---|---|
| SCRUM-5 | Kitchen menu management, stock, availability, and daily-special controls |
| SCRUM-6–8 | Student menu, availability filtering, and daily specials |
| SCRUM-9 | Menu epic review / acceptance |
| SCRUM-10–12 | Order queue, persistent cart, checkout, and order creation |
| SCRUM-13–15 | Pickup-slot capacity, loyalty reward, and checkout epic review |
| SCRUM-16–18 | Kitchen filtering, sequential status progression, and collection |
| SCRUM-19–22 | Private-token tracking, email-based history, cancellation, and notifications |
| SCRUM-23–24 | Tracking/history epic review and pickup-slot statistics |

## API reference

All endpoints are served by the Flask application. JSON request bodies are expected for write operations.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Student menu and ordering page |
| `GET` | `/kitchen` | Kitchen and menu-management dashboard |
| `GET` | `/health` | Database-backed health check (`200` when healthy) |
| `GET` | `/api/menu` | List active, available, in-stock menu items |
| `GET` | `/api/menu?include_unavailable=true` | Include unavailable and out-of-stock items for management |
| `GET` | `/api/menu?special=true` | List available daily specials |
| `POST` | `/api/menu` | Create a menu item |
| `PATCH` | `/api/menu/<item_id>` | Edit menu fields, stock, availability, or special flag |
| `PATCH` | `/api/menu/<item_id>/availability` | Update availability |
| `DELETE` | `/api/menu/<item_id>` | Soft-delete a menu item |
| `POST` | `/api/orders` | Validate and place an order; returns its tracking token |
| `GET` | `/api/orders` | List kitchen orders; optional `status` or `email` query filter |
| `GET` | `/api/orders/track/<tracking_token>` | Retrieve a tracked order without exposing its token in the response |
| `PATCH` | `/api/orders/<order_id>/status` | Advance an order to the next valid kitchen status |
| `POST` | `/api/orders/<order_id>/collect` | Collect a `Ready` order and mark it `Completed` |
| `POST` | `/api/orders/<order_id>/cancel` | Cancel an order that is still `Placed` |
| `GET` | `/api/notifications?email=<email>` | List notifications for orders associated with an email |
| `GET` | `/api/notifications?tracking_token=<token>` | List notifications for a tracked order |
| `GET` | `/api/slots` or `/api/slots/stats` | Return slot occupancy and busiest-slot statistics |

### Important API behavior

- `GET /api/menu` filters out unavailable and zero-stock items by default. Use `include_unavailable=true` for the management view. Deleted items are excluded.
- The menu's daily-special filter applies to the available student menu.
- Order creation returns HTTP `201` on success. Invalid input generally returns `400`; unavailable stock, insufficient stock, and full pickup slots return `409`.
- Invalid order-status transitions and attempts to cancel an order after it has left `Placed` are rejected with HTTP `409`.
- The normal pickup slots are offered every 30 minutes from 09:00 through 16:00 (last slot 16:00). The API also reports any already-booked times.

## Data and prototype limitations

- Pickup capacity is grouped by `HH:MM` only. The current schema has no service-date field, so it models one service day; it is not a multi-day booking calendar.
- Loyalty is based on the lifetime count of non-cancelled orders for a normalized email address; there is no account identity or authenticated student profile.
- Email is a lookup key, not proof of identity. Order history and notifications queried by email are therefore not private authentication features.
- There is no student/staff login, role-based authorization, or authentication on the kitchen/menu-management API. Do not expose the prototype publicly with real student data.
- The payment choice is recorded as an order preference only. No card processing, online payment, or payment gateway is implemented.
- Notifications are stored in the database and shown in the app; there is no email/SMS delivery or real-time push service.
- The application has no production security hardening, rate limiting, or multi-tenant isolation.
- The Render configuration is provided as a deployment starting point. Its presence does not mean a live service has been deployed or verified.

Use synthetic student data for demonstrations.

## Project structure

```text
.
├── app.py                         Flask routes, SQLite schema/migrations, and services
├── templates/                     Student, kitchen, and shared page templates
├── static/
│   ├── css/style.css              Application styling
│   ├── js/                        Menu, cart, checkout, tracking, kitchen logic
│   └── images/menu/               Local menu artwork
├── tests/                         Pytest regression and final-story tests
├── features/                      Gherkin feature and Behave step definitions
├── docs/                          DoD, Jira handoff, retrospective, feedback, AI and verification logs
├── team_members/                  Per-member handoff/reference copies
├── .github/workflows/ci.yml       GitHub Actions quality workflow
├── requirements.txt               Runtime/local-launch dependencies
├── requirements-dev.txt           Development, coverage, lint, BDD, and Gunicorn dependencies
├── pytest.ini                     Pytest configuration
├── ruff.toml                      Ruff configuration
├── Procfile                       Gunicorn process declaration
├── render.yaml                    Render deployment configuration
├── run.bat                        Windows launcher
└── run.command                    macOS/Linux launcher
```

The runnable integrated application is in the repository root. The `team_members/` folders are handoff/reference copies; make and test integrated changes in the root application, not by launching the member copies.

## Deployment configuration

The repository includes `render.yaml` and a `Procfile`. The Render configuration installs `requirements-dev.txt`, starts Gunicorn, uses `/health` as its health check, and configures a persistent disk path through `BREADFAST_DB_PATH`. Before treating deployment as complete, deploy it in the team's Render account, confirm the service and persistent disk settings, test `/health`, and perform student and kitchen smoke tests. Keep secrets and real student information out of the repository.

## Team and evaluation handoff

- [Definition of Done](docs/definition_of_done.md)
- [Jira stories and evaluation/demo plan](docs/jira_and_evaluation.md)
- [Sprint 4 retrospective template](docs/sprint4_retrospective.md)
- [User feedback collection sheet](docs/user_feedback.md)
- [AI assistance log](docs/ai_log.md)
- [Verification status](docs/verification_status.md)
- [Team file ownership and integration notes](TEAM_SPLIT.md)

Retrospective notes, user feedback, AI-use records, Jira metrics, Product Owner acceptance, and individual evaluation forms must be completed using the team's real evidence. Templates and planned demo steps are not evidence that those activities have already occurred.
