# Definition of Done

A story is done when its Given-When-Then acceptance criteria are demonstrated; the API validates inputs and returns documented status codes; student and kitchen interfaces expose the behavior; totals and stock are computed server-side; regression and BDD tests pass; code passes Ruff; documentation is updated; and changes are committed and reviewed. Deployment must start with Gunicorn and return HTTP 200 from `/health`.

## Release checks
- Menu availability, specials, CRUD, and stock behavior verified.
- Cart quantities, slot capacity, cancellation/stock restoration, and server-side pricing verified.
- Kitchen status transitions and collection verified.
- Tracking, email history, notifications, and loyalty verified.
- CI, deployment configuration, README, and demo script reviewed.
