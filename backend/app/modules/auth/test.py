from sqlalchemy import select
from app.conftest import make_auth_headers, sent_emails
from app.modules.auth.enums import UserRole
from app.modules.orders.models import Order


async def test_signup_creates_starter_order_and_sends_verification_email(client, seeded_db):
    res = await client.post(
        "/api/auth/signup",
        json={
            "first_name": "New",
            "last_name": "Tester",
            "username": "new_tester",
            "email": "new_tester@example.com",
            "password": "password123",
        },
    )
    assert res.status_code == 201
    assert len(sent_emails) == 1
    assert sent_emails[0][0] == ["new_tester@example.com"]

    # Starter order with items was created automatically
    async with seeded_db() as session:
        orders = list((await session.execute(select(Order))).scalars().all())
        tester_orders = [o for o in orders if o.order_number.startswith("ORD-") and o.customer_id not in ("usr_alice", "usr_suspended")]
        assert len(tester_orders) == 1
        assert len(tester_orders[0].items) >= 1


async def test_login_requires_verified_account(client):
    await client.post(
        "/api/auth/signup",
        json={
            "first_name": "Unverified",
            "last_name": "User",
            "username": "unverified_user",
            "email": "unverified@example.com",
            "password": "password123",
        },
    )

    login_res = await client.post(
        "/api/auth/login",
        json={"email": "unverified@example.com", "password": "password123"},
    )
    assert login_res.status_code == 403


async def test_verified_login_and_me(client):
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "alice@techcorp.io", "password": "password123"},
    )
    assert login_res.status_code == 200
    data = login_res.json()
    assert data["user"]["email"] == "alice@techcorp.io"

    me_res = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["id"] == "usr_alice"


async def test_suspended_user_cannot_track_or_refund(client):
    headers = make_auth_headers("usr_suspended", "suspended@techcorp.io", UserRole.CUSTOMER)

    track_res = await client.get("/api/orders/ORD-5000/tracking", headers=headers)
    assert track_res.status_code == 403
    assert "suspended" in track_res.json()["detail"].lower()

    refund_res = await client.post(
        "/api/refunds",
        headers=headers,
        json={"order_id": "ORD-5000", "reason": "Test refund"},
    )
    assert refund_res.status_code == 403
    assert "suspended" in refund_res.json()["detail"].lower()
