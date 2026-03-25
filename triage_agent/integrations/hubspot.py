"""HubSpot integration wrapper."""

from __future__ import annotations

from triage_agent.config import AppConfig, ConfigError
from triage_agent.fixtures import load_companies, load_contacts, load_eval_case, load_tool_fixture
from triage_agent.integrations.base import IntegrationError, OperationResult


class HubSpotClient:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.settings = config.hubspot

    def validate(self) -> OperationResult:
        if self.config.integration_mode == "fixture":
            return OperationResult(
                service="hubspot",
                operation="validate",
                mode="fixture",
                success=True,
                message="Fixture mode enabled; HubSpot credentials not required.",
                payload={
                    "contact_object": self.settings.contact_object,
                    "company_object": self.settings.company_object,
                },
            )
        if not self.settings.access_token:
            raise ConfigError("HUBSPOT_ACCESS_TOKEN is required for live HubSpot mode.")
        return OperationResult(
            service="hubspot",
            operation="validate",
            mode="live",
            success=True,
            message="HubSpot configuration present.",
            payload={
                "contact_object": self.settings.contact_object,
                "company_object": self.settings.company_object,
            },
        )

    def import_seed_data(self, dry_run: bool = True) -> OperationResult:
        payload = {
            "companies": len(load_companies()),
            "contacts": len(load_contacts()),
        }
        if self.config.integration_mode == "fixture":
            return OperationResult(
                service="hubspot",
                operation="import_seed_data",
                mode="fixture",
                success=True,
                message="Fixture mode import preview generated.",
                payload={"dry_run": dry_run, "objects": payload},
            )
        if dry_run:
            return OperationResult(
                service="hubspot",
                operation="import_seed_data",
                mode="live",
                success=True,
                message="Dry-run only. No HubSpot writes performed.",
                payload={"dry_run": True, "objects": payload},
            )
        raise IntegrationError("Live HubSpot import is not implemented yet. Use dry-run or fixture mode for now.")

    def lookup_contact_by_email(self, email: str) -> OperationResult:
        for contact in load_contacts():
            if contact["email"] == email:
                return OperationResult(
                    service="hubspot",
                    operation="lookup_contact_by_email",
                    mode=self.config.integration_mode,
                    success=True,
                    message="Contact found.",
                    payload=contact,
                )
        return OperationResult(
            service="hubspot",
            operation="lookup_contact_by_email",
            mode=self.config.integration_mode,
            success=False,
            message="Contact not found.",
            payload=None,
        )

    def lookup_crm(self, case_id: str, email: str) -> OperationResult:
        fixture = load_tool_fixture(case_id)
        if fixture:
            return OperationResult(
                service="hubspot",
                operation="lookup_crm",
                mode=self.config.integration_mode,
                success=True,
                message="CRM lookup loaded from tool fixtures.",
                payload=fixture["crm_lookup"],
            )
        contact_result = self.lookup_contact_by_email(email)
        domain = email.split("@", 1)[1] if "@" in email else ""
        company_result = self.lookup_company_by_domain(domain)
        payload = {
            "mode": "exact" if contact_result.success else "domain" if company_result.success else "none",
            "matched_contact_id": contact_result.payload["contact_id"] if isinstance(contact_result.payload, dict) else None,
            "matched_company_id": company_result.payload["company_id"] if isinstance(company_result.payload, dict) else None,
            "matched_company_domain": domain if company_result.success else None,
            "existing_customer": bool(
                isinstance(contact_result.payload, dict) and contact_result.payload.get("current_customer_flag")
            ),
        }
        return OperationResult(
            service="hubspot",
            operation="lookup_crm",
            mode=self.config.integration_mode,
            success=contact_result.success or company_result.success,
            message="CRM lookup derived from contact and company searches.",
            payload=payload,
        )

    def lookup_company_by_domain(self, domain: str) -> OperationResult:
        for company in load_companies():
            if company["domain"] == domain:
                return OperationResult(
                    service="hubspot",
                    operation="lookup_company_by_domain",
                    mode=self.config.integration_mode,
                    success=True,
                    message="Company found.",
                    payload=company,
                )
        return OperationResult(
            service="hubspot",
            operation="lookup_company_by_domain",
            mode=self.config.integration_mode,
            success=False,
            message="Company not found.",
            payload=None,
        )

    def read_prior_interactions(self, case_id: str) -> OperationResult:
        fixture = load_tool_fixture(case_id)
        if fixture:
            return OperationResult(
                service="hubspot",
                operation="read_prior_interactions",
                mode=self.config.integration_mode,
                success=True,
                message="Prior interactions loaded from tool fixtures.",
                payload=fixture["prior_interactions"],
            )
        return OperationResult(
            service="hubspot",
            operation="read_prior_interactions",
            mode=self.config.integration_mode,
            success=True,
            message="No prior interactions were available.",
            payload=[],
        )

    def check_existing_customer(self, email: str, case_id: str | None = None) -> OperationResult:
        if case_id:
            fixture = load_tool_fixture(case_id)
            if fixture:
                return OperationResult(
                    service="hubspot",
                    operation="check_existing_customer",
                    mode=self.config.integration_mode,
                    success=True,
                    message="Existing-customer check loaded from tool fixtures.",
                    payload=fixture["existing_customer_check"],
                )
        contact_match = next((c for c in load_contacts() if c["email"] == email), None)
        if not contact_match:
            return OperationResult(
                service="hubspot",
                operation="check_existing_customer",
                mode=self.config.integration_mode,
                success=False,
                message="No contact match found.",
                payload={"is_existing_customer": False},
            )
        return OperationResult(
            service="hubspot",
            operation="check_existing_customer",
            mode=self.config.integration_mode,
            success=True,
            message="Existing-customer flag derived from contact seed data.",
            payload={"is_existing_customer": bool(contact_match["current_customer_flag"]), "contact": contact_match},
        )

    def write_ai_outcome(self, case_id: str, contact_email: str, outcome: dict, dry_run: bool = True) -> OperationResult:
        eval_case = load_eval_case(case_id)
        payload = {
            "case_id": case_id,
            "contact_email": contact_email,
            "outcome": outcome,
            "expected_writeback": eval_case["expected_writeback"] if eval_case else None,
        }
        if self.config.integration_mode == "fixture" or dry_run:
            return OperationResult(
                service="hubspot",
                operation="write_ai_outcome",
                mode=self.config.integration_mode,
                success=True,
                message="Outcome accepted in preview mode.",
                payload=payload,
            )
        raise IntegrationError("Live HubSpot outcome writes are not implemented yet.")
