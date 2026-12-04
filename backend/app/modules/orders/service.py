from typing import List, Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ResourceNotFound
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.orders.models import Currency, Order
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import OrderDTO, OrderItemDTO, OrderTrackingDTO
from app.modules.refunds.service import RefundService


class OrderService:
    """Domain service for tenant-scoped e-commerce order queries and tracking."""

    def __init__(self, repo: OrderRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(record: Order) -> OrderDTO:
        item_dtos = [
            OrderItemDTO(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name if item.product else item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=round(item.quantity * item.unit_price, 2),
            )
            for item in (record.items or [])
        ]
        refund_dtos = [RefundService.to_dto(ref) for ref in (record.refunds or [])]
        total_refunded = round(sum(r.amount for r in refund_dtos), 2)

        return OrderDTO(
            id=record.id,
            customer_id=record.customer_id,
            carrier=OrderCarrier(record.carrier),
            tracking_number=record.tracking_number,
            status=OrderStatus(record.status),
            items=item_dtos,
            refunds=refund_dtos,
            total_amount=record.total_amount,
            currency=Currency(record.currency),
            refunded_amount=total_refunded,
            estimated_delivery=record.estimated_delivery,
            created_at=record.created_at,
        )

    async def get_order_by_id(self, order_id: str) -> OrderDTO:
        order = await self.repo.get_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        return self.to_dto(order)

    async def list_orders_for_customer(
        self,
        customer_id: Optional[str] = None,
    ) -> List[OrderDTO]:
        orders = await self.repo.list_orders(customer_id=customer_id)
        return [self.to_dto(o) for o in orders]

    async def get_order_tracking(self, order_id: str) -> OrderTrackingDTO:
        order = await self.get_order_by_id(order_id)
        carrier_slug = order.carrier.value.lower().replace(" ", "")
        tracking_url = f"https://track.{carrier_slug}.com?q={order.tracking_number}"
        
        return OrderTrackingDTO(
            order_id=order.id,
            carrier=order.carrier,
            tracking_number=order.tracking_number,
            status=order.status,
            estimated_delivery=order.estimated_delivery,
            tracking_url=tracking_url,
        )


def get_order_service(session: AsyncSession = Depends(get_db)) -> OrderService:
    """FastAPI dependency wiring AsyncSession -> OrderRepository -> OrderService."""
    return OrderService(OrderRepository(session))
