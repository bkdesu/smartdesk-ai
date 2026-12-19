from langchain_litellm import LiteLLMEmbeddings
import litellm
from smartdesk.llm_gateway import GatewayLogger, GuardedChatLiteLLM, GuardedLiteLLMEmbeddings

from smartdesk.config import (
    LLM_MODEL,
    EMBEDDING_MODEL,
    OPENAI_API_KEY,
    LLM_TIMEOUT,
    LLM_MAX_RETRIES,
    LLM_TEMPERATURE
)

# Register centralized gateway observability
litellm.callbacks = [GatewayLogger()]

llm = GuardedChatLiteLLM(
    model=LLM_MODEL,
    api_key=OPENAI_API_KEY,
    temperature=LLM_TEMPERATURE,
    request_timeout=LLM_TIMEOUT,
    max_retries=LLM_MAX_RETRIES
)

embeddings = GuardedLiteLLMEmbeddings(
    model=EMBEDDING_MODEL,
    api_key=OPENAI_API_KEY
)