from app.core.database import Base, engine
from app.core.seeder import seed_database_if_empty
from app.modules.auth.models import User  # noqa: F401
from app.modules.knowledge_base.models import KBActiveVersion, KBChunk, KBDocument  # noqa: F401
from app.modules.orders.models import Order, OrderItem  # noqa: F401
from app.modules.products.models import Product  # noqa: F401
from app.modules.refunds.models import Refund  # noqa: F401
from app.modules.support.models import SupportTicket  # noqa: F401
from app.modules.threads.models import ChatMessage, ThreadMetadata  # noqa: F401


async def init_database() -> None:
    """Create database tables if they do not exist and run initial seeding."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await seed_database_if_empty()
