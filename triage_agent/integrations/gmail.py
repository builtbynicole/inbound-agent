"""Gmail integration wrapper."""

from __future__ import annotations

from triage_agent.config import AppConfig, ConfigError
from triage_agent.fixtures import load_inbound_cases
from triage_agent.integrations.base import IntegrationError, OperationResult


class GmailClient:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.settings = config.gmail

    def validate(self) -> OperationResult:
        if self.config.integration_mode == "fixture":
            return OperationResult(
                service="gmail",
                operation="validate",
                mode="fixture",
                success=True,
                message="Fixture mode enabled; Gmail credentials not required.",
                payload={"inbox_address": self.settings.inbox_address},
            )
        required = {
            "GOOGLE_CLIENT_ID": self.settings.client_id,
            "GOOGLE_CLIENT_SECRET": self.settings.client_secret,
            "GOOGLE_REFRESH_TOKEN": self.settings.refresh_token,
            "GMAIL_INBOX_ADDRESS": self.settings.inbox_address,
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise ConfigError(f"Missing Gmail config for live mode: {', '.join(missing)}")
        return OperationResult(
            service="gmail",
            operation="validate",
            mode="live",
            success=True,
            message="Gmail configuration present.",
            payload={"inbox_address": self.settings.inbox_address},
        )

    def preview_inbound_by_case(self, case_id: str) -> OperationResult:
        case = next((item for item in load_inbound_cases() if item["case_id"] == case_id), None)
        if not case:
            return OperationResult(
                service="gmail",
                operation="preview_inbound_by_case",
                mode=self.config.integration_mode,
                success=False,
                message="Inbound case not found.",
                payload=None,
            )
        return OperationResult(
            service="gmail",
            operation="preview_inbound_by_case",
            mode=self.config.integration_mode,
            success=True,
            message="Inbound case loaded from local fixture data.",
            payload=case,
        )

    def create_draft(self, recipient: str, subject: str, body: str, dry_run: bool = True) -> OperationResult:
        payload = {"to": recipient, "subject": subject, "body_preview": body[:200]}
        if self.config.integration_mode == "fixture" or dry_run:
            return OperationResult(
                service="gmail",
                operation="create_draft",
                mode=self.config.integration_mode,
                success=True,
                message="Draft accepted in preview mode.",
                payload=payload,
            )
        raise IntegrationError("Live Gmail draft creation is not implemented yet.")

