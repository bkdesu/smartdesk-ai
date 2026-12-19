import logging
from langchain_core.messages import SystemMessage

from smartdesk.llm import llm
from smartdesk.state import SmartDeskState
from smartdesk.schemas import OrchestratorResponse
from smartdesk.prompts import ORCHESTRATOR_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

orchestrator_llm = llm.with_structured_output(
    OrchestratorResponse,
    method="json_schema",
    strict=True
)


def orchestrator_node(state: SmartDeskState) -> dict:

    messages = [
        SystemMessage(content=ORCHESTRATOR_SYSTEM_PROMPT)
    ] + state["messages"]

    response = orchestrator_llm.invoke(messages)

    logger.info("Orchestrator intent: %s", response.intent)

    return {"intent": response.intent}