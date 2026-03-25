#!/usr/bin/env python3
"""Evaluate a blog article against the article-quality rubric."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from triage_agent.article_eval import ArticleEvalRequest, evaluate_article


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--article", default="blogs/day3", help="Path to the article file to evaluate.")
    parser.add_argument(
        "--prompt",
        default="docs/prompts/article_quality_eval.md",
        help="Path to the evaluation prompt/rubric.",
    )
    parser.add_argument(
        "--context",
        action="append",
        default=[],
        help="Optional supporting context file path. Repeat the flag to include multiple files.",
    )
    parser.add_argument("--model", default="gpt-5-mini", help="OpenAI model to use for evaluation.")
    parser.add_argument(
        "--reasoning-effort",
        default="low",
        help="Reasoning effort to request from the model.",
    )
    args = parser.parse_args()

    request = ArticleEvalRequest(
        article_path=Path(args.article),
        prompt_path=Path(args.prompt),
        model=args.model,
        reasoning_effort=args.reasoning_effort,
        supporting_context_paths=tuple(Path(path) for path in args.context),
    )
    result = evaluate_article(request)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
