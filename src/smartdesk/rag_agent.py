import logging
logger = logging.getLogger(__name__)

import json
from langchain_core.messages import SystemMessage
from smartdesk.llm import llm
from smartdesk.prompts import RAG_SYSTEM_PROMPT
from smartdesk.tools.knowledge_tools import search_knowledge_base
from langchain_core.messages import AIMessage, ToolMessage
from smartdesk.schemas import KnowledgeSearchInput, RAGResponse
from smartdesk.guardrails import prepare_user_message, anonymize_pii


rag_tools = [search_knowledge_base]

rag_llm = llm.bind_tools(
    rag_tools,
    tool_choice="required"
)

synthesis_llm = llm.with_structured_output(
    RAGResponse,
    method="json_schema",
    strict=True
)

def invoke_rag_agent(
    messages: list,
    synthesis: bool = False
) -> AIMessage | RAGResponse:

    selected_llm = synthesis_llm if synthesis else rag_llm

    return selected_llm.invoke(
        [SystemMessage(content=RAG_SYSTEM_PROMPT)] + messages
    )

def execute_rag_tools(
    response: AIMessage
) -> list[ToolMessage]:

    if response.invalid_tool_calls:
        raise ValueError("Malformed tool requests received")

    if not response.tool_calls:
        raise ValueError("Mandatory tool request is missing")

    seen_ids = set()

    # Phase 1: Validate all tool requests
    for tool_call in response.tool_calls:

        if tool_call["name"] != "search_knowledge_base":
            raise ValueError(
                f"Unsupported tool: {tool_call['name']}"
            )

        tool_call_id = tool_call.get("id")

        if not tool_call_id:
            raise ValueError("Tool call ID is missing")

        if tool_call_id in seen_ids:
            raise ValueError(
                f"Duplicate tool call ID: {tool_call_id}"
            )

        seen_ids.add(tool_call_id)

        KnowledgeSearchInput.model_validate(tool_call["args"])

    # Phase 2: Execute validated tool requests
    tool_messages = []

    for tool_call in response.tool_calls:
        tool_message = search_knowledge_base.invoke(tool_call)
        tool_messages.append(tool_message)

    return tool_messages


def synthesize_rag_response(
    messages: list,
    response: AIMessage,
    tool_messages: list[ToolMessage]
) -> RAGResponse:

    updated_messages = (
        messages
        + [response]
        + tool_messages
    )

    final_response = invoke_rag_agent(
        updated_messages,
        synthesis=True
    )

    final_response.answer = anonymize_pii(final_response.answer)

    # Collect retrieved article IDs
    valid_source_ids = set()

    for message in tool_messages:
        articles = json.loads(message.content)

        for article in articles:
            valid_source_ids.add(article["id"])

    # Validate LLM source references
    final_response.sources = list(dict.fromkeys(
        source for source in final_response.sources
        if source in valid_source_ids
    ))

    # Prevent answers without valid sources
    if final_response.answer_found and not final_response.sources:
        final_response.answer_found = False

    # Enforce escalation
    if not final_response.answer_found:
        final_response.answer = (
            "I couldn't find sufficient information in the "
            "knowledge base to answer your question. "
            "Would you like me to create a support ticket?"
        )
        final_response.sources = []
        final_response.offer_ticket = True

    return final_response

def run_rag_agent(messages: list) -> RAGResponse:
    logger.info("Received conversation messages")

    logger.info("Invoking RAG agent")
    response = invoke_rag_agent(messages)

    logger.info(
        "Requested tools: %s",
        [tc["name"] for tc in response.tool_calls]
    )

    tool_messages = execute_rag_tools(response)
    logger.info("Knowledge retrieval completed")

    final_response = synthesize_rag_response(
        messages,
        response,
        tool_messages
    )

    logger.info(
        "Sources: %s | Answer found: %s | Offer ticket: %s",
        final_response.sources,
        final_response.answer_found,
        final_response.offer_ticket
    )

    return final_response