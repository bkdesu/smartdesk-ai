from pydantic import BaseModel, Field
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from typing import Annotated
from langchain_core.tools import InjectedToolArg


class KnowledgeArticle(BaseModel):
    id: str = Field(min_length=1)

    domain: Literal[
        "IT Support",
        "HR Policies",
        "Onboarding",
        "Payroll & Compensation",
    ]

    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)

class KnowledgeSearchInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    query: str = Field(min_length=1)

    domain: Literal[
        "IT Support",
        "HR Policies",
        "Onboarding",
        "Payroll & Compensation"
    ]

class RAGResponse(BaseModel):

    answer: str = Field(
        min_length=1,
        description="Employee-facing answer grounded in retrieved knowledge articles"
    )

    sources: list[str] = Field(
        description="Knowledge article IDs supporting the answer"
    )

    answer_found: bool = Field(
        description="Whether retrieved knowledge sufficiently addresses the employee's question"
    )

    offer_ticket: bool = Field(
        description="True when knowledge is insufficient or the employee indicates that the suggested solution did not work"
    )

class TicketResponse(BaseModel):
    ticket_key: str
    summary: str
    status: str
    priority: str | None = None
    description: str | None = None
    comments: list[str] = Field(default_factory=list)
    created: str | None = None
    updated: str | None = None
    url: str

class CreateTicketInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    summary: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    category: Literal["IT", "HR"]
    priority: Literal[
        "Highest", "High", "Medium", "Low", "Lowest"
    ] = "Medium"
    employee_email: Annotated[str, InjectedToolArg] = Field(
       min_length=1
    )


class TicketStatusInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    ticket_key: str | None = Field(
        default=None,
        min_length=1
    )

    employee_email: Annotated[str | None, InjectedToolArg] = None

class OrchestratorResponse(BaseModel):

    intent: Literal[
        "knowledge_search",
        "create_ticket",
        "ticket_status",
        "general"
    ] = Field(
        description="The workflow that should handle the employee's request"
    )

class TicketDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str | None
    description: str | None
    category: Literal["IT", "HR"] | None
    priority: Literal[
        "Highest", "High", "Medium", "Low", "Lowest"
    ] | None