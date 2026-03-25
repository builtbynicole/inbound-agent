"""Deterministic shell for the bounded inbound triage loop."""

from __future__ import annotations

from dataclasses import asdict

from triage_agent.config import AppConfig
from triage_agent.integrations.airtable import AirtableClient
from triage_agent.integrations.base import IntegrationError, OperationResult
from triage_agent.integrations.gmail import GmailClient
from triage_agent.integrations.hubspot import HubSpotClient
from triage_agent.runtime.controller import OpenAIController, ReferenceController, TriageController
from triage_agent.runtime.models import Action, Route, RouteDecision, TriageRunResult, TriageState


class TriageService:
    """Runs one inbound case through the bounded Day 3 runtime."""

    def __init__(self, config: AppConfig, controller: TriageController | None = None) -> None:
        self.config = config
        self.controller = controller or self._build_default_controller(config)
        self.airtable = AirtableClient(config)
        self.hubspot = HubSpotClient(config)
        self.gmail = GmailClient(config)

    def run_case(self, case_id: str, dry_run: bool = True) -> TriageRunResult:
        state = TriageState(case_id=case_id)
        self._prime_state(state)

        while state.can_execute_more_actions() and state.status != "completed":
            allowed_actions = self._allowed_actions(state)
            decision = self.controller.choose_next_action(state, allowed_actions)
            try:
                if decision.action not in allowed_actions:
                    raise IntegrationError(
                        f"Controller selected disallowed action {decision.action.value}; allowed actions were {[item.value for item in allowed_actions]}."
                    )
                self._execute(state, decision.action, decision.rationale, dry_run=dry_run)
            except Exception as exc:  # pragma: no cover - exercised by fallback path
                self._fallback_to_escalation(state, exc, dry_run=dry_run)
                break

        if state.status != "completed":
            self._fallback_to_escalation(
                state,
                RuntimeError("Run exhausted the step budget before reaching a terminal state."),
                dry_run=dry_run,
            )

        return TriageRunResult(state=state, success=state.status == "completed")

    def _prime_state(self, state: TriageState) -> None:
        policy_result = self.airtable.load_policy_snapshot()
        state.policy_snapshot = policy_result.payload if isinstance(policy_result.payload, dict) else {}

    def _build_default_controller(self, config: AppConfig) -> TriageController:
        if config.openai_api_key:
            return OpenAIController(
                api_key=config.openai_api_key,
                model=config.openai_model,
                reasoning_effort=config.openai_reasoning_effort,
            )
        return ReferenceController()

    def _allowed_actions(self, state: TriageState) -> list[Action]:
        if state.inbound is None:
            return [Action.READ_INBOUND]
        if state.classification.bucket is None:
            return [Action.CLASSIFY_INTENT]
        if state.crm_lookup is None:
            return [Action.LOOKUP_CRM]

        actions: list[Action] = []
        if state.company_profile is None and state.classification.bucket in {"sales_urgent", "sales_standard", "nurture", "ambiguous", "unknown"}:
            actions.append(Action.LOOKUP_COMPANY_PROFILE)
        if state.prior_interactions is None and state.classification.bucket == "support":
            actions.append(Action.READ_PRIOR_INTERACTIONS)
        if state.existing_customer_check is None and state.classification.bucket in {"support", "ambiguous"}:
            actions.append(Action.CHECK_EXISTING_CUSTOMER)
        if (
            state.company_profile is not None
            and state.fit_assessment.fit_tier is None
            and state.classification.bucket in {"sales_urgent", "sales_standard", "nurture", "unknown"}
        ):
            actions.append(Action.ESTIMATE_FIT)
        if state.route_decision is None:
            actions.append(Action.CHOOSE_FINAL_ROUTE)
        if state.route_decision is not None:
            if state.final_route != Route.SPAM and state.draft is None:
                actions.append(Action.DRAFT_RESPONSE)
            elif state.final_route == Route.ESCALATE:
                actions.append(Action.ESCALATE)
            else:
                actions.append(Action.COMPLETE)
        return actions

    def _execute(self, state: TriageState, action: Action, rationale: str, dry_run: bool) -> None:
        if action == Action.READ_INBOUND:
            result = self.gmail.preview_inbound_by_case(state.case_id)
            inbound = self._require_payload(result)
            state.inbound = inbound
            state.source_channel = inbound["source_channel"]
            state.sender_email = inbound["sender_email"]
            state.sender_domain = inbound["sender_email"].split("@", 1)[1]
            state.subject = inbound["subject"]
            state.body = inbound["body"]
            state.record(action, rationale, {"source_channel": state.source_channel, "sender_email": state.sender_email})
            return

        if action == Action.CLASSIFY_INTENT:
            classification = self.controller.classify_intent(state)
            state.classification = classification
            state.record(action, rationale, asdict(classification))
            return

        if action == Action.LOOKUP_CRM:
            result = self.hubspot.lookup_crm(case_id=state.case_id, email=state.sender_email or "")
            state.crm_lookup = self._require_payload(result)
            state.record(action, rationale, state.crm_lookup)
            return

        if action == Action.LOOKUP_COMPANY_PROFILE:
            domain = (
                (state.crm_lookup or {}).get("matched_company_domain")
                or state.sender_domain
                or ""
            )
            result = self.airtable.lookup_company_profile(domain)
            state.company_profile = self._require_payload(result, allow_none=True) or {
                "found": False,
                "company_id": None,
                "fit_tier": None,
                "is_excluded": False,
                "region": None,
            }
            state.record(action, rationale, state.company_profile)
            return

        if action == Action.READ_PRIOR_INTERACTIONS:
            result = self.hubspot.read_prior_interactions(case_id=state.case_id)
            state.prior_interactions = self._require_payload(result, allow_none=True) or []
            state.record(action, rationale, state.prior_interactions)
            return

        if action == Action.CHECK_EXISTING_CUSTOMER:
            result = self.hubspot.check_existing_customer(state.sender_email or "", case_id=state.case_id)
            state.existing_customer_check = self._require_payload(result)
            state.record(action, rationale, state.existing_customer_check)
            return

        if action == Action.ESTIMATE_FIT:
            fit_assessment = self.controller.estimate_fit(state)
            state.fit_assessment = fit_assessment
            state.record(action, rationale, asdict(fit_assessment))
            return

        if action == Action.CHOOSE_FINAL_ROUTE:
            route_decision = self.controller.choose_final_route(state)
            state.route_decision = route_decision
            state.record(action, rationale, asdict(route_decision))
            return

        if action == Action.DRAFT_RESPONSE:
            if state.final_route == Route.SPAM:
                raise IntegrationError("Spam cases must not create a draft.")
            draft = self.controller.draft_response(state)
            result = self.gmail.create_draft(
                recipient=draft["recipient"],
                subject=draft["subject"],
                body=draft["body"],
                dry_run=dry_run,
            )
            payload = self._require_payload(result)
            state.draft = {**draft, "gmail_result": payload}
            state.record(action, rationale, {"route": draft["route"], "subject": draft["subject"]})
            return

        if action == Action.ESCALATE:
            state.terminal_action = Action.ESCALATE
            state.status = "completed"
            state.record(
                action,
                rationale,
                {
                    "final_route": state.final_route.value if state.final_route else None,
                    "requires_manual_review": True,
                },
            )
            self._finalize_run(state, dry_run=dry_run)
            return

        if action == Action.COMPLETE:
            if state.route_decision is None:
                raise IntegrationError("Cannot complete a run before a final route is chosen.")
            if state.final_route != Route.SPAM and state.draft is None:
                raise IntegrationError("Cannot complete a non-spam run without creating a draft.")
            state.terminal_action = Action.COMPLETE
            state.status = "completed"
            state.record(action, rationale, {"final_route": state.final_route.value})
            self._finalize_run(state, dry_run=dry_run)
            return

        raise ValueError(f"Unhandled action: {action.value}")

    def _fallback_to_escalation(self, state: TriageState, exc: Exception, dry_run: bool) -> None:
        state.route_decision = RouteDecision(
            route=Route.ESCALATE,
            confidence=0.51,
            rationale=f"The shell escalated after a runtime failure: {exc}",
            requires_manual_review=True,
        )
        if state.draft is None:
            try:
                self._execute(
                    state,
                    Action.DRAFT_RESPONSE,
                    "The shell is creating an acknowledgement draft for the escalated case.",
                    dry_run=dry_run,
                )
            except Exception:
                pass
        try:
            self._execute(
                state,
                Action.ESCALATE,
                "The deterministic shell escalated after a runtime or tool failure.",
                dry_run=dry_run,
            )
        except Exception:
            state.status = "failed"

    def _finalize_run(self, state: TriageState, dry_run: bool) -> None:
        assert state.route_decision is not None
        writeback = self.hubspot.write_ai_outcome(
            case_id=state.case_id,
            contact_email=state.sender_email or "",
            outcome={
                "ai_route": state.final_route.value,
                "ai_confidence": state.route_decision.confidence,
                "ai_summary": state.route_decision.rationale,
                "source_channel": state.source_channel,
                "requires_manual_review": state.route_decision.requires_manual_review,
            },
            dry_run=dry_run,
        )
        trace_result = self.airtable.log_action_trace(state.trace_payload(), dry_run=dry_run)
        state.writeback_result = self._require_payload(writeback)
        state.trace_log_result = self._require_payload(trace_result)
        state.action_trace[-1].observation = {
            **(state.action_trace[-1].observation or {}),
            "writeback_preview": state.writeback_result,
        }

    def _require_payload(self, result: OperationResult, allow_none: bool = False):
        if not result.success and not allow_none:
            raise IntegrationError(result.message)
        if result.payload is None and not allow_none:
            raise IntegrationError(f"{result.operation} returned no payload.")
        return result.payload
