import re
from langgraph.graph import StateGraph, START, END
from smartdesk.state import SmartDeskState
from smartdesk.orchestrator import orchestrator_node
from langchain_core.messages import AIMessage
from smartdesk.rag_agent import run_rag_agent
from langgraph.checkpoint.memory import InMemorySaver
from smartdesk.llm import llm
from smartdesk.schemas import TicketDraft
from smartdesk.prompts import TICKET_COLLECTION_PROMPT
from langchain_core.messages import SystemMessage
from langgraph.types import interrupt
from smartdesk.tools.ticket_tools import create_ticket
from smartdesk.schemas import CreateTicketInput
from smartdesk.config import JIRA_PROJECT_KEY
from smartdesk.tools.ticket_tools import get_ticket_status
from smartdesk.prompts import GENERAL_SYSTEM_PROMPT

ticket_collection_llm = llm.with_structured_output(
    TicketDraft,
    method="json_schema",
    strict=True
)

def route_intent(state: SmartDeskState) -> str:
    return state["intent"] or "general"

def rag_node(state: SmartDeskState) -> dict:

    response = run_rag_agent(state["messages"])

    return {
        "messages": [
            AIMessage(content=response.answer)
        ],
        "sources": response.sources,
        "answer_found": response.answer_found,
        "offer_ticket": response.offer_ticket
    }


def create_ticket_node(state: SmartDeskState) -> dict:
    draft = ticket_collection_llm.invoke(
        [SystemMessage(content=TICKET_COLLECTION_PROMPT)]
        + state["messages"]
    )

    ticket_details = {
        "ticket_summary": draft.summary or state.get("ticket_summary"),
        "ticket_description": draft.description or state.get("ticket_description"),
        "ticket_category": draft.category or state.get("ticket_category"),
        "ticket_priority": draft.priority or state.get("ticket_priority"),
        "active_workflow": "create_ticket"
    }

    missing_fields = []

    for field in ["summary", "description", "category"]:
        if not ticket_details[f"ticket_{field}"]:
            missing_fields.append(field)

    if missing_fields:
        return {
            **ticket_details,
            "messages": [
                AIMessage(
                    content=f"Please provide the following ticket details: "
                            f"{', '.join(missing_fields)}."
                )
            ]
        }

    return ticket_details

def collect_email_node(state: SmartDeskState) -> dict:
    employee_email = state.get("employee_email")

    while not isinstance(employee_email, str) or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        employee_email.strip()
    ):
        employee_email = interrupt(
            "Please provide a valid employee email address."
        )

    return {
        "employee_email": employee_email.strip().lower()
    }

def approve_ticket_node(state: SmartDeskState) -> dict:
    approval = interrupt({
        "message": "Please review and approve the ticket.",
        "summary": state["ticket_summary"],
        "description": state["ticket_description"],
        "category": state["ticket_category"],
        "priority": state.get("ticket_priority") or "Medium",
        "employee_email": state["employee_email"]
    })

    return {
        "ticket_approved": approval is True
    }

def reset_ticket_state() -> dict:
    return {
        "ticket_summary": None,
        "ticket_description": None,
        "ticket_category": None,
        "ticket_priority": None,
        "ticket_approved": None,
        "employee_email": None,
        "active_workflow": None
    }

def execute_ticket_node(state: SmartDeskState) -> dict:
    if state.get("ticket_approved") is not True:
        return {
            "messages": [
                AIMessage(content="Ticket creation cancelled.")
            ],
            **reset_ticket_state()
        }

    ticket_input = CreateTicketInput(
        summary=state["ticket_summary"],
        description=state["ticket_description"],
        category=state["ticket_category"],
        priority=state.get("ticket_priority") or "Medium",
        employee_email=state["employee_email"]
    )

    result = create_ticket.invoke(ticket_input.model_dump())

    return {
        "messages": [
            AIMessage(
                content=f"Ticket {result['ticket_key']} created successfully.\n"
                        f"View ticket: {result['url']}"
            )
        ],
        **reset_ticket_state()
    }

