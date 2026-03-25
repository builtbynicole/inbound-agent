"""Typed runtime models for the bounded triage loop."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Action(str, Enum):
    READ_INBOUND = "READ_INBOUND"
    LOOKUP_CRM = "LOOKUP_CRM"
    LOOKUP_COMPANY_PROFILE = "LOOKUP_COMPANY_PROFILE"
    READ_PRIOR_INTERACTIONS = "READ_PRIOR_INTERACTIONS"
    CLASSIFY_INTENT = "CLASSIFY_INTENT"
    ESTIMATE_FIT = "ESTIMATE_FIT"
    CHECK_EXISTING_CUSTOMER = "CHECK_EXISTING_CUSTOMER"
    CHOOSE_FINAL_ROUTE = "CHOOSE_FINAL_ROUTE"
    ESCALATE = "ESCALATE"
    DRAFT_RESPONSE = "DRAFT_RESPONSE"
    COMPLETE = "COMPLETE"


class Route(str, Enum):
    SALES_FASTTRACK = "SALES_FASTTRACK"
    SALES_STANDARD = "SALES_STANDARD"
    NURTURE = "NURTURE"
    SUPPORT = "SUPPORT"
    REJECT = "REJECT"
    SPAM = "SPAM"
    ESCALATE = "ESCALATE"


@dataclass
class IntentClassification:
    bucket: str | None = None
    rationale: str = ""
    urgency: str = "unknown"
    support_signal: bool = False
    sales_signal: bool = False
    spam_signal: bool = False
    ambiguity_signal: bool = False


@dataclass
class FitAssessment:
    fit_tier: str | None = None
    excluded: bool = False
    rationale: str = ""


@dataclass
class RouteDecision:
    route: Route
    confidence: float
    rationale: str
    requires_manual_review: bool


@dataclass
class ControllerDecision:
    action: Action
    rationale: str


@dataclass
class TraceEntry:
    step: int
    action: str
    rationale: str
    observation: Any = None


@dataclass
class TriageState:
    case_id: str
    max_steps: int = 8
    source_channel: str | None = None
    sender_email: str | None = None
    sender_domain: str | None = None
    subject: str | None = None
    body: str | None = None
    inbound: dict | None = None
    policy_snapshot: dict | None = None
    crm_lookup: dict | None = None
    company_profile: dict | None = None
    prior_interactions: list[dict] | None = None
    existing_customer_check: dict | None = None
    classification: IntentClassification = field(default_factory=IntentClassification)
    fit_assessment: FitAssessment = field(default_factory=FitAssessment)
    route_decision: RouteDecision | None = None
    draft: dict | None = None
    action_trace: list[TraceEntry] = field(default_factory=list)
    writeback_result: dict | None = None
    trace_log_result: dict | None = None
    status: str = "pending"
    terminal_action: Action | None = None

    @property
    def step_count(self) -> int:
        return len(self.action_trace)

    @property
    def final_route(self) -> Route | None:
        if self.route_decision is None:
            return None
        return self.route_decision.route

    def can_execute_more_actions(self) -> bool:
        return self.step_count < self.max_steps

    def record(self, action: Action, rationale: str, observation: Any = None) -> None:
        self.action_trace.append(
            TraceEntry(
                step=self.step_count + 1,
                action=action.value,
                rationale=rationale,
                observation=observation,
            )
        )

    def trace_payload(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "status": self.status,
            "final_route": self.final_route.value if self.final_route else None,
            "step_count": self.step_count,
            "actions": [entry.action for entry in self.action_trace],
            "entries": [asdict(entry) for entry in self.action_trace],
        }


@dataclass
class TriageRunResult:
    state: TriageState
    success: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "state": {
                "case_id": self.state.case_id,
                "status": self.state.status,
                "final_route": self.state.final_route.value if self.state.final_route else None,
                "confidence": self.state.route_decision.confidence if self.state.route_decision else None,
                "route_rationale": self.state.route_decision.rationale if self.state.route_decision else None,
                "step_count": self.state.step_count,
                "draft_created": self.state.draft is not None,
                "actions": [entry.action for entry in self.state.action_trace],
                "trace": [asdict(entry) for entry in self.state.action_trace],
                "writeback_result": self.state.writeback_result,
                "trace_log_result": self.state.trace_log_result,
            },
        }
