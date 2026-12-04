from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class TicketUrgency(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"


class TicketCategory(str, Enum):
    GENERAL_SUPPORT = "GENERAL_SUPPORT"
    REFUNDS = "REFUNDS"
    HARDWARE = "HARDWARE"
    SHIPPING = "SHIPPING"
    ACCOUNT = "ACCOUNT"
    HUMAN_ESCALATION = "HUMAN_ESCALATION"


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[TicketCategory] = mapped_column(
        SAEnum(TicketCategory, values_callable=lambda e: [m.value for m in e], native_enum=False, length=64),
        nullable=False,
        default=TicketCategory.GENERAL_SUPPORT,
    )
    description: Mapped[str] = mapped_column(String(2048), nullable=False)
    urgency: Mapped[TicketUrgency] = mapped_column(
        SAEnum(TicketUrgency, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
        default=TicketUrgency.MEDIUM,
    )
    status: Mapped[TicketStatus] = mapped_column(
        SAEnum(TicketStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
        default=TicketStatus.OPEN,
    )
    assigned_to: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
