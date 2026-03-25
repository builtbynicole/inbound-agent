"""Runtime verification for the Day 3 bounded triage loop."""

from __future__ import annotations

import json
import unittest

from triage_agent.config import load_config
from triage_agent.runtime.models import Action, Route, RouteDecision, TriageState
from triage_agent.runtime import OpenAIController, ReferenceController, TriageService


class TriageRuntimeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.service = TriageService(load_config(), controller=ReferenceController())

    def test_sales_fasttrack_case(self) -> None:
        result = self.service.run_case("CASE-001")
        self.assertTrue(result.success)
        self.assertEqual(result.state.final_route.value, "SALES_FASTTRACK")
        self.assertEqual(
            [entry.action for entry in result.state.action_trace],
            [
                "READ_INBOUND",
                "CLASSIFY_INTENT",
                "LOOKUP_CRM",
                "LOOKUP_COMPANY_PROFILE",
                "ESTIMATE_FIT",
                "CHOOSE_FINAL_ROUTE",
                "DRAFT_RESPONSE",
                "COMPLETE",
            ],
        )

    def test_support_case_uses_customer_checks(self) -> None:
        result = self.service.run_case("CASE-046")
        self.assertTrue(result.success)
        self.assertEqual(result.state.final_route.value, "SUPPORT")
        self.assertIn("READ_PRIOR_INTERACTIONS", [entry.action for entry in result.state.action_trace])
        self.assertIn("CHECK_EXISTING_CUSTOMER", [entry.action for entry in result.state.action_trace])

    def test_spam_case_skips_draft(self) -> None:
        result = self.service.run_case("CASE-066")
        self.assertTrue(result.success)
        self.assertEqual(result.state.final_route.value, "SPAM")
        self.assertIsNone(result.state.draft)
        self.assertNotIn("DRAFT_RESPONSE", [entry.action for entry in result.state.action_trace])

    def test_ambiguous_case_escalates_within_budget(self) -> None:
        result = self.service.run_case("CASE-076")
        self.assertTrue(result.success)
        self.assertEqual(result.state.final_route.value, "ESCALATE")
        self.assertEqual(result.state.step_count, 8)
        self.assertEqual(result.state.action_trace[-1].action, "ESCALATE")


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.output_text = json.dumps(payload)


class FakeResponsesClient:
    def __init__(self, payloads: dict[str, dict]) -> None:
        self.payloads = payloads
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        schema_name = kwargs["text"]["format"]["name"]
        return FakeResponse(self.payloads[schema_name])


class FakeOpenAIClient:
    def __init__(self, payloads: dict[str, dict]) -> None:
        self.responses = FakeResponsesClient(payloads)


class OpenAIControllerTest(unittest.TestCase):
    def test_openai_controller_uses_structured_outputs(self) -> None:
        client = FakeOpenAIClient(
            {
                "triage_next_action": {
                    "action": "CHOOSE_FINAL_ROUTE",
                    "rationale": "Enough evidence is already present to choose a route.",
                }
            }
        )
        controller = OpenAIController(
            api_key="test",
            model="gpt-5-mini",
            reasoning_effort="low",
            client=client,
        )
        state = TriageState(case_id="CASE-XYZ")
        state.inbound = {"case_id": "CASE-XYZ"}
        state.source_channel = "email"
        state.sender_email = "alex@example.com"
        state.sender_domain = "example.com"
        state.subject = "Pricing question"
        state.body = "We need pricing and setup details."
        state.policy_snapshot = {"routes": {"SALES_STANDARD": "Qualified sales lead."}}
        state.route_decision = RouteDecision(
            route=Route.SALES_STANDARD,
            confidence=0.82,
            rationale="Existing evidence points to a standard sales route.",
            requires_manual_review=False,
        )

        decision = controller.choose_next_action(state, [Action.CHOOSE_FINAL_ROUTE, Action.COMPLETE])

        self.assertEqual(decision.action, Action.CHOOSE_FINAL_ROUTE)
        self.assertEqual(client.responses.calls[0]["text"]["format"]["type"], "json_schema")
        self.assertEqual(client.responses.calls[0]["reasoning"]["effort"], "low")


if __name__ == "__main__":
    unittest.main()
