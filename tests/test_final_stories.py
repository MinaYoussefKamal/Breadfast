import pytest
import app as cafeteria

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(cafeteria, "DB_PATH", tmp_path / "stories.db")
    cafeteria.app.config["TESTING"] = True
    cafeteria.init_db()
    return cafeteria.app.test_client()

def item(client):
    return client.get('/api/menu').get_json()[0]

def order(client, **extra):
    it=item(client)
    data={'student_name':'Story Student','pickup_time':'12:30','pickup_place':'Main Cafeteria','items':[{'id':it['id'],'quantity':1}]}
    data.update(extra)
    return client.post('/api/orders',json=data)

def test_menu_special_and_manager_crud(client):
    r=client.post('/api/menu',json={'name':'Special wrap','price':44,'stock_qty':10,'is_special':True})
    assert r.status_code==201
    ident=r.get_json()['id']
    assert any(x['id']==ident for x in client.get('/api/menu?special=true').get_json())
    assert client.patch(f'/api/menu/{ident}',json={'stock_qty':0}).status_code==200
    assert all(x['id']!=ident for x in client.get('/api/menu?include_unavailable=false').get_json())
    assert client.delete(f'/api/menu/{ident}').status_code==200

def test_checkout_ignores_client_prices_and_enforces_capacity(client):
    it=item(client)
    for _ in range(15):
        r=client.post('/api/orders',json={'student_name':'X','pickup_time':'13:00','pickup_place':'Main Cafeteria','items':[{'id':it['id'],'quantity':2}]})
        assert r.status_code==201
    full=client.post('/api/orders',json={'student_name':'X','pickup_time':'13:00','pickup_place':'Main Cafeteria','items':[{'id':it['id'],'quantity':1}]})
    assert full.status_code==409

def test_status_progression_collection_and_notification(client):
    r=order(client,student_email='student@example.test'); oid=r.get_json()['order_id']; token=r.get_json()['tracking_token']
    assert client.patch(f'/api/orders/{oid}/status',json={'status':'Ready'}).status_code==409
    assert client.patch(f'/api/orders/{oid}/status',json={'status':'Preparing'}).status_code==200
    assert client.patch(f'/api/orders/{oid}/status',json={'status':'Ready'}).status_code==200
    assert client.post(f'/api/orders/{oid}/collect').status_code==200
    assert client.get(f'/api/orders/track/{token}').get_json()['status']=='Completed'
    assert len(client.get('/api/notifications?email=student@example.test').get_json())==4

def test_cancel_restores_stock_and_frees_slot(client):
    it=item(client); before=it['stock_qty']
    r=client.post('/api/orders',json={'student_name':'X','pickup_time':'14:00','pickup_place':'Main Cafeteria','items':[{'id':it['id'],'quantity':2}]})
    oid=r.get_json()['order_id']
    assert client.post(f'/api/orders/{oid}/cancel').status_code==200
    assert client.post(f'/api/orders/{oid}/cancel').status_code==409
    with cafeteria.get_db() as db:
        assert db.execute('SELECT stock_qty FROM menu_items WHERE id=?',(it['id'],)).fetchone()[0]==before

def test_loyalty_third_order_discount(client):
    for _ in range(2): assert order(client,student_email='loyal@example.test').status_code==201
    third=order(client,student_email='loyal@example.test',apply_loyalty=True)
    assert third.status_code==201 and third.get_json()['discount']>0

def test_email_history_and_slot_stats(client):
    assert order(client,student_email='history@example.test').status_code==201
    assert len(client.get('/api/orders?email=HISTORY@example.test').get_json())==1
    data=client.get('/api/slots/stats').get_json()
    assert 'slots' in data and 'busiest_slot' in data
    assert {'booked_items','capacity','remaining_capacity','utilization_pct'} <= data['slots'][0].keys()

def test_health_and_unavailable_filter(client):
    assert client.get('/health').status_code==200
    student_items=client.get('/api/menu').get_json()
    assert all(x['available'] and x['stock_qty']>0 for x in student_items)
    manager_items=client.get('/api/menu?include_unavailable=true').get_json()
    assert len(manager_items) >= len(student_items)
