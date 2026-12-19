import logging
from litellm.integrations.custom_logger import CustomLogger
from langchain_core.messages import HumanMessage, AIMessage
from smartdesk.guardrails import anonymize_pii
from langchain_litellm import ChatLiteLLM
from langchain_core.outputs import ChatResult
from langchain_litellm import LiteLLMEmbeddings

import litellm

from smartdesk.exceptions import (
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
    ServiceTimeoutError,
    ServiceUnavailableError,
    ValidationError,
    IntegrationError
)

logger = logging.getLogger(__name__)
logging.getLogger("LiteLLM").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


class GatewayLogger(CustomLogger):

    def log_success_event(
        self, kwargs, response_obj, start_time, end_time
    ):
        latency = (end_time - start_time).total_seconds()

        usage = getattr(response_obj, "usage", None)

        input_tokens = getattr(usage, "prompt_tokens", 0)
        output_tokens = getattr(usage, "completion_tokens", 0)
        total_tokens = getattr(usage, "total_tokens", 0)

        logger.info(
            "Model: %s | Input: %s | Output: %s | Total: %s "
            "| Cost: %s | Latency: %.2fs",
            kwargs.get("model"),
            input_tokens,
            output_tokens,
            total_tokens,
            kwargs.get("response_cost"),
            latency
        )

    def log_failure_event(
        self, kwargs, response_obj, start_time, end_time
    ):
        logger.error(
            "Model invocation failed | Model: %s",
            kwargs.get("model")
        )

def sanitize_model_input(messages: list) -> list:
    sanitized_messages = []

    for message in messages:
        if isinstance(message, HumanMessage) and isinstance(
            message.content, str
        ):
            message = message.model_copy(
                update={
                    "content": anonymize_pii(message.content)
                }
            )

        sanitized_messages.append(message)

    return sanitized_messages


def translate_llm_exception(error: Exception) -> Exception:

    error_mapping = {
        litellm.AuthenticationError: AuthenticationError,
        litellm.PermissionDeniedError: PermissionDeniedError,
        litellm.RateLimitError: RateLimitError,
        litellm.Timeout: ServiceTimeoutError,
        litellm.ServiceUnavailableError: ServiceUnavailableError,
        litellm.APIConnectionError: ServiceUnavailableError,
        litellm.BadRequestError: ValidationError,
        litellm.APIError: IntegrationError
    }

    for provider_error, app_error in error_mapping.items():
        if isinstance(error, provider_error):
            return app_error("LLM provider request failed.")

    return error

class GuardedChatLiteLLM(ChatLiteLLM):

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
      safe_messages = sanitize_model_input(messages)

      try:
          result = super()._generate(
              safe_messages,
              stop=stop,
              run_manager=run_manager,
              **kwargs
          )

      except Exception as e:
          translated_error = translate_llm_exception(e)

          if translated_error is e:
              raise

          raise translated_error from e

      return sanitize_model_output(result)

def sanitize_model_output(result: ChatResult) -> ChatResult:
    for generation in result.generations:
        message = generation.message
        if isinstance(message.content, str):
          if message.content.lstrip().startswith(("{", "[")):
             continue

        if isinstance(message, AIMessage) and isinstance(
            message.content, str
        ):
            sanitized_content = anonymize_pii(message.content)

            generation.message = message.model_copy(
                update={"content": sanitized_content}
            )

            generation.text = sanitized_content

    return result


class GuardedLiteLLMEmbeddings(LiteLLMEmbeddings):

    def embed_query(self, text: str) -> list[float]:
        return super().embed_query(anonymize_pii(text))

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        sanitized_texts = [
            anonymize_pii(text) for text in texts
        ]
        return super().embed_documents(sanitized_texts)