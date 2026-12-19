from langgraph.types import Command
from smartdesk.graph import graph
from smartdesk.guardrails import prepare_user_message
import logging

from smartdesk.exceptions import SmartDeskError

from langchain_core.messages import AIMessage

logger = logging.getLogger(__name__)

def process_message(user_input: str | bool, thread_id: str) -> dict:

    config = {"configurable": {"thread_id": thread_id}}

    try:
        snapshot = graph.get_state(config)

        if snapshot.interrupts:
            return graph.invoke(
                Command(resume=user_input),
                config=config
            )

        return graph.invoke(
            {"messages": [prepare_user_message(user_input)]},
            config=config
        )

    except SmartDeskError as e:
      logger.warning("Application error: %s", type(e).__name__)

      return {
          "messages": [
              AIMessage(
                  content="A support service encountered an error. "
                          "Please try again later. If you were creating "
                          "a ticket, check its status before retrying."
              )
          ],
          "reset_required": True
      }

    except Exception as e:
      logger.error("Unexpected application error: %s", type(e).__name__)

      return {
          "messages": [
              AIMessage(
                  content="Something went wrong. Please try again later. "
                          "If you were creating a ticket, check its "
                          "status before retrying."
              )
          ],
          "reset_required": True
      }