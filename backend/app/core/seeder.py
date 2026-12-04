import hashlib
from datetime import date, datetime, timezone
from sqlalchemy import func, select
from app.core.database import get_session
from app.core.deps import UserRole
from app.modules.auth.models import User
from app.modules.auth.utils import generate_passwd_hash
from app.modules.knowledge_base.models import KBActiveVersion, KBChunk, KBDocument
from app.modules.orders.models import Order, OrderCarrier, OrderItem, OrderStatus
from app.modules.products.models import Currency, Product
from app.modules.support.models import SupportTicket, TicketCategory, TicketStatus, TicketUrgency


async def seed_database_if_empty() -> None:
    """Populate initial e-commerce dummy data if the database is empty."""
    async with get_session() as session:
        order_count_stmt = select(func.count(Order.id))
        order_count = (await session.execute(order_count_stmt)).scalar() or 0
        if order_count > 0:
            return

        now = datetime.now(timezone.utc)
        demo_password_hash = generate_passwd_hash("password123")
        users = [
            User(
                id="usr_alice",
                username="alice",
                email="alice@techcorp.io",
                first_name="Alice",
                last_name="Johnson",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_bob",
                username="bob",
                email="bob@acme.org",
                first_name="Bob",
                last_name="Smith",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_carol",
                username="carol",
                email="carol.lead@techcorp.io",
                first_name="Carol",
                last_name="Martinez",
                role=UserRole.MANAGER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_david",
                username="david",
                email="david@globex.com",
                first_name="David",
                last_name="Brown",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
        ]
        for u in users:
            session.add(u)

        products = [
            Product(
                id="PROD-KB01",
                sku="KB-RGB-01",
                slug="mechanical-keyboard-rgb",
                name="Mechanical Keyboard RGB",
                description="Tactile mechanical gaming keyboard with per-key RGB lighting.",
                price=69.50,
                currency=Currency.USD,
                stock_quantity=42,
                created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
            ),
            Product(
                id="PROD-DP01",
                sku="DP-EXT-01",
                slug="extended-desk-pad",
                name="Extended Desk Pad",
                description="Water-resistant stitched-edge XXL desk mat.",
                price=15.00,
                currency=Currency.USD,
                stock_quantity=120,
                created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
            ),
            Product(
                id="PROD-MN01",
                sku="MN-4K-144",
                slug="27-inch-4k-144hz-gaming-monitor",
                name="27-inch 4K 144Hz Gaming Monitor",
                description="IPS 1ms UHD 144Hz HDR gaming display.",
                price=349.00,
                currency=Currency.USD,
                stock_quantity=15,
                created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
            ),
            Product(
                id="PROD-LP01",
                sku="LP-PRO-32",
                slug="pro-ultra-laptop-32gb-ram",
                name="Pro Ultra Laptop 32GB RAM",
                description="16-inch workstation laptop with 32GB unified memory.",
                price=1299.00,
                currency=Currency.USD,
                stock_quantity=8,
                created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
            ),
            Product(
                id="PROD-DK01",
                sku="DK-ERG-01",
                slug="ergonomic-standing-desk",
                name="Ergonomic Standing Desk",
                description="Dual-motor sit-stand desk frame with bamboo top.",
                price=450.00,
                currency=Currency.USD,
                stock_quantity=19,
                created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
            ),
        ]
        for p in products:
            session.add(p)

        orders = [
            Order(
                id="ORD-1042",
                customer_id="usr_alice",
                carrier=OrderCarrier.FEDEX,
                tracking_number="FX-8931201948US",
                status=OrderStatus.IN_TRANSIT,
                total_amount=84.50,
                currency=Currency.USD,
                estimated_delivery=date(2026, 12, 2),
                created_at=datetime(2026, 11, 20, 10, 20, 0, tzinfo=timezone.utc),
            ),
            Order(
                id="ORD-2089",
                customer_id="usr_alice",
                carrier=OrderCarrier.UPS,
                tracking_number="UPS-449102837190",
                status=OrderStatus.DELIVERED,
                total_amount=349.00,
                currency=Currency.USD,
                estimated_delivery=date(2026, 11, 25),
                created_at=datetime(2026, 11, 22, 14, 50, 0, tzinfo=timezone.utc),
            ),
            Order(
                id="ORD-3011",
                customer_id="usr_bob",
                carrier=OrderCarrier.DHL,
                tracking_number="DHL-992104812",
                status=OrderStatus.PROCESSING,
                total_amount=1299.00,
                currency=Currency.USD,
                estimated_delivery=date(2026, 12, 5),
                created_at=datetime(2026, 11, 24, 9, 25, 0, tzinfo=timezone.utc),
            ),
            Order(
                id="ORD-9001",
                customer_id="usr_david",
                carrier=OrderCarrier.FEDEX,
                tracking_number="FX-7710293847US",
                status=OrderStatus.DELIVERED,
                total_amount=450.00,
                currency=Currency.USD,
                estimated_delivery=date(2026, 11, 25),
                created_at=datetime(2026, 11, 25, 12, 5, 0, tzinfo=timezone.utc),
            ),
        ]
        for ord_rec in orders:
            session.add(ord_rec)

        order_items = [
            OrderItem(order_id="ORD-1042", product_id="PROD-KB01", quantity=1, unit_price=69.50),
            OrderItem(order_id="ORD-1042", product_id="PROD-DP01", quantity=1, unit_price=15.00),
            OrderItem(order_id="ORD-2089", product_id="PROD-MN01", quantity=1, unit_price=349.00),
            OrderItem(order_id="ORD-3011", product_id="PROD-LP01", quantity=1, unit_price=1299.00),
            OrderItem(order_id="ORD-9001", product_id="PROD-DK01", quantity=1, unit_price=450.00),
        ]
        for oi in order_items:
            session.add(oi)

        tickets = [
            SupportTicket(
                id="TK-101",
                customer_id="usr_alice",
                subject="RGB Keyboard Firmware Configuration",
                category=TicketCategory.HARDWARE,
                description="Customer requested Linux driver download link for mechanical keyboard RGB lighting profiles.",
                urgency=TicketUrgency.LOW,
                status=TicketStatus.RESOLVED,
                created_at=datetime(2026, 11, 21, 11, 0, 0, tzinfo=timezone.utc),
                assigned_to="usr_carol",
            ),
        ]
        for t in tickets:
            session.add(t)

        session.add(KBActiveVersion(id=1, active_version="v1"))

        seed_kb = [
            (
                "kb_ret_01",
                "Return & Refund Policy",
                "Customers can return eligible items within 30 days of delivery in original packaging. "
                "Refunds of $100 or less are auto-approved upon return initiation. Refunds exceeding $100 "
                "require explicit manager approval. Damaged on arrival items are eligible for immediate replacement "
                "or full refund regardless of delivery date.",
            ),
            (
                "kb_ship_01",
                "Shipping & Delivery Times",
                "Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days. "
                "Orders over $50 qualify for free standard shipping. Tracking numbers are generated within "
                "24 hours of dispatch via FedEx, UPS, or DHL.",
            ),
            (
                "kb_warr_01",
                "Hardware Warranty Coverage",
                "All electronics and peripherals carry a 1-year limited hardware warranty covering manufacturing "
                "defects. Physical damage or water exposure is not covered. Extended warranty can be added within "
                "14 days of purchase.",
            ),
            (
                "kb_esc_01",
                "Customer Support Escalation Guidelines",
                "If a customer request cannot be satisfied by standard tools, or requires exception handling, "
                "agents should issue a human escalation request. Escalated tickets receive high priority and "
                "a human support specialist will respond within 15 minutes.",
            ),
        ]
        session.add(
            KBDocument(
                id="doc_policies",
                title="Store Policies & Guidelines",
                created_at=now,
            )
        )
        await session.flush()

        for doc_id, title, content in seed_kb:
            chunk_hash = hashlib.sha256(content.encode()).hexdigest()
            session.add(
                KBChunk(
                    id=doc_id,
                        document_id="doc_policies",
                    title=title,
                    content=content,
                    version="v1",
                    chunk_hash=chunk_hash,
                    created_at=now,
                )
            )

        await session.commit()
