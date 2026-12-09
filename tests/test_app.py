import app as cafeteria
import pytest


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Every test gets its own throw-away database."""
    monkeypatch.setattr(cafeteria, "DB_PATH", tmp_path / "test_cafeteria.db")
    cafeteria.app.config["TESTING"] = True
    cafeteria.init_db()


@pytest.fixture
def client():
    return cafeteria.app.test_client()


def first_available_item(client):
    return next(item for item in client.get("/api/menu").get_json() if item["available"])


def valid_order(item_id, **overrides):
    order = {
        "student_name": "Test Student",
        "pickup_time": "12:30",
        "pickup_place": "Main Cafeteria",
        "items": [{"id": item_id, "quantity": 2}],
    }
    order.update(overrides)
    return order


def test_pages_load(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"Today's menu" in home.data
    assert b"Library Kiosk" in home.data
    assert client.get("/kitchen").status_code == 200


def test_menu_api_returns_items_with_contract_fields(client):
    items = client.get("/api/menu").get_json()
    assert len(items) >= 1
    assert {"id", "name", "description", "price", "emoji", "available"} <= items[0].keys()


def test_order_can_be_created_and_listed(client):
    item = first_available_item(client)
    response = client.post("/api/orders", json=valid_order(item["id"]))
    assert response.status_code == 201
    body = response.get_json()
    assert body["total"] == round(item["price"] * 2, 2)
    assert body["tracking_token"]

    orders = client.get("/api/orders").get_json()
    assert orders[0]["id"] == body["order_id"]
    assert orders[0]["status"] == "Placed"
    assert orders[0]["items"][0]["quantity"] == 2
    tracked = client.get(f"/api/orders/track/{body['tracking_token']}")
    assert tracked.status_code == 200
    assert tracked.get_json()["id"] == body["order_id"]
    assert "tracking_token" not in tracked.get_json()


def test_order_tracking_requires_a_valid_token(client):
    response = client.get("/api/orders/track/not-a-real-token")
    assert response.status_code == 404


def test_order_accepts_supported_payment_method_and_rejects_unknown(client):
    item = first_available_item(client)
    order = valid_order(item["id"], payment_method="Campus card")
    response = client.post("/api/orders", json=order)
    assert response.status_code == 201
    assert client.get("/api/orders").get_json()[0]["payment_method"] == "Campus card"
    invalid = client.post("/api/orders", json=valid_order(item["id"], payment_method="Online payment"))
    assert invalid.status_code == 400


def test_order_notes_are_available_to_kitchen_and_customer_tracking(client):
    item = first_available_item(client)
    response = client.post(
        "/api/orders",
        json=valid_order(item["id"], notes="No mayo, extra napkins."),
    )
    assert response.status_code == 201
    order_id = response.get_json()["order_id"]
    token = response.get_json()["tracking_token"]

    kitchen_order = next(
        order for order in client.get("/api/orders").get_json()
        if order["id"] == order_id
    )
    tracked_order = client.get(f"/api/orders/track/{token}").get_json()
    assert kitchen_order["notes"] == "No mayo, extra napkins."
    assert tracked_order["notes"] == "No mayo, extra napkins."


def test_order_rejects_overlong_special_instructions(client):
    item = first_available_item(client)
    response = client.post(
        "/api/orders",
        json=valid_order(item["id"], notes="x" * (cafeteria.MAX_NOTES_LENGTH + 1)),
    )
    assert response.status_code == 400


def test_order_ignores_client_supplied_price_and_total(client):
    item = first_available_item(client)
    response = client.post(
        "/api/orders",
        json=valid_order(item["id"], price=0, total=0, items=[{"id": item["id"], "quantity": 2, "price": 0}]),
    )
    assert response.status_code == 201
    assert response.get_json()["total"] == round(item["price"] * 2, 2)


def test_order_service_lists_items_for_each_order(client):
    item = first_available_item(client)
    first = client.post("/api/orders", json=valid_order(item["id"])).get_json()["order_id"]
    second = client.post("/api/orders", json=valid_order(item["id"], student_name="Second Student")).get_json()["order_id"]
    orders = {order["id"]: order for order in client.get("/api/orders").get_json()}
    assert orders[first]["items"][0]["item_name"] == item["name"]
    assert orders[second]["student_name"] == "Second Student"


def test_duplicate_cart_lines_are_merged(client):
    item = first_available_item(client)
    items = [{"id": item["id"], "quantity": 1}, {"id": item["id"], "quantity": 2}]
    assert client.post("/api/orders", json=valid_order(item["id"], items=items)).status_code == 201
    assert client.get("/api/orders").get_json()[0]["items"][0]["quantity"] == 3


def test_order_rejects_empty_cart(client):
    response = client.post("/api/orders", json=valid_order(1, items=[]))
    assert response.status_code == 400


@pytest.mark.parametrize("field,value", [
    ("student_name", "   "),
    ("student_name", "x" * 81),
    ("pickup_time", "25:99"),
    ("pickup_time", "noon"),
    ("pickup_place", "The Moon"),
])
def test_order_rejects_invalid_details(client, field, value):
    item = first_available_item(client)
    response = client.post("/api/orders", json=valid_order(item["id"], **{field: value}))
    assert response.status_code == 400


@pytest.mark.parametrize("quantity", [0, -1, 21, "abc", None])
def test_order_rejects_invalid_quantity(client, quantity):
    item = first_available_item(client)
    items = [{"id": item["id"], "quantity": quantity}]
    assert client.post("/api/orders", json=valid_order(item["id"], items=items)).status_code == 400


def test_merged_quantity_over_limit_is_rejected(client):
    item = first_available_item(client)
    items = [{"id": item["id"], "quantity": 15}, {"id": item["id"], "quantity": 15}]
    assert client.post("/api/orders", json=valid_order(item["id"], items=items)).status_code == 400


def test_order_rejects_non_json_body(client):
    assert client.post("/api/orders", data="nope").status_code == 400


def test_order_rejects_unknown_item(client):
    assert client.post("/api/orders", json=valid_order(9999)).status_code == 400


def test_order_rejects_unavailable_item(client):
    unavailable = next(i for i in client.get("/api/menu?include_unavailable=true").get_json() if not i["available"])
    response = client.post("/api/orders", json=valid_order(unavailable["id"]))
    assert response.status_code == 409


def test_kitchen_can_update_status(client):
    item = first_available_item(client)
    order_id = client.post("/api/orders", json=valid_order(item["id"])).get_json()["order_id"]
    skipped = client.patch(f"/api/orders/{order_id}/status", json={"status": "Ready"})
    assert skipped.status_code == 409
    preparing = client.patch(f"/api/orders/{order_id}/status", json={"status": "Preparing"})
    assert preparing.status_code == 200
    response = client.patch(f"/api/orders/{order_id}/status", json={"status": "Ready"})
    assert response.status_code == 200
    assert client.get("/api/orders").get_json()[0]["status"] == "Ready"


def test_status_update_validation(client):
    assert client.patch("/api/orders/1/status", json={"status": "Nonsense"}).status_code == 400
    assert client.patch("/api/orders/9999/status", json={"status": "Ready"}).status_code == 404


def test_availability_update(client):
    item = first_available_item(client)
    assert client.patch(f"/api/menu/{item['id']}/availability", json={"available": False}).status_code == 200
    menu = {i["id"]: i for i in client.get("/api/menu?include_unavailable=true").get_json()}
    assert menu[item["id"]]["available"] == 0
    assert client.patch(f"/api/menu/{item['id']}/availability", json={"available": "no"}).status_code == 400
    assert client.patch("/api/menu/9999/availability", json={"available": True}).status_code == 404
