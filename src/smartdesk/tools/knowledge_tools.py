from typing import Literal
from langchain_core.tools import tool
from smartdesk.schemas import KnowledgeSearchInput
from smartdesk.guardrails import anonymize_pii

from smartdesk.rag import (
    build_documents,
    build_vector_store,
    build_bm25_index,
    hybrid_search
)

documents = build_documents()
vector_store = build_vector_store(documents)
bm25 = build_bm25_index(documents)


@tool(args_schema=KnowledgeSearchInput)
def search_knowledge_base(
    query: str,
    domain: Literal[
        "IT Support",
        "HR Policies",
        "Onboarding",
        "Payroll & Compensation"
    ]
) -> list[dict]:
    """Search the enterprise knowledge base for relevant
    policies, procedures and troubleshooting instructions.

    Select the domain based on the employee's question.
    """

    query = anonymize_pii(query)
    results = hybrid_search(
        vector_store,
        bm25,
        documents,
        query,
        domain
    )

    validated_results = []
    seen_ids = set()

    for doc in results:

        article_id = doc.metadata["id"]

        if doc.metadata["domain"] != domain:
            continue

        if article_id in seen_ids:
            continue

        if not doc.page_content.strip():
            continue

        seen_ids.add(article_id)

        validated_results.append({
            "id": article_id,
            "title": doc.metadata["title"],
            "domain": doc.metadata["domain"],
            "content": doc.page_content
        })

    return validated_results