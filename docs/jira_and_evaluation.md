# Jira and final evaluation handoff

## Story acceptance criteria (SCRUM-5 through SCRUM-24)

| Issue | Given | When | Then |
|---|---|---|---|
| SCRUM-5 | Manager opens kitchen menu | Adds, edits, removes item or changes stock/availability/special | Changes persist and invalid values are rejected |
| SCRUM-6 | Menu exists | Student opens `/` | Menu and prices display with availability |
| SCRUM-7 | Item is unavailable or stock is zero | Student opens menu | It is hidden by default; manager can include it |
| SCRUM-8 | Item is flagged special | Student filters specials | Badge and special-only results appear |
| SCRUM-9 | Epic 1 children reviewed | PO evaluates menu epic | Required stories accepted; stretch explicitly assessed |
| SCRUM-10 | Orders exist | Kitchen opens queue | Incoming queue and lifecycle work |
| SCRUM-11 | Student selects items | Changes cart and reloads | Cart persists; server validates quantities 1–20 |
| SCRUM-12 | Valid cart and pickup data | Student checks out | Server creates order and tracking token; ignores client totals |
| SCRUM-13 | Slot has 28/30 items booked | Student orders 3 more | HTTP 409; no order or stock mutation |
| SCRUM-14 | Student has two non-cancelled orders | Third order opts into loyalty | Server applies 15% discount to server subtotal |
| SCRUM-15 | Checkout stories ready | PO evaluates epic | Core checkout stories accepted; stretch assessed |
| SCRUM-16 | Orders exist in several states | Kitchen filters queue | Correct orders are returned |
| SCRUM-17 | Order is Placed | Kitchen advances status | Only next valid transition is accepted |
| SCRUM-18 | Order is Ready | Staff collects it | Status becomes Completed |
| SCRUM-19 | Student has token | Kitchen changes status | Tracking reflects current status |
| SCRUM-20 | Orders have student emails | Student filters by email | Matching history is returned |
| SCRUM-21 | Order is Placed | Student cancels | Stock restored and slot capacity freed exactly once |
| SCRUM-22 | Order changes state | Student opens notifications | Persisted notification is shown |
| SCRUM-23 | Tracking/history stories reviewed | PO evaluates epic | Core stories accepted; stretch assessed |
| SCRUM-24 | Slots have bookings/cancellations | Student or kitchen opens stats | Booked, capacity, remaining, utilization and busiest slot appear |

## Proposed sprint goals
1. Sprint 1: student menu, persistent cart, checkout and kitchen queue.
2. Sprint 2: manager menu controls, availability and slot capacity enforcement.
3. Sprint 3: order progression, collection, tracking, history and cancellation.
4. Sprint 4: stretch stories, integration, user feedback, regression and release.

Use actual Jira sprint dates, estimates, assignees and completion states. Burndown and velocity must be generated from the real Jira board; do not invent story points or report data.

## Repository vs Jira vs individual LMS
- **Repository:** code, templates, CSS/JS, tests, Behave, CI, deployment config, README and project docs. Preserve `.git`, team member folders, original launchers, requirements and Lab 6 smells table.
- **Jira:** SCRUM-5..24 criteria, story points, assignees, sprint goals, actual sprint dates, statuses, PO acceptance, burndown and velocity reports.
- **Individual LMS:** each member's own story map and forecast document, contribution evidence and evaluation form completed in pen.

## 10-minute demo plan (five speakers)
- 0:00–2:00 Member 1: menu, specials and availability.
- 2:00–4:00 Member 2: cart persistence and quantity validation.
- 4:00–6:00 Member 3: checkout, capacity 409 and loyalty.
- 6:00–8:00 Member 4: kitchen queue, progression, collection and tracking.
- 8:00–10:00 Member 5: cancellation, statistics, notifications, tests and CI.

Rehearse with a clean synthetic database, a nearly-full slot, two prior loyalty orders and a pending cancellation order. Each member must speak. Complete the actual evaluation form in pen.
