# Jira Story Acceptance Criteria — BreadFast

## Epic 1 — Menu & Availability (SCRUM-9)

### SCRUM-5 — US2: Manage Daily Menu Items (Manager)
- **Given** a manager is using the kitchen menu controls, **when** they submit a valid new menu item, **then** the item is saved and appears in the menu.
- **Given** a menu item already exists, **when** the manager edits its details, stock, availability, or special flag, **then** the saved item reflects the changes.
- **Given** a menu item exists, **when** the manager deletes it, **then** it is no longer returned as an active menu item.
- **Given** the manager submits invalid item data, **when** the API validates the request, **then** it returns a clear client error and does not persist invalid data.

### SCRUM-6 — US1: View Menu and Item Availability
- **Given** the application has menu items, **when** a student opens the ordering page or requests `GET /api/menu`, **then** the menu displays item names, descriptions, prices, and availability information.
- **Given** a menu item is available, **when** a student views the menu, **then** the item can be selected for ordering.

### SCRUM-7 — US3: Hide Sold-Out Items Automatically
- **Given** a menu item has `stock_qty <= 0` or `available == 0`, **when** a student requests the default menu, **then** that item is hidden from the student menu.
- **Given** kitchen or manager staff need to inspect unavailable items, **when** they request `GET /api/menu?include_unavailable=true`, **then** unavailable and sold-out items are included in the response.

### SCRUM-8 — US4 (Stretch): Highlight Daily Specials
- **Given** a menu item has `is_special` enabled, **when** a student views the menu, **then** the item is visually identified as a daily special.
- **Given** a client requests `GET /api/menu?special=true`, **when** the request is processed, **then** only special menu items are returned, subject to the availability filter unless unavailable items are explicitly included.

## Epic 2 — Cart & Checkout (SCRUM-15)

### SCRUM-11 — US5: Add Items to Cart
- **Given** a student selects an available menu item, **when** they add it to the cart, **then** the item and quantity appear in the cart and persist across page reloads using the client-side cart storage.
- **Given** a cart line has a quantity below 1 or above `MAX_QUANTITY_PER_ITEM`, **when** checkout is submitted, **then** the server rejects the quantity and creates no order.
- **Given** a cart contains an item that is no longer available or sufficiently stocked, **when** checkout is submitted, **then** the server rejects the invalid line rather than trusting stale browser state.

### SCRUM-12 — US6: Select Pickup Time Slot and Place Order
- **Given** a student has a non-empty cart and valid checkout details, **when** they submit a pickup slot, pickup place, payment method, and optional notes, **then** the server creates an order with a tracking token.
- **Given** checkout contains client-supplied prices or totals, **when** the server calculates the order, **then** it uses authoritative menu prices and server-side calculations.
- **Given** checkout data is missing or invalid, **when** the request is validated, **then** the API returns a clear error and creates no order.

### SCRUM-13 — US7: Validate Slot Capacity Limits (Key Rule)
- **Given** a pickup slot has a defined item capacity and existing non-cancelled orders, **when** a new order would cause booked items to exceed that capacity, **then** `POST /api/orders` returns HTTP `409 Conflict` and does not create the order.
- **Given** an order in the slot is Cancelled, **when** remaining capacity is calculated, **then** that cancelled order is excluded from booked capacity.
- **Given** a pickup slot has enough remaining capacity, **when** a valid order is placed, **then** its item quantities are counted against the slot capacity.

### SCRUM-14 — US8 (Stretch): Apply Loyalty Points Discount
- **Given** a student email has two previous qualifying non-cancelled orders, **when** the student places the next qualifying order with loyalty enabled, **then** the server applies the 15% discount.
- **Given** the client submits a manipulated price, subtotal, or discount amount, **when** the server calculates checkout, **then** all totals and the eligible discount are calculated from trusted server-side data.
- **Given** an order is Cancelled, **when** qualifying order history is counted, **then** that cancelled order does not advance the qualifying-order count.

## Epic 3 — Kitchen Workflow Board (SCRUM-10)

### SCRUM-16 — US9: View Incoming Orders Queue
- **Given** students have placed orders, **when** kitchen staff open `/kitchen` or request `GET /api/orders`, **then** the queue displays the available order details and line items.
- **Given** a status filter is supplied, **when** kitchen staff request `GET /api/orders?status=...`, **then** only orders matching that status are returned.

### SCRUM-17 — US10: Update Order Status Progression
- **Given** an order is Placed, **when** kitchen staff change it to Preparing, **then** the API accepts the valid transition and records the status update.
- **Given** an order is Preparing, **when** kitchen staff change it to Ready, **then** the API accepts the valid transition and records the status update.
- **Given** an order is Ready, **when** kitchen staff change it to Completed, **then** the API accepts the valid transition.
- **Given** a requested transition is not permitted, **when** the status endpoint validates it, **then** the API rejects the transition without changing the order.
- **Given** an order status changes, **when** the change is saved, **then** a corresponding student notification is recorded if notifications are enabled by the application requirements.

### SCRUM-18 — US11: Mark Order as Collected
- **Given** an order is Ready, **when** kitchen staff use the collect action, **then** the order becomes Completed.
- **Given** an order is not Ready, **when** staff attempt to collect it, **then** the API rejects the invalid collection action.
- **Given** an order is collected, **when** the student checks tracking, **then** the Completed status is visible.

## Epic 4 — Student Order Status & History (SCRUM-23)

### SCRUM-19 — US13: Track Live Order Status
- **Given** a student has a valid tracking token, **when** they request `GET /api/orders/track/<tracking_token>`, **then** the API returns the associated order and current status.
- **Given** the order status changes, **when** the tracking page refreshes its status, **then** the latest status is displayed.
- **Given** a tracking token is invalid, **when** it is requested, **then** the API returns an appropriate not-found response without exposing another order.

### SCRUM-20 — US14: View Order History
- **Given** a student supplies their email address, **when** they request `GET /api/orders?email=...`, **then** the response contains the matching student's order history.
- **Given** a student requests history for an email address, **when** the results are returned, **then** orders belonging to other email addresses are not included.

### SCRUM-21 — US15: Cancel Pending Order
- **Given** an order is Placed, **when** the student submits the cancellation request, **then** the order becomes Cancelled.
- **Given** an order is successfully cancelled, **when** inventory and slot usage are recalculated, **then** the ordered stock is restored and the slot capacity is freed.
- **Given** an order has progressed beyond Placed, **when** a cancellation is requested, **then** the API rejects the cancellation and leaves the order unchanged.

### SCRUM-22 — US16 (Stretch): Order Status Notifications
- **Given** an order is placed, progressed, completed, or cancelled, **when** the event is saved, **then** a corresponding notification is stored.
- **Given** a student requests `GET /api/notifications`, **when** notifications are retrieved, **then** the response exposes the relevant order status messages.
- **Given** the student UI loads notifications, **when** new order events exist, **then** the student can see the corresponding updates.

## Cross-epic stretch story

### SCRUM-24 — US12 (Stretch): View Busy-Slot Statistics
- **Given** pickup slots have orders, **when** a client requests `GET /api/slots`, **then** each slot reports booked items, capacity, and remaining capacity.
- **Given** slot usage exists, **when** a client requests `GET /api/slots/stats`, **then** the response includes utilization percentage and identifies the busiest slot.
- **Given** students and kitchen staff view their respective pages, **when** slot statistics are loaded, **then** useful capacity information is displayed.