def extract_ticket_key(text: str) -> str | None:
    pattern = rf"\b{re.escape(JIRA_PROJECT_KEY)}-\d+\b"

    match = re.search(pattern, text, re.IGNORECASE)

    return match.group().upper() if match else None


def ticket_status_node(state: SmartDeskState) -> dict:
    user_message = state["messages"][-1].content
    ticket_key = extract_ticket_key(user_message)

    # Scenario 1: Lookup by ticket number
    if ticket_key:
        tickets = get_ticket_status.invoke({
            "ticket_key": ticket_key
        })

        return {
            "messages": [
                AIMessage(
                    content=format_ticket_status(tickets[0])
                    if tickets else "Ticket not found."
                )
            ],
            "ticket_key": None,
            "matching_tickets": [],
            "employee_email": None,
            "active_workflow": None
        }

    # Scenario 2: Lookup by employee email
    employee_email = state.get("employee_email")

    while not isinstance(employee_email, str) or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        employee_email.strip()
    ):
        employee_email = interrupt(
            "Please provide your employee email address."
        )

    employee_email = employee_email.strip().lower()

    tickets = get_ticket_status.invoke({
        "employee_email": employee_email
    })

    # No matching tickets
    if not tickets:
        return {
            "messages": [
                AIMessage(content="No tickets found for your email.")
            ],
            "employee_email": None,
            "matching_tickets": [],
            "active_workflow": None
        }

    # Display matching tickets
    ticket_list = "\n".join(
        f"- **{ticket['ticket_key']}** | {ticket['summary']} | {ticket['status']}"
        for ticket in tickets
    )

    return {
        "messages": [
            AIMessage(
                content=f"{ticket_list}\n\n"
                        "Which ticket would you like to view in detail?"
            )
        ],
        "employee_email": employee_email,
        "matching_tickets": tickets,
        "active_workflow": "ticket_status"
    }


def general_node(state: SmartDeskState) -> dict:
    messages = [
        SystemMessage(content=GENERAL_SYSTEM_PROMPT)
    ] + state["messages"]

    response = llm.invoke(messages)

    return {"messages": [response]}

def format_ticket_status(ticket: dict) -> str:
    comments = "\n\n".join(ticket.get("comments") or [])

    return (
        f"**Ticket:** {ticket['ticket_key']}\n\n"
        f"**Summary:** {ticket['summary']}\n\n"
        f"**Status:** {ticket['status']}\n\n"
        f"**Priority:** {ticket.get('priority') or 'Not specified'}\n\n"
        f"**Comments:** {comments or 'No comments yet'}\n\n"
        f"**Link:** {ticket['url']}"
    )


def route_ticket_collection(state: SmartDeskState) -> str:
    if all([
        state.get("ticket_summary"),
        state.get("ticket_description"),
        state.get("ticket_category")
    ]):
        return "collect_email"

    return END


builder = StateGraph(SmartDeskState)

builder.add_node("orchestrator", orchestrator_node)
builder.add_node("rag", rag_node)
builder.add_node("create_ticket", create_ticket_node)
builder.add_node("ticket_status", ticket_status_node)
builder.add_node("general", general_node)
builder.add_node("collect_email", collect_email_node)
builder.add_node("approve_ticket", approve_ticket_node)
builder.add_node("execute_ticket", execute_ticket_node)

builder.add_edge("approve_ticket", "execute_ticket")
builder.add_edge("execute_ticket", END)

builder.add_edge(START, "orchestrator")
builder.add_conditional_edges(
    "orchestrator",
    route_intent,
    {
        "knowledge_search": "rag",
        "create_ticket": "create_ticket",
        "ticket_status": "ticket_status",
        "general": "general"
    }
)

builder.add_edge("rag", END)
builder.add_conditional_edges(
    "create_ticket",
    route_ticket_collection,
    {
        "collect_email": "collect_email",
        END: END
    }
)
builder.add_edge("collect_email", "approve_ticket")
builder.add_edge("approve_ticket", END)
builder.add_edge("ticket_status", END)
builder.add_edge("general", END)
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

