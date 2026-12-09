from pydantic import BaseModel
from pydantic_ai import Agent

from app.core.config import settings
from app.modules.support.enums import TicketCategory, TicketUrgency


class TicketClassification(BaseModel):
    category: TicketCategory
    urgency: TicketUrgency


CLASSIFIER_PROMPT = (
    "You classify e-commerce customer support tickets. "
    "Given the ticket subject and description, select the most accurate TicketCategory "
    "and TicketUrgency."
)


def create_ticket_classifier_agent() -> Agent[None, TicketClassification]:
    return Agent(
        settings.active_model,
        output_type=TicketClassification,
        system_prompt=CLASSIFIER_PROMPT,
    )


ticket_classifier_agent = create_ticket_classifier_agent()


async def classify_ticket_with_agent(subject: str, description: str) -> TicketClassification:
    """Use the Pydantic AI classifier agent to select ticket category and urgency."""
    result = await ticket_classifier_agent.run(
        f"Subject: {subject.strip()}\nDescription: {description.strip()}"
    )
    return result.output
