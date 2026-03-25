"""Controller implementations for the bounded triage loop."""

from __future__ import annotations

import json
from typing import Any, Protocol

from triage_agent.config import ConfigError
from triage_agent.runtime.models import (
    Action,
    ControllerDecision,
    FitAssessment,
    IntentClassification,
    Route,
    RouteDecision,
    TriageState,
)

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - optional dependency guard
    OpenAI = None  # type: ignore[assignment]


class TriageController(Protocol):
    def choose_next_action(self, state: TriageState, allowed_actions: list[Action]) -> ControllerDecision: ...
    def classify_intent(self, state: TriageState) -> IntentClassification: ...
    def estimate_fit(self, state: TriageState) -> FitAssessment: ...
    def choose_final_route(self, state: TriageState) -> RouteDecision: ...
    def draft_response(self, state: TriageState) -> dict: ...


class ReferenceController:
    """Deterministic baseline for exercising the bounded loop."""

    def choose_next_action(self, state: TriageState, allowed_actions: list[Action]) -> ControllerDecision:
        rationale_by_action = {
            Action.READ_INBOUND: "The loop needs the raw inbound before any judgment can happen.",
            Action.CLASSIFY_INTENT: "Intent classification establishes the first business hypothesis for the case.",
            Action.LOOKUP_CRM: "CRM context is the first deterministic check for customer state and prior account knowledge.",
            Action.LOOKUP_COMPANY_PROFILE: "This route family depends on fit and exclusion checks from the company profile.",
            Action.READ_PRIOR_INTERACTIONS: "Support-heavy cases should inspect prior interactions before a final route is chosen.",
            Action.CHECK_EXISTING_CUSTOMER: "Customer verification is required when support signals or ambiguity are present.",
            Action.ESTIMATE_FIT: "Fit estimation translates company profile data into a routing-relevant judgment.",
            Action.CHOOSE_FINAL_ROUTE: "The controller now has enough evidence to commit to a business route.",
            Action.DRAFT_RESPONSE: "Every non-spam outcome should leave a human-reviewable draft behind.",
            Action.ESCALATE: "The case is ambiguous enough that the bounded loop should stop and hand off.",
            Action.COMPLETE: "The route is set, the draft requirement is satisfied, and deterministic writeback can finish the run.",
        }
        action = allowed_actions[0]
        return ControllerDecision(action=action, rationale=rationale_by_action[action])

    def classify_intent(self, state: TriageState) -> IntentClassification:
        text = " ".join(part for part in [state.subject, state.body] if part).lower()
        domain = (state.sender_domain or "").lower()
        blocked_domains = {
            item.lower() for item in (state.policy_snapshot or {}).get("blocked_domains", [])
        }

        spam_markers = [
            "guaranteed meetings",
            "10m contacts",
            "crypto",
            "affiliate payouts",
            "white labeling",
            "seo traffic",
            "database of",
            "lead gen partnership",
        ]
        support_markers = [
            "support",
            "account access",
            "permissions change",
            "billing problem",
            "restore access",
            "workspace",
            "dashboard",
            "invoice",
        ]
        sales_markers = [
            "demo",
            "pricing",
            "pilot",
            "evaluation",
            "evaluating",
            "rollout",
            "product overview",
            "qualification tooling",
            "your software",
            "low-cost option",
            "curious whether",
        ]
        urgent_markers = ["this week", "month end", "quickly", "urgent", "today"]
        nurture_markers = [
            "next quarter",
            "next half",
            "not buying immediately",
            "self-serve",
            "budget and timing",
            "collecting information",
        ]
        ambiguity_markers = [
            "cannot tell whether",
            "contract lapsed",
            "if it still exists",
            "not sure if this should go",
            "used your product last year",
            "different domain",
            "maybe a demo",
        ]

        spam_signal = domain in blocked_domains or any(marker in text for marker in spam_markers)
        support_signal = any(marker in text for marker in support_markers)
        sales_signal = any(marker in text for marker in sales_markers)
        ambiguous = any(marker in text for marker in ambiguity_markers) or (support_signal and sales_signal)
        urgent = any(marker in text for marker in urgent_markers)
        nurture = any(marker in text for marker in nurture_markers)

        if spam_signal and not (support_signal or sales_signal):
            return IntentClassification(
                bucket="spam",
                rationale="Blocked-domain or solicitation language dominates the message.",
                urgency="low",
                spam_signal=True,
            )
        if ambiguous:
            return IntentClassification(
                bucket="ambiguous",
                rationale="The inbound mixes sales/support signals or explicitly states unresolved customer state.",
                urgency="high" if urgent else "medium",
                support_signal=support_signal,
                sales_signal=sales_signal,
                ambiguity_signal=True,
            )
        if support_signal:
            return IntentClassification(
                bucket="support",
                rationale="Operational/account-help language is the strongest signal in the inbound.",
                urgency="medium",
                support_signal=True,
            )
        if nurture:
            return IntentClassification(
                bucket="nurture",
                rationale="The sender shows real interest but explicitly frames the work as early-stage research.",
                urgency="low",
                sales_signal=True,
            )
        if sales_signal and urgent:
            return IntentClassification(
                bucket="sales_urgent",
                rationale="The sender shows buying intent and near-term urgency.",
                urgency="high",
                sales_signal=True,
            )
        if sales_signal:
            return IntentClassification(
                bucket="sales_standard",
                rationale="The sender shows credible buying intent without immediate urgency.",
                urgency="medium",
                sales_signal=True,
            )
        return IntentClassification(
            bucket="unknown",
            rationale="The inbound does not fit a safe known pattern yet.",
            urgency="unknown",
            ambiguity_signal=False,
        )

    def estimate_fit(self, state: TriageState) -> FitAssessment:
        profile = state.company_profile or {}
        fit_tier = profile.get("fit_tier")
        excluded = bool(profile.get("is_excluded"))
        if excluded:
            rationale = "The company profile falls into an excluded bucket, so the case should not enter the normal sales path."
        elif fit_tier == "low":
            rationale = "The company appears real but materially outside the ideal customer profile."
        elif fit_tier in {"high", "medium"}:
            rationale = f"The company profile is a {fit_tier}-fit match for the product."
        else:
            rationale = "No reliable fit signal is available from the company profile."
        return FitAssessment(fit_tier=fit_tier, excluded=excluded, rationale=rationale)

    def choose_final_route(self, state: TriageState) -> RouteDecision:
        classification = state.classification
        fit = state.fit_assessment
        customer_result = (state.existing_customer_check or {}).get("result")
        blocked_domains = {
            item.lower() for item in (state.policy_snapshot or {}).get("blocked_domains", [])
        }

        if (state.sender_domain or "").lower() in blocked_domains or classification.bucket == "spam":
            return RouteDecision(
                route=Route.SPAM,
                confidence=0.99,
                rationale="The sender matches blocked-domain or solicitation rules, so the case is non-buyer noise.",
                requires_manual_review=False,
            )
        if classification.ambiguity_signal or customer_result == "inconclusive":
            return RouteDecision(
                route=Route.ESCALATE,
                confidence=0.84,
                rationale="The evidence still contains conflicting customer-state or intent signals, so the bounded loop should hand off.",
                requires_manual_review=True,
            )
        if classification.bucket == "support" and customer_result == "true":
            return RouteDecision(
                route=Route.SUPPORT,
                confidence=0.95,
                rationale="The sender looks like a confirmed existing customer and the request is operational.",
                requires_manual_review=False,
            )
        if classification.bucket == "support":
            return RouteDecision(
                route=Route.ESCALATE,
                confidence=0.71,
                rationale="Support language is present, but customer state is not safely verified.",
                requires_manual_review=True,
            )
        if fit.excluded:
            return RouteDecision(
                route=Route.REJECT,
                confidence=0.95,
                rationale="The sender is real, but policy excludes this company from the active ICP.",
                requires_manual_review=False,
            )
        if fit.fit_tier == "low":
            return RouteDecision(
                route=Route.REJECT,
                confidence=0.92,
                rationale="The company is materially below the target-fit threshold for this workflow.",
                requires_manual_review=False,
            )
        if classification.bucket == "nurture":
            return RouteDecision(
                route=Route.NURTURE,
                confidence=0.91,
                rationale="The inquiry is real, but the message explicitly signals early-stage timing and weak urgency.",
                requires_manual_review=False,
            )
        if classification.bucket == "sales_urgent" and fit.fit_tier == "high":
            return RouteDecision(
                route=Route.SALES_FASTTRACK,
                confidence=0.96,
                rationale="This is a high-fit account with clear buying urgency, so the case should be fast-tracked.",
                requires_manual_review=False,
            )
        if classification.bucket in {"sales_urgent", "sales_standard"} and fit.fit_tier in {"high", "medium"}:
            return RouteDecision(
                route=Route.SALES_STANDARD,
                confidence=0.89,
                rationale="The sender looks like a credible buyer, but the evidence does not justify a fast-track path.",
                requires_manual_review=False,
            )
        return RouteDecision(
            route=Route.ESCALATE,
            confidence=0.67,
            rationale="The case does not fit a safe deterministic pattern, so manual review is the safer outcome.",
            requires_manual_review=True,
        )

    def draft_response(self, state: TriageState) -> dict:
        assert state.route_decision is not None
        route = state.route_decision.route
        sender = state.sender_email or "the sender"

        if route == Route.SALES_FASTTRACK:
            subject = f"Re: {state.subject}"
            body = (
                f"Hi,\n\nThanks for reaching out. Your request looks time-sensitive, so I am flagging it for immediate sales follow-up. "
                "Someone from the team should reach out shortly to coordinate next steps.\n\nBest,\nInbound Triage Agent"
            )
        elif route == Route.SALES_STANDARD:
            subject = f"Re: {state.subject}"
            body = (
                "Hi,\n\nThanks for the note. I am routing this to the sales team for a standard follow-up on pricing, setup, and fit. "
                "They should get back to you with the right next steps.\n\nBest,\nInbound Triage Agent"
            )
        elif route == Route.NURTURE:
            subject = f"Re: {state.subject}"
            body = (
                "Hi,\n\nThanks for reaching out. I am logging this as an early-stage inquiry and routing it for a lower-pressure follow-up. "
                "The team can share overview materials while your timing and budget become clearer.\n\nBest,\nInbound Triage Agent"
            )
        elif route == Route.SUPPORT:
            subject = f"Re: {state.subject}"
            body = (
                "Hi,\n\nThanks for the detail. I am routing this to support because it looks like an existing-customer operational issue. "
                "The support team should review the account-access problem and reply with next steps.\n\nBest,\nInbound Triage Agent"
            )
        elif route == Route.REJECT:
            subject = f"Re: {state.subject}"
            body = (
                "Hi,\n\nThanks for the inquiry. Based on the information provided, this does not look like a strong fit for the workflow we support today. "
                "The team can decide whether to send a lightweight response or decline.\n\nBest,\nInbound Triage Agent"
            )
        elif route == Route.ESCALATE:
            subject = f"Re: {state.subject}"
            body = (
                f"Hi,\n\nThanks for the note from {sender}. The request needs manual review because the customer state or routing path is still unclear. "
                "A teammate should review it before any definitive reply is sent.\n\nBest,\nInbound Triage Agent"
            )
        else:
            raise ValueError(f"No draft should be created for route {route.value}.")

        return {
            "recipient": state.sender_email,
            "subject": subject,
            "body": body,
            "route": route.value,
            "rationale": state.route_decision.rationale,
        }

    def _needs_company_profile(self, state: TriageState) -> bool:
        return state.company_profile is None and state.classification.bucket in {
            "sales_urgent",
            "sales_standard",
            "nurture",
            "ambiguous",
            "unknown",
        }

    def _needs_prior_interactions(self, state: TriageState) -> bool:
        return state.prior_interactions is None and state.classification.bucket == "support"

    def _needs_existing_customer_check(self, state: TriageState) -> bool:
        return state.existing_customer_check is None and state.classification.bucket in {
            "support",
            "ambiguous",
        }

    def _needs_fit_estimate(self, state: TriageState) -> bool:
        return (
            state.company_profile is not None
            and state.fit_assessment.fit_tier is None
            and state.classification.bucket in {"sales_urgent", "sales_standard", "nurture", "unknown"}
        )


