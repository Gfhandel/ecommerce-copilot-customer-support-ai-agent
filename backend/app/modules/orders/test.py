from app.conftest import make_auth_headers
from app.modules.auth.enums import UserRole


async def test_customer_lists_only_own_orders(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders", headers=headers)
    assert res.status_code == 200
    order_numbers = {o["order_number"] for o in res.json()}
    assert order_numbers == {"ORD-1042", "ORD-2089"}


async def test_customer_cannot_view_another_customers_order(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders/ORD-5000", headers=headers)
    assert res.status_code == 403


async def test_verified_active_customer_can_track_order(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders/ORD-1042/tracking", headers=headers)
    assert res.status_code == 200
    assert res.json()["tracking_number"] == "FX-8931201948US"
