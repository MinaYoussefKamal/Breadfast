# Agile Evaluation Handoff


| Issue | Story | Given / When / Then acceptance criteria |
|---|---|---|
| SCRUM-5 | Manage daily menu items | Given a manager is on the kitchen page, when they create/edit/delete an item or change availability, stock, or special flag, then the menu API persists the change and returns validation errors for invalid input. |
| SCRUM-6 | View menu and availability | Given a student opens `/`, when the menu loads, then available items show name, description, price, and availability. |
| SCRUM-7 | Hide sold-out items | Given an item has zero stock or is unavailable, when the student requests the default menu, then it is hidden; when the kitchen requests `include_unavailable=true`, then it is included. |
| SCRUM-8 | Highlight daily specials | Given an item is marked special, when a student views the menu or requests `special=true`, then it is highlighted/returned as a special. |
| SCRUM-9 | Menu and availability epic | Given menu data changes, when student and kitchen pages refresh, then both reflect the same persisted menu and stock state. |
| SCRUM-10 | Kitchen workflow epic | Given orders exist, when kitchen staff open the dashboard, then they can inspect and progress orders through valid states. |
| SCRUM-11 | Add items to cart | Given a student selects an available item, when they add/change quantity, then the cart persists locally and the server rejects quantities outside 1–20. |
| SCRUM-12 | Select pickup and place order | Given a non-empty cart and valid student/pickup details, when checkout is submitted, then an order and private tracking token are created. |
| SCRUM-13 | Validate slot capacity | Given a pickup slot has a fixed item capacity, when a new order would exceed it, then the API returns HTTP 409 and creates no order. |
| SCRUM-14 | Loyalty discount | Given a student email has two prior non-cancelled orders, when the third order opts into loyalty, then the server applies 15% and ignores client-supplied prices/totals. |
| SCRUM-15 | Cart and checkout epic | Given a student has selected menu items, when they check out, then validated cart lines become a server-priced order for a pickup slot. |
| SCRUM-16 | View incoming orders | Given orders are placed, when kitchen staff open/filter the queue, then matching orders and their line items are displayed. |
| SCRUM-17 | Update order status | Given an order is Placed, Preparing, or Ready, when kitchen staff choose its next permitted state, then the server enforces the progression and records a notification. |
| SCRUM-18 | Mark order collected | Given an order is Ready, when staff collect it, then its status becomes Completed and the student can see the change. |
| SCRUM-19 | Track live order status | Given a student has a tracking token, when they open tracking, then the API returns the order and the page refreshes its status. |
| SCRUM-20 | View order history | Given a student email, when they request history, then only that email's orders are returned. |
| SCRUM-21 | Cancel pending order | Given an order is Placed, when the student cancels it, then it becomes Cancelled, stock is restored, and slot capacity is freed. |
| SCRUM-22 | Order notifications | Given an order is placed, progressed, completed, or cancelled, when the student requests notifications, then the corresponding messages are returned. |
| SCRUM-23 | Student status and history epic | Given a student has previous or current orders, when they use tracking/history, then they can follow status and retrieve their own email-filtered history. |
| SCRUM-24 | Busy-slot statistics | Given pickup slots have bookings, when a student or kitchen requests slot statistics, then booked items, capacity, remaining capacity, utilization, and busiest slot are shown. |


