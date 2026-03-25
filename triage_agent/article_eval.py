"""Helpers for evaluating blog article quality with OpenAI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openai import OpenAI


DEFAULT_MODEL = "gpt-5-mini"
DEFAULT_REASONING_EFFORT = "low"


@dataclass
class ArticleEvalRequest:
    article_path: Path
    prompt_path: Path
    model: str = DEFAULT_MODEL
    reasoning_effort: str = DEFAULT_REASONING_EFFORT
    supporting_context_paths: tuple[Path, ...] = ()


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def build_eval_input(request: ArticleEvalRequest) -> dict[str, Any]:
    supporting_context = []
    for path in request.supporting_context_paths:
        supporting_context.append(
            {
                "path": str(path),
                "content": load_text(path),
            }
        )
    return {
        "article_path": str(request.article_path),
        "article_text": load_text(request.article_path),
        "supporting_context": supporting_context,
    }


def article_eval_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "scores": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "argument_clarity": {"type": "integer", "minimum": 1, "maximum": 5},
                    "opening_strength": {"type": "integer", "minimum": 1, "maximum": 5},
                    "specificity_and_evidence": {"type": "integer", "minimum": 1, "maximum": 5},
                    "structure_and_pacing": {"type": "integer", "minimum": 1, "maximum": 5},
                    "audience_clarity": {"type": "integer", "minimum": 1, "maximum": 5},
                    "technical_grounding": {"type": "integer", "minimum": 1, "maximum": 5},
                    "originality_of_phrasing": {"type": "integer", "minimum": 1, "maximum": 5},
                    "overall_publish_readiness": {"type": "integer", "minimum": 1, "maximum": 5},
                },
                "required": [
                    "argument_clarity",
                    "opening_strength",
                    "specificity_and_evidence",
                    "structure_and_pacing",
                    "audience_clarity",
                    "technical_grounding",
                    "originality_of_phrasing",
                    "overall_publish_readiness",
                ],
            },
            "findings": {
                "type": "array",
                "minItems": 3,
                "maxItems": 7,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                        "title": {"type": "string"},
                        "detail": {"type": "string"},
                    },
                    "required": ["severity", "title", "detail"],
                },
            },
            "verdict": {"type": "string"},
            "publish_ready": {"type": "boolean"},
            "revision_plan": {
                "type": "array",
                "minItems": 2,
                "maxItems": 6,
                "items": {"type": "string"},
            },
        },
        "required": ["scores", "findings", "verdict", "publish_ready", "revision_plan"],
    }


def evaluate_article(request: ArticleEvalRequest, client: Any | None = None) -> dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY")
    if client is None and not api_key:
        raise ValueError("OPENAI_API_KEY is required to evaluate an article.")

    openai_client = client or OpenAI(api_key=api_key)
    instructions = load_text(request.prompt_path)
    task_payload = build_eval_input(request)

    response = openai_client.responses.create(
        model=request.model,
        reasoning={"effort": request.reasoning_effort},
        instructions=instructions,
        input=json.dumps(task_payload, ensure_ascii=True, indent=2),
        max_output_tokens=1800,
        text={
            "format": {
                "type": "json_schema",
                "name": "article_quality_evaluation",
                "strict": True,
                "schema": article_eval_schema(),
            }
        },
    )
    return json.loads(response.output_text)
