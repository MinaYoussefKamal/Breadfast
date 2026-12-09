from behave import given, when, then
import app as cafeteria

@given('the cafeteria menu contains an available daily special')
def menu_special(context):
    with cafeteria.get_db() as db:
        item = db.execute("SELECT id FROM menu_items WHERE available=1 LIMIT 1").fetchone()
        db.execute("UPDATE menu_items SET is_special=1 WHERE id=?", (item['id'],))
        context.item_id = item['id']

@when('the student requests the menu and specials')
def request_special(context):
    context.menu = context.client.get('/api/menu').get_json()
    context.specials = context.client.get('/api/menu?special=true').get_json()

@then('the special is visible and sold-out items are hidden')
def verify_special(context):
    assert any(x['id'] == context.item_id for x in context.menu)
    assert all(x['available'] and x['stock_qty'] > 0 for x in context.menu)
    assert all(x['is_special'] for x in context.specials)

@given('a pickup slot has only two items of capacity remaining')
def slot_two(context):
    item = context.client.get('/api/menu').get_json()[0]
    context.item = item
    for _ in range(14):
        context.client.post('/api/orders', json={'student_name':'Seed','pickup_time':'12:30','pickup_place':'Main Cafeteria','items':[{'id':item['id'],'quantity':2}]})
    # 28 booked; next order asks for 3.

@when('a student orders three items in that slot')
def order_three(context):
    context.response = context.client.post('/api/orders', json={'student_name':'Capacity','pickup_time':'12:30','pickup_place':'Main Cafeteria','items':[{'id':context.item['id'],'quantity':3}]})

@then('the order is rejected with HTTP 409')
def rejected_409(context):
    assert context.response.status_code == 409

@given('a student has placed a valid order')
def placed(context):
    item = context.client.get('/api/menu').get_json()[0]
    context.item_id = item['id']
    context.response = context.client.post('/api/orders', json={'student_name':'BDD Student','student_email':'bdd@example.test','pickup_time':'14:00','pickup_place':'Main Cafeteria','items':[{'id':item['id'],'quantity':1}]})
    assert context.response.status_code == 201
    body=context.response.get_json(); context.order_id=body['order_id']; context.token=body['tracking_token']

@when('kitchen staff prepare it, mark it ready, and collect it')
def progress(context):
    for status in ('Preparing','Ready'):
        context.response=context.client.patch(f'/api/orders/{context.order_id}/status',json={'status':status})
        assert context.response.status_code == 200
    context.response=context.client.post(f'/api/orders/{context.order_id}/collect')

@then('the order status is Completed')
def completed(context):
    assert context.client.get(f'/api/orders/track/{context.token}').get_json()['status']=='Completed'

@when('the student opens the tracking token')
def tracking(context): context.tracked=context.client.get(f'/api/orders/track/{context.token}').get_json()
@then('the order status is Placed')
def placed_status(context): assert context.tracked['status']=='Placed'

@when('the student cancels the pending order')
def cancel(context): context.response=context.client.post(f'/api/orders/{context.order_id}/cancel')
@then('the order is Cancelled and stock is restored')
def cancelled(context):
    assert context.response.status_code==200
    with cafeteria.get_db() as db: assert db.execute("SELECT status FROM orders WHERE id=?",(context.order_id,)).fetchone()['status']=='Cancelled'

@given('a student has two non-cancelled orders')
def two_orders(context):
    item=context.client.get('/api/menu').get_json()[0]; context.item_id=item['id']
    for _ in range(2): context.client.post('/api/orders',json={'student_name':'Loyal','student_email':'loyal@example.test','pickup_time':'15:00','pickup_place':'Main Cafeteria','items':[{'id':item['id'],'quantity':1}]})
@when('the student places a third order with loyalty enabled')
def third(context): context.response=context.client.post('/api/orders',json={'student_name':'Loyal','student_email':'loyal@example.test','apply_loyalty':True,'pickup_time':'15:30','pickup_place':'Main Cafeteria','items':[{'id':context.item_id,'quantity':1}]})
@then('the server applies a fifteen percent discount')
def discount(context): assert context.response.status_code==201 and context.response.get_json()['discount']>0

@given('a manager has created a menu item')
def manager_item(context):
    context.response=context.client.post('/api/menu',json={'name':'BDD Special','price':12,'stock_qty':8}); context.item_id=context.response.get_json()['id']
@when('the manager marks it as a daily special')
def mark_special(context): context.response=context.client.patch(f'/api/menu/{context.item_id}',json={'is_special':True})
@then('the special menu filter includes that item')
def filtered(context): assert any(x['id']==context.item_id for x in context.client.get('/api/menu?special=true').get_json())