class OpenAIController:
    """OpenAI-backed controller for bounded triage judgments."""

    def __init__(
        self,
        api_key: str,
        model: str,
        reasoning_effort: str,
        client: Any | None = None,
    ) -> None:
        if client is None and OpenAI is None:
            raise ConfigError("The openai package is required to use the OpenAI controller.")
        self.client = client or OpenAI(api_key=api_key)
        self.model = model
        self.reasoning_effort = reasoning_effort

    def choose_next_action(self, state: TriageState, allowed_actions: list[Action]) -> ControllerDecision:
        payload = self._call_json_schema(
            schema_name="triage_next_action",
            schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "action": {"type": "string", "enum": [action.value for action in allowed_actions]},
                    "rationale": {"type": "string"},
                },
                "required": ["action", "rationale"],
            },
            instructions=(
                "You are the controller for a bounded inbound triage loop. "
                "Choose exactly one next action from the allowed action set. "
                "Prefer the minimum action that resolves uncertainty without wasting steps. "
                "Do not choose actions outside the allowed list."
            ),
            task_payload={
                "allowed_actions": [action.value for action in allowed_actions],
                "state": self._state_snapshot(state),
            },
        )
        return ControllerDecision(action=Action(payload["action"]), rationale=payload["rationale"])

    def classify_intent(self, state: TriageState) -> IntentClassification:
        payload = self._call_json_schema(
            schema_name="triage_intent_classification",
            schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "bucket": {
                        "type": "string",
                        "enum": ["spam", "support", "nurture", "sales_urgent", "sales_standard", "ambiguous", "unknown"],
                    },
                    "rationale": {"type": "string"},
                    "urgency": {"type": "string", "enum": ["unknown", "low", "medium", "high"]},
                    "support_signal": {"type": "boolean"},
                    "sales_signal": {"type": "boolean"},
                    "spam_signal": {"type": "boolean"},
                    "ambiguity_signal": {"type": "boolean"},
                },
                "required": [
                    "bucket",
                    "rationale",
                    "urgency",
                    "support_signal",
                    "sales_signal",
                    "spam_signal",
                    "ambiguity_signal",
                ],
            },
            instructions=(
                "Classify the inbound for a B2B inbound triage workflow. "
                "Focus on the next business state, not surface wording alone. "
                "Use 'ambiguous' when customer state or mixed sales/support intent is unresolved."
            ),
            task_payload={
                "inbound": self._inbound_snapshot(state),
                "policy_snapshot": state.policy_snapshot,
            },
        )
        return IntentClassification(**payload)

    def estimate_fit(self, state: TriageState) -> FitAssessment:
        payload = self._call_json_schema(
            schema_name="triage_fit_assessment",
            schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "fit_tier": {"type": ["string", "null"]},
                    "excluded": {"type": "boolean"},
                    "rationale": {"type": "string"},
                },
                "required": ["fit_tier", "excluded", "rationale"],
            },
            instructions=(
                "Estimate company fit for the inbound triage workflow. "
                "Use the provided company profile and policy context only. "
                "Do not infer fit signals that are not supported by the state."
            ),
            task_payload={
                "classification": self._dataclass_dict(state.classification),
                "company_profile": state.company_profile,
                "policy_snapshot": state.policy_snapshot,
            },
        )
        return FitAssessment(**payload)

    def choose_final_route(self, state: TriageState) -> RouteDecision:
        payload = self._call_json_schema(
            schema_name="triage_route_decision",
            schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "route": {"type": "string", "enum": [route.value for route in Route]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "rationale": {"type": "string"},
                    "requires_manual_review": {"type": "boolean"},
                },
                "required": ["route", "confidence", "rationale", "requires_manual_review"],
            },
            instructions=(
                "Choose the final business route for this inbound. "
                "Honor blocked domains, exclusion rules, and customer-state ambiguity. "
                "Prefer ESCALATE when the evidence remains risky or contradictory."
            ),
            task_payload={
                "state": self._state_snapshot(state),
                "route_definitions": (state.policy_snapshot or {}).get("routes", {}),
            },
        )
        return RouteDecision(route=Route(payload["route"]), confidence=payload["confidence"], rationale=payload["rationale"], requires_manual_review=payload["requires_manual_review"])

    def draft_response(self, state: TriageState) -> dict:
        payload = self._call_json_schema(
            schema_name="triage_draft_response",
            schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "recipient": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                    "route": {"type": "string", "enum": [route.value for route in Route if route != Route.SPAM]},
                    "rationale": {"type": "string"},
                },
                "required": ["recipient", "subject", "body", "route", "rationale"],
            },
            instructions=(
                "Draft a concise human-reviewable outbound reply for a triaged inbound case. "
                "Do not invent unsupported facts or make delivery promises. "
                "For ESCALATE, write a handoff-style acknowledgement instead of a definitive answer."
            ),
            task_payload={
                "state": self._state_snapshot(state),
                "recipient": state.sender_email,
            },
            max_output_tokens=700,
        )
        return payload

    def _call_json_schema(
        self,
        *,
        schema_name: str,
        schema: dict[str, Any],
        instructions: str,
        task_payload: dict[str, Any],
        max_output_tokens: int = 500,
    ) -> dict[str, Any]:
        response = self.client.responses.create(
            model=self.model,
            reasoning={"effort": self.reasoning_effort},
            instructions=instructions,
            input=json.dumps(task_payload, ensure_ascii=True, indent=2),
            max_output_tokens=max_output_tokens,
            text={
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "strict": True,
                    "schema": schema,
                }
            },
        )
        return json.loads(response.output_text)

    def _state_snapshot(self, state: TriageState) -> dict[str, Any]:
        return self._json_safe({
            "case_id": state.case_id,
            "step_count": state.step_count,
            "max_steps": state.max_steps,
            "source_channel": state.source_channel,
            "sender_email": state.sender_email,
            "sender_domain": state.sender_domain,
            "subject": state.subject,
            "body": state.body,
            "policy_snapshot": state.policy_snapshot,
            "crm_lookup": state.crm_lookup,
            "company_profile": state.company_profile,
            "prior_interactions": state.prior_interactions,
            "existing_customer_check": state.existing_customer_check,
            "classification": self._dataclass_dict(state.classification),
            "fit_assessment": self._dataclass_dict(state.fit_assessment),
            "route_decision": self._dataclass_dict(state.route_decision),
            "draft_created": state.draft is not None,
            "action_trace": [
                {
                    "step": entry.step,
                    "action": entry.action,
                    "rationale": entry.rationale,
                    "observation": entry.observation,
                }
                for entry in state.action_trace
            ],
        })

    def _inbound_snapshot(self, state: TriageState) -> dict[str, Any]:
        return {
            "source_channel": state.source_channel,
            "sender_email": state.sender_email,
            "sender_domain": state.sender_domain,
            "subject": state.subject,
            "body": state.body,
        }

    def _dataclass_dict(self, value: Any) -> Any:
        if value is None:
            return None
        return value.__dict__

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: self._json_safe(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._json_safe(item) for item in value]
        if isinstance(value, tuple):
            return [self._json_safe(item) for item in value]
        if isinstance(value, (Action, Route)):
            return value.value
        return value
