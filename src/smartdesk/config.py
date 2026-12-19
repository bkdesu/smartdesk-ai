import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = BASE_DIR / "chroma_db"

# OpenAI configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
)

# Jira configuration
JIRA_BASE_URL = os.getenv("JIRA_BASE_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")
JIRA_ISSUE_TYPE = "Service Request"
JIRA_REQUESTED_BY_FIELD = "customfield_10042"

# LLM Gateway configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")

LLM_MODEL = f"{LLM_PROVIDER}/{OPENAI_MODEL}"
EMBEDDING_MODEL = f"{LLM_PROVIDER}/{OPENAI_EMBEDDING_MODEL}"

LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "30"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))
LLM_TEMPERATURE = 0

# Retrieval configuration
COLLECTION_NAME = "smartdesk_knowledge"
DENSE_TOP_K = 3
SPARSE_TOP_K = 3
FINAL_TOP_K = 3
RRF_K = 60

# Knowledge domains
DOMAINS = [
    "IT Support",
    "HR Policies",
    "Onboarding",
    "Payroll & Compensation",
]

def validate_config():
    required = {
        "OPENAI_API_KEY": OPENAI_API_KEY,
        "JIRA_BASE_URL": JIRA_BASE_URL,
        "JIRA_EMAIL": JIRA_EMAIL,
        "JIRA_API_TOKEN": JIRA_API_TOKEN,
        "JIRA_PROJECT_KEY": JIRA_PROJECT_KEY,
    }

    missing = [
        key for key, value in required.items()
        if not value or not value.strip()
    ]

    if missing:
        raise ValueError(
            f"Missing configuration: {', '.join(missing)}"
        )