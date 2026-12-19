from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from langchain_core.messages import HumanMessage
from smartdesk.schemas import TicketResponse
import re
from smartdesk.config import JIRA_PROJECT_KEY

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()

def detect_pii(text: str):
    results = analyzer.analyze(
        text=text,
        language="en"
    )

    return [
        result for result in results
        if result.entity_type != "DATE_TIME"
    ]

def anonymize_pii(text: str) -> str:
    pattern = rf"\b{re.escape(JIRA_PROJECT_KEY)}-\d+\b"

    ticket_spans = [
        match.span()
        for match in re.finditer(pattern, text, re.IGNORECASE)
    ]

    results = [
        result for result in detect_pii(text)
        if not any(
            start <= result.start and result.end <= end
            for start, end in ticket_spans
        )
    ]

    if not results:
        return text

    return anonymizer.anonymize(
        text=text,
        analyzer_results=results
    ).text

def prepare_user_message(text: str) -> HumanMessage:
    sanitized_text = anonymize_pii(text)

    return HumanMessage(content=sanitized_text)

def sanitize_ticket_response(ticket: TicketResponse) -> TicketResponse:
    return ticket.model_copy(
        update={
            "summary": anonymize_pii(ticket.summary),
            "description": (
                anonymize_pii(ticket.description)
                if ticket.description else None
            ),
            "comments": [
                anonymize_pii(comment)
                for comment in ticket.comments
            ]
        }
    )