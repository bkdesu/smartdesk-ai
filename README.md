# SmartDesk AI — Agentic Employee Support Assistant

## Overview

SmartDesk AI is an enterprise-inspired conversational AI assistant that helps employees resolve workplace support queries and manage support tickets through natural language interactions.

The application combines Retrieval-Augmented Generation (RAG), LangGraph orchestration, tool calling, Human-in-the-Loop approval, PII guardrails, and centralized LLM observability.

## Key Features

- Conversational employee support across four knowledge domains:
  - IT Support
  - HR Policies
  - Employee Onboarding
  - Payroll and Compensation
- Hybrid knowledge retrieval using vector search, BM25 and Reciprocal Rank Fusion (RRF).
- Knowledge-grounded responses and escalation when information is insufficient.
- Real-time Jira ticket creation and status retrieval.
- Human-in-the-Loop approval before ticket creation.
- Multi-turn conversation and workflow state management.
- PII detection and anonymization.
- Centralized LLM gateway using LiteLLM.
- Exception handling and workflow recovery.
- LangSmith tracing, latency, token usage and cost monitoring.
- Streamlit conversational user interface.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| User Interface | Streamlit |
| Agent Orchestration | LangGraph |
| LLM Framework | LangChain |
| LLM Gateway | LiteLLM |
| LLM | OpenAI GPT-4o-mini |
| Embeddings | OpenAI text-embedding-3-small |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25 |
| Retrieval Fusion | Reciprocal Rank Fusion |
| Data Validation | Pydantic |
| Conversation State | LangGraph InMemorySaver |
| External Integration | Jira REST API |
| PII Guardrails | Microsoft Presidio and spaCy |
| Observability | LangSmith and Python Logging |

## Architecture

SmartDesk uses a controlled agentic workflow that combines LLM-driven decision-making with deterministic orchestration.

The orchestrator identifies user intent and routes requests to one of four workflows:

- **Knowledge Search:** Retrieves relevant knowledge articles and generates grounded answers.
- **Ticket Creation:** Collects   equired information, requests employee confirmation and creates a Jira ticket.
- **Ticket Status:** Retrieves ticket details by ticket number or employee email.
- **General Conversation:** Handles greetings, application capabilities and unsupported requests.

Cross-cutting capabilities include centralized LLM access, PII anonymization, structured validation, exception handling and observability.

### System Architecture

```mermaid
flowchart TD
    U[Employee] --> UI[Streamlit UI]

    subgraph APP[Application Layer]
        S[SmartDesk Service]
        P[Presidio PII Guardrails]
        E[Exception Handling]
        S --- P
        S --- E
    end

    UI --> S
    S --> O

    subgraph ORCH[LangGraph Orchestration Layer]
        O[Orchestrator LLM]
        M[Conversation and Workflow State]
        O --- M
        O --> R[RAG Agent]
        O --> C[Ticket Creation Workflow]
        O --> T[Ticket Status Workflow]
        O --> G[General Conversation]
        C --> HITL[Human-in-the-Loop Approval]
    end

    subgraph TOOLS[Tool Layer - LangChain]
        K[search_knowledge_base]
        CT[create_ticket]
        GT[get_ticket_status]
    end

    R -->|LLM Tool Calling| K
    HITL -->|Approved| CT
    T -->|Programmatic Invocation| GT

    subgraph INT[Integration and Retrieval Layer]
        H[Hybrid Retrieval Service]
        D[Dense Vector Search]
        B[BM25 Sparse Search]
        F[Reciprocal Rank Fusion]
        JC[Jira Client]

        H --> D
        H --> B
        D --> F
        B --> F
    end

    K --> H
    CT --> JC
    GT --> JC

    subgraph DATA[Data and External Systems]
        KB[45 Knowledge Articles]
        DB[(ChromaDB)]
        J[Jira REST API]
    end

    KB --> DB
    KB --> B
    D --> DB
    JC --> J

    subgraph AI[Centralized AI Gateway]
        L[LiteLLM Gateway]
        GP[PII Guardrails]
        L --- GP
        L --> LM[OpenAI LLM]
        L --> EM[OpenAI Embeddings]
    end

    O --> L
    R --> L
    C --> L
    G --> L
    H --> L

    subgraph OBS[Observability Layer]
        LS[LangSmith]
        LOG[Python Logging]
    end

    ORCH -.-> LS
    TOOLS -.-> LS
    AI -.-> LS
    APP -.-> LOG
    INT -.-> LOG
    AI -.-> LOG
```

The architecture separates application services, agent orchestration,
tool execution, retrieval, external integrations, centralized AI
access, security and observability.

RAG retrieval uses LLM-driven tool calling, while ticket creation
and ticket status tools are invoked programmatically through
controlled LangGraph workflows.

Solid lines represent logical dependencies and execution paths.
Dotted lines represent observability integrations.




## Knowledge Base

The application includes 45 synthetic knowledge articles.

| Domain | Articles |
|---|---:|
| IT Support | 15 |
| HR Policies | 10 |
| Employee Onboarding | 10 |
| Payroll and Compensation | 10 |
| Total | 45 |

Intentional knowledge gaps are included to demonstrate uncertainty handling and ticket escalation.

## Hybrid RAG Pipeline

