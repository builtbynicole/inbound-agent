"""Run one inbound case through the bounded Day 3 runtime."""

from __future__ import annotations

import argparse
import json

from triage_agent.config import load_config
from triage_agent.runtime import OpenAIController, ReferenceController, TriageService


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-id", default="CASE-001")
    parser.add_argument("--write", action="store_true", help="Attempt live writeback instead of preview mode.")
    parser.add_argument(
        "--controller",
        choices=["openai", "reference"],
        default="openai",
        help="Choose the controller implementation. 'openai' uses the Responses API when OPENAI_API_KEY is configured.",
    )
    args = parser.parse_args()

    config = load_config()
    controller = None
    if args.controller == "reference":
        controller = ReferenceController()
    elif not config.openai_api_key:
        raise SystemExit("OPENAI_API_KEY is required to run the OpenAI controller.")
    else:
        controller = OpenAIController(
            api_key=config.openai_api_key,
            model=config.openai_model,
            reasoning_effort=config.openai_reasoning_effort,
        )
    service = TriageService(config, controller=controller)
    result = service.run_case(case_id=args.case_id, dry_run=not args.write)
    print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    main()
