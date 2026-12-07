from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.auth.models import User
from app.modules.orders.models import Order
from app.modules.refunds.models import Refund, RefundStatus


class RefundRepository:
    """Data-access repository for Refund ORM records and order refund updates."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, refund_id: str) -> Optional[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.id == refund_id)
            .options(selectinload(Refund.order).selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_order_by_id(self, order_id: str) -> Optional[Order]:
        stmt = (
            select(Order)
            .where(or_(Order.id == order_id, Order.order_number == order_id))
            .options(selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_order_id(self, order_id: str) -> List[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.order_id == order_id)
            .order_by(Refund.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending(self) -> List[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.status == RefundStatus.PENDING_APPROVAL)
            .order_by(Refund.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_customer_email(self, customer_id: str) -> Optional[str]:
        stmt = select(User.email).where(User.id == customer_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def save_refund(self, refund: Refund) -> Refund:
        self.session.add(refund)
        await self.session.commit()
        await self.session.refresh(refund)
        return refund

    async def add_refund_and_update_order(self, refund: Refund, order: Order) -> Refund:
        self.session.add(refund)
        await self.session.commit()
        await self.session.refresh(refund)
        await self.session.refresh(order)
        return refund