1. Identify the knowledge domain and search query.
2. Retrieve relevant documents using dense vector search.
3. Retrieve relevant documents using BM25 keyword search.
4. Combine ranked results using Reciprocal Rank Fusion.
5. Generate a grounded response using retrieved knowledge.
6. Offer ticket creation when sufficient information is unavailable.

## Human-in-the-Loop Workflow

Before creating a Jira ticket, SmartDesk collects the required information:

- Ticket summary
- Description
- Category
- Priority
- Employee email address

LangGraph interrupts execution and presents the ticket details for employee approval.

The workflow resumes only after receiving the approval decision. A rejected request does not create a Jira ticket.


## Security and Guardrails

- PII anonymization using Microsoft Presidio.
- Structured input validation using Pydantic.
- API credentials managed through environment variables.
- Explicit human approval before external ticket creation.
- LangSmith trace input and output hiding.
- Prompt instructions for grounded responses and resistance to prompt injection.

These controls demonstrate foundational security practices but do not constitute a complete production security implementation.

## Exception Handling and Recovery

Provider-specific exceptions from Jira and LiteLLM are translated into application-level exceptions.

A centralized service boundary handles failures, returns user-friendly error messages and signals the UI to reset the workflow when necessary.

Automatic Jira ticket creation retries are avoided to reduce the risk of duplicate tickets.

## Observability

LangSmith provides visibility into:

- LangGraph execution traces
- Individual workflow nodes
- LLM and tool calls
- Execution latency
- Token consumption
- Reported LLM costs

Python logging provides additional application and integration-level monitoring.

## Project Structure

```text
smartdesk-ai/
├── app.py
├── pyproject.toml
├── .gitignore
├── data/
│   ├── it_support.json
│   ├── hr_policies.json
│   ├── onboarding.json
│   └── payroll.json
└── src/
    └── smartdesk/
        ├── config.py
        ├── exceptions.py
        ├── graph.py
        ├── guardrails.py
        ├── jira_client.py
        ├── knowledge_base.py
        ├── llm.py
        ├── llm_gateway.py
        ├── orchestrator.py
        ├── prompts.py
        ├── rag.py
        ├── rag_agent.py
        ├── schemas.py
        ├── service.py
        ├── state.py
        └── tools/
            ├── knowledge_tools.py
            └── ticket_tools.py
```

## Local Setup

### Prerequisites

- Python 3.12
- OpenAI API key
- Jira project and API credentials
- LangSmith API key (optional)

### Install Dependencies

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
python -m spacy download en_core_web_lg
```

### Environment Configuration

Create a `.env` file in the project root.

```dotenv
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

LLM_PROVIDER=openai
LLM_TIMEOUT=30
LLM_MAX_RETRIES=2

JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=your_jira_email
JIRA_API_TOKEN=your_jira_api_token
JIRA_PROJECT_KEY=KAN

LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=smartdesk-ai
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
LANGSMITH_TRACING=false
LANGSMITH_HIDE_INPUTS=true
LANGSMITH_HIDE_OUTPUTS=true
```

Configure the Jira project, Service Request issue type and employee email custom field to match the application configuration.

The LangSmith endpoint should match your hosting region. Enable tracing after configuring credentials and reviewing privacy settings.

Never commit the `.env` file or API credentials.

### Run the Application

```bash
streamlit run app.py
```

## Example Interactions

- How do I reset my password?
- How many PTO days do I receive annually?
- What should I complete during my first week?
- When is my next payroll date?
- Create an IT support ticket for my VPN issue.
- Show the status of ticket KAN-5.
- Show tickets associated with my employee email.

## Validation

The application has been incrementally tested during development, including knowledge retrieval, ticket creation, approval and rejection, ticket status retrieval, PII anonymization, exception handling, workflow recovery and LangSmith tracing.

## Current Limitations

- Synthetic knowledge base intended for demonstration.
- In-memory conversation state without durable persistence.
- No application-level employee authentication or ticket ownership authorization.
- No application-level token budget enforcement or conversation history trimming.
- PII detection does not guarantee complete sensitive-data protection.
- No comprehensive automated regression test suite.
- Knowledge index synchronization and advanced retrieval optimization are deferred.

Use synthetic employee information when demonstrating the application.

## Future Enhancements

- Enterprise SSO and role-based access control.
- Persistent conversation and workflow state.
- Token budget and context management.
- Advanced retrieval evaluation and reranking.
- Knowledge base synchronization.
- Ticket creation idempotency.
- Automated evaluation and regression testing.
- Production-grade deployment and monitoring.

## Project Objective

This capstone demonstrates hands-on implementation of enterprise Agentic AI architecture, combining LLM reasoning with controlled workflows, external integrations, human approval, security guardrails, reliability and observability.

## Docker Deployment

### Build the Docker image

```bash
docker build -t smartdesk-ai:1.0 .
```

### Run the container

Ensure the local `.env` file contains valid API credentials.

```bash
docker run --name smartdesk-container \
  -p 127.0.0.1:8502:8501 \
  --env-file .env \
  smartdesk-ai:1.0
```

Access the application at http://localhost:8502.

### Container lifecycle

```bash
docker stop smartdesk-container
docker start smartdesk-container
docker ps -a
```

The Docker image packages Python 3.12, application code,
knowledge base and required dependencies.

Credentials are injected at runtime and excluded from the image.

Docker packaging has been validated locally for Hybrid RAG
and Jira ticket lookup. The image can be used for future
deployment to compatible AWS, Azure and GCP container services.