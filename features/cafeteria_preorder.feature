Feature: BreadFast cafeteria pre-order
  Scenario: Student sees available menu and specials
    Given the cafeteria menu contains an available daily special
    When the student requests the menu and specials
    Then the special is visible and sold-out items are hidden

  Scenario: Pickup slot capacity is enforced
    Given a pickup slot has only two items of capacity remaining
    When a student orders three items in that slot
    Then the order is rejected with HTTP 409

  Scenario: Kitchen progresses and collects an order
    Given a student has placed a valid order
    When kitchen staff prepare it, mark it ready, and collect it
    Then the order status is Completed

  Scenario: Student tracks an order
    Given a student has placed a valid order
    When the student opens the tracking token
    Then the order status is Placed

  Scenario: Student cancels a pending order
    Given a student has placed a valid order
    When the student cancels the pending order
    Then the order is Cancelled and stock is restored

  Scenario: Loyalty reward applies on the third order
    Given a student has two non-cancelled orders
    When the student places a third order with loyalty enabled
    Then the server applies a fifteen percent discount

  Scenario: Menu manager toggles a special
    Given a manager has created a menu item
    When the manager marks it as a daily special
    Then the special menu filter includes that item
