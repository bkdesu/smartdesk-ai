import logging
import requests
from smartdesk.schemas import TicketResponse

from smartdesk.exceptions import (
    ResourceNotFoundError,
    AuthenticationError,
    PermissionDeniedError,
    ValidationError,
    RateLimitError,
    ServiceUnavailableError,
    ServiceTimeoutError,
    IntegrationError
)

from smartdesk.config import (
    JIRA_BASE_URL,
    JIRA_EMAIL,
    JIRA_API_TOKEN,
    JIRA_PROJECT_KEY,
    JIRA_ISSUE_TYPE,
    JIRA_REQUESTED_BY_FIELD
)

logger = logging.getLogger(__name__)


class JiraClient:

    def __init__(self):
        self.base_url = JIRA_BASE_URL.rstrip("/")
        self.project_key = JIRA_PROJECT_KEY
        self.issue_type = JIRA_ISSUE_TYPE

        self.session = requests.Session()

        self.session.auth = (
            JIRA_EMAIL,
            JIRA_API_TOKEN
        )

        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json"
        })

        self.timeout = 30

    def _request(self, method: str, endpoint: str, **kwargs):
      url = f"{self.base_url}/rest/api/3/{endpoint}"

      logger.info("Jira API request: %s", method)

      try:
          response = self.session.request(
              method,
              url,
              timeout=self.timeout,
              **kwargs
          )

          response.raise_for_status()

          if not response.content:
              return None

          return response.json()

      except requests.exceptions.Timeout as e:
        raise ServiceTimeoutError("Jira request timed out.") from e

      except requests.exceptions.ConnectionError as e:
        raise ServiceUnavailableError("Jira is unavailable.") from e

      except requests.exceptions.HTTPError as e:
        status = e.response.status_code

        error_mapping = {
            400: ValidationError,
            401: AuthenticationError,
            403: PermissionDeniedError,
            404: ResourceNotFoundError,
            429: RateLimitError
        }

        if 500 <= status <= 599:
            error_class = ServiceUnavailableError
        else:
            error_class = error_mapping.get(status, IntegrationError)

        raise error_class(f"Jira API error: HTTP {status}") from e

      except requests.exceptions.RequestException as e:
        raise IntegrationError("Jira request failed.") from e


    def create_ticket(
        self,
        summary: str,
        description: str,
        category: str,
        employee_email: str,
        priority: str = "Medium"
    ) -> dict:

        payload = {
            "fields": {
                "project": {
                    "key": self.project_key
                },
                "issuetype": {
                    "name": self.issue_type
                },
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "labels": [category.lower()],
                "priority": {"name": priority},
                JIRA_REQUESTED_BY_FIELD: employee_email.strip().lower()
            }
        }

        return self._request(
            method="POST",
            endpoint="issue",
            json=payload
        )

    def get_ticket(self, ticket_key: str) -> TicketResponse | None:
      try:
          issue = self._request(
              "GET",
              f"issue/{ticket_key}",
              params={
                  "fields": "summary,description,status,priority,created,updated,comment"
              }
          )
          return self._normalize_ticket(issue)

      except ResourceNotFoundError:
        return None

    def search_tickets(self, employee_email: str) -> list[TicketResponse]:

        email = employee_email.strip().lower()

        field_id = JIRA_REQUESTED_BY_FIELD.split("_")[1]
        escaped_email = email.replace("\\", "\\\\").replace('"', '\\"')

        jql = (
         f'project = {self.project_key} '
         f'AND cf[{field_id}] ~ "{escaped_email}" '
         f'ORDER BY created DESC'
        )

        tickets = []
        next_page_token = None

        while True:
            payload = {
                "jql": jql,
                "fields": [
                    "summary",
                    "status",
                    "priority",
                    JIRA_REQUESTED_BY_FIELD
                ],
                "maxResults": 50
            }

            if next_page_token:
                payload["nextPageToken"] = next_page_token

            result = self._request(
                method="POST",
                endpoint="search/jql",
                json=payload
            )

            for issue in result.get("issues", []):
                requested_by = issue["fields"].get(
                    JIRA_REQUESTED_BY_FIELD
                ) or ""

                if requested_by.strip().lower() == email:
                    tickets.append(self._normalize_ticket(issue))

            next_page_token = result.get("nextPageToken")

            if not next_page_token:
                break

        return tickets

    def _extract_text(self, node: dict | None) -> str:
        if not node:
            return ""

        if node.get("type") == "text":
            return node.get("text", "")

        if node.get("type") == "hardBreak":
            return "\n"

        separator = "" if node.get("type") == "paragraph" else "\n"

        return separator.join(
            self._extract_text(child)
            for child in node.get("content", [])
        )


    def _normalize_ticket(self, issue: dict) -> TicketResponse:
        fields = issue.get("fields", {})

        comments = [
            self._extract_text(comment.get("body"))
            for comment in fields.get("comment", {}).get("comments", [])
        ]

        return TicketResponse(
            ticket_key=issue["key"],
            summary=fields.get("summary", ""),
            status=fields.get("status", {}).get("name", "Unknown"),
            priority=(fields.get("priority") or {}).get("name"),
            description=self._extract_text(fields.get("description")) or None,
            comments=comments,
            created=fields.get("created"),
            updated=fields.get("updated"),
            url=f"{self.base_url}/browse/{issue['key']}"
        )