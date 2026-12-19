import logging

from langchain_core.tools import tool, InjectedToolArg
from typing import Annotated

from smartdesk.jira_client import JiraClient
from smartdesk.schemas import CreateTicketInput, TicketStatusInput
from smartdesk.guardrails import sanitize_ticket_response

logger = logging.getLogger(__name__)

jira_client = JiraClient()

@tool(args_schema=CreateTicketInput)
def create_ticket(
    summary: str,
    description: str,
    category: str,
    employee_email: Annotated[str, InjectedToolArg],
    priority: str = "Medium"
) -> dict:
    """Create an IT or HR support ticket after employee approval."""

    logger.info("Creating Jira support ticket")

    result = jira_client.create_ticket(
        summary=summary,
        description=description,
        category=category,
        employee_email=employee_email,
        priority=priority
    )

    return {
        "ticket_key": result["key"],
        "status": "created",
        "url": f"{jira_client.base_url}/browse/{result['key']}"
    }

@tool(args_schema=TicketStatusInput)
def get_ticket_status(
    ticket_key: str | None = None,
    employee_email: Annotated[str | None, InjectedToolArg] = None
) -> list[dict]:
    """Retrieve support ticket status by ticket number or employee email."""

    logger.info("Retrieving Jira ticket status")

    if ticket_key:
        ticket = jira_client.get_ticket(ticket_key)
        tickets = [ticket] if ticket is not None else []

    elif employee_email:
        tickets = jira_client.search_tickets(employee_email)

    else:
        raise ValueError(
            "Ticket number or employee email is required"
        )

    return [
        sanitize_ticket_response(ticket).model_dump()
        for ticket in tickets
    ]