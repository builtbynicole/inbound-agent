"""Environment loading and runtime configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(ValueError):
    """Raised when required runtime configuration is missing."""


def find_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    markers = {"requirements.md", "inbound_triage_agent_prd_level4.docx", "test-data"}
    for candidate in [current, *current.parents]:
        if all((candidate / marker).exists() for marker in markers):
            return candidate
    return current


def load_dotenv(path: Path | None = None) -> None:
    env_path = path or find_project_root() / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class AirtableSettings:
    token: str | None
    base_id: str | None
    companies_table: str
    contacts_table: str
    inbound_cases_table: str
    policies_table: str
    action_trace_table: str
    eval_table: str


@dataclass(frozen=True)
class HubSpotSettings:
    access_token: str | None
    contact_object: str
    company_object: str


@dataclass(frozen=True)
class GmailSettings:
    client_id: str | None
    client_secret: str | None
    refresh_token: str | None
    inbox_address: str | None


@dataclass(frozen=True)
class AppConfig:
    app_env: str
    integration_mode: str
    openai_api_key: str | None
    openai_model: str
    openai_reasoning_effort: str
    airtable: AirtableSettings
    hubspot: HubSpotSettings
    gmail: GmailSettings
    project_root: Path

    def require_mode(self, value: str) -> None:
        if self.integration_mode != value:
            raise ConfigError(f"Expected integration mode '{value}', got '{self.integration_mode}'.")


def load_config() -> AppConfig:
    project_root = find_project_root()
    load_dotenv(project_root / ".env")
    return AppConfig(
        app_env=os.getenv("APP_ENV", "development"),
        integration_mode=os.getenv("INTEGRATION_MODE", "fixture"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        openai_reasoning_effort=os.getenv("OPENAI_REASONING_EFFORT", "low"),
        airtable=AirtableSettings(
            token=os.getenv("AIRTABLE_TOKEN"),
            base_id=os.getenv("AIRTABLE_BASE_ID"),
            companies_table=os.getenv("AIRTABLE_TABLE_COMPANIES", "Companies"),
            contacts_table=os.getenv("AIRTABLE_TABLE_CONTACTS", "Contacts"),
            inbound_cases_table=os.getenv("AIRTABLE_TABLE_INBOUND_CASES", "InboundCases"),
            policies_table=os.getenv("AIRTABLE_TABLE_POLICIES", "Policies"),
            action_trace_table=os.getenv("AIRTABLE_TABLE_ACTION_TRACE", "ActionTrace"),
            eval_table=os.getenv("AIRTABLE_TABLE_EVAL", "Eval"),
        ),
        hubspot=HubSpotSettings(
            access_token=os.getenv("HUBSPOT_ACCESS_TOKEN"),
            contact_object=os.getenv("HUBSPOT_CONTACT_OBJECT", "contacts"),
            company_object=os.getenv("HUBSPOT_COMPANY_OBJECT", "companies"),
        ),
        gmail=GmailSettings(
            client_id=os.getenv("GOOGLE_CLIENT_ID"),
            client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
            refresh_token=os.getenv("GOOGLE_REFRESH_TOKEN"),
            inbox_address=os.getenv("GMAIL_INBOX_ADDRESS"),
        ),
        project_root=project_root,
    )
