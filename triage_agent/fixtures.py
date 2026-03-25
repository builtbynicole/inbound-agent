"""Helpers for loading local fixture and seed data."""

from __future__ import annotations

import json
from pathlib import Path

from triage_agent.config import find_project_root


def generated_dir() -> Path:
    return find_project_root() / "test-data" / "generated"


def load_generated_json(name: str) -> list[dict] | dict:
    path = generated_dir() / name
    return json.loads(path.read_text(encoding="utf-8"))


def load_companies() -> list[dict]:
    return load_generated_json("companies.json")  # type: ignore[return-value]


def load_contacts() -> list[dict]:
    return load_generated_json("contacts.json")  # type: ignore[return-value]


def load_inbound_cases() -> list[dict]:
    return load_generated_json("inbound_cases.json")  # type: ignore[return-value]


def load_eval_cases() -> list[dict]:
    return load_generated_json("eval_cases.json")  # type: ignore[return-value]


def load_tool_fixtures() -> list[dict]:
    return load_generated_json("tool_fixtures.json")  # type: ignore[return-value]


def load_policies() -> dict:
    return load_generated_json("policies.json")  # type: ignore[return-value]


def load_tool_fixture(case_id: str) -> dict | None:
    return next((item for item in load_tool_fixtures() if item["case_id"] == case_id), None)


def load_eval_case(case_id: str) -> dict | None:
    return next((item for item in load_eval_cases() if item["case_id"] == case_id), None)
