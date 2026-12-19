from typing import Literal
from langgraph.graph import MessagesState


class SmartDeskState(MessagesState):

    intent: Literal[
        "knowledge_search",
        "create_ticket",
        "ticket_status",
        "general"
    ] | None

    sources: list[str]
    answer_found: bool
    offer_ticket: bool
    ticket_summary: str | None
    ticket_description: str | None
    ticket_category: Literal["IT", "HR"] | None
    ticket_priority: str | None
    ticket_approved: bool | None
    active_workflow: Literal["create_ticket", "ticket_status"] | None
    employee_email: str | None
    ticket_key: str | None
    matching_tickets: list[dict]