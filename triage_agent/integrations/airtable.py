"""Airtable integration wrapper."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from triage_agent.config import AppConfig, ConfigError
from triage_agent.fixtures import load_companies, load_contacts, load_inbound_cases, load_policies
from triage_agent.integrations.base import IntegrationError, OperationResult


@dataclass
class AirtableSchemaSummary:
    companies_table: str
    contacts_table: str
    inbound_cases_table: str
    policies_table: str
    action_trace_table: str
    eval_table: str


class AirtableClient:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.settings = config.airtable

    def validate(self) -> OperationResult:
        if self.config.integration_mode == "fixture":
            return OperationResult(
                service="airtable",
                operation="validate",
                mode="fixture",
                success=True,
                message="Fixture mode enabled; Airtable credentials not required.",
                payload=asdict(self.schema_summary()),
            )
        if not self.settings.token or not self.settings.base_id:
            raise ConfigError("AIRTABLE_TOKEN and AIRTABLE_BASE_ID are required for live Airtable mode.")
        return OperationResult(
            service="airtable",
            operation="validate",
            mode="live",
            success=True,
            message="Airtable configuration present.",
            payload=asdict(self.schema_summary()),
        )

    def schema_summary(self) -> AirtableSchemaSummary:
        return AirtableSchemaSummary(
            companies_table=self.settings.companies_table,
            contacts_table=self.settings.contacts_table,
            inbound_cases_table=self.settings.inbound_cases_table,
            policies_table=self.settings.policies_table,
            action_trace_table=self.settings.action_trace_table,
            eval_table=self.settings.eval_table,
        )

    def import_seed_data(self, dry_run: bool = True) -> OperationResult:
        payload = {
            self.settings.companies_table: len(load_companies()),
            self.settings.contacts_table: len(load_contacts()),
            self.settings.inbound_cases_table: len(load_inbound_cases()),
            self.settings.policies_table: 1,
        }
        if self.config.integration_mode == "fixture":
            return OperationResult(
                service="airtable",
                operation="import_seed_data",
                mode="fixture",
                success=True,
                message="Fixture mode import preview generated.",
                payload={"dry_run": dry_run, "tables": payload},
            )
        if dry_run:
            return OperationResult(
                service="airtable",
                operation="import_seed_data",
                mode="live",
                success=True,
                message="Dry-run only. No Airtable writes performed.",
                payload={"dry_run": True, "tables": payload},
            )
        raise IntegrationError("Live Airtable import is not implemented yet. Use dry-run or fixture mode for now.")

    def lookup_company_profile(self, domain: str) -> OperationResult:
        for company in load_companies():
            if company["domain"] == domain:
                return OperationResult(
                    service="airtable",
                    operation="lookup_company_profile",
                    mode=self.config.integration_mode,
                    success=True,
                    message="Company profile found.",
                    payload=company,
                )
        return OperationResult(
            service="airtable",
            operation="lookup_company_profile",
            mode=self.config.integration_mode,
            success=False,
            message="Company profile not found.",
            payload=None,
        )

    def load_policy_snapshot(self) -> OperationResult:
        return OperationResult(
            service="airtable",
            operation="load_policy_snapshot",
            mode=self.config.integration_mode,
            success=True,
            message="Policy snapshot loaded from local generated data.",
            payload=load_policies(),
        )

    def log_action_trace(self, trace: dict, dry_run: bool = True) -> OperationResult:
        if self.config.integration_mode == "fixture" or dry_run:
            return OperationResult(
                service="airtable",
                operation="log_action_trace",
                mode=self.config.integration_mode,
                success=True,
                message="Action trace accepted in preview mode.",
                payload=trace,
            )
        raise IntegrationError("Live Airtable action-trace writes are not implemented yet.")

