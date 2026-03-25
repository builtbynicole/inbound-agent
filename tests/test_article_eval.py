"""Tests for article evaluation helpers."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from triage_agent.article_eval import ArticleEvalRequest, build_eval_input, evaluate_article


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.output_text = json.dumps(payload)


class FakeResponsesClient:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return FakeResponse(self.payload)


class FakeOpenAIClient:
    def __init__(self, payload: dict) -> None:
        self.responses = FakeResponsesClient(payload)


class ArticleEvalTest(unittest.TestCase):
    def test_build_eval_input_includes_supporting_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            article = root / "article.md"
            prompt = root / "prompt.md"
            context = root / "context.md"
            article.write_text("Article body", encoding="utf-8")
            prompt.write_text("Prompt body", encoding="utf-8")
            context.write_text("Context body", encoding="utf-8")

            payload = build_eval_input(
                ArticleEvalRequest(
                    article_path=article,
                    prompt_path=prompt,
                    supporting_context_paths=(context,),
                )
            )

            self.assertEqual(payload["article_text"], "Article body")
            self.assertEqual(payload["supporting_context"][0]["content"], "Context body")

    def test_evaluate_article_uses_json_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            article = root / "article.md"
            prompt = root / "prompt.md"
            article.write_text("Article body", encoding="utf-8")
            prompt.write_text("Prompt body", encoding="utf-8")
            fake_client = FakeOpenAIClient(
                {
                    "scores": {
                        "argument_clarity": 4,
                        "opening_strength": 4,
                        "specificity_and_evidence": 4,
                        "structure_and_pacing": 4,
                        "audience_clarity": 4,
                        "technical_grounding": 4,
                        "originality_of_phrasing": 4,
                        "overall_publish_readiness": 4,
                    },
                    "findings": [
                        {"severity": "high", "title": "Sharper opening", "detail": "Open with the main conflict faster."},
                        {"severity": "medium", "title": "More evidence", "detail": "Add one more concrete repo anchor."},
                        {"severity": "low", "title": "Trim repetition", "detail": "Cut repeated summary lines."},
                    ],
                    "verdict": "Strong draft with a few revision needs.",
                    "publish_ready": False,
                    "revision_plan": ["Tighten the opening.", "Add one more concrete example."],
                }
            )

            result = evaluate_article(
                ArticleEvalRequest(article_path=article, prompt_path=prompt),
                client=fake_client,
            )

            self.assertFalse(result["publish_ready"])
            self.assertEqual(
                fake_client.responses.calls[0]["text"]["format"]["name"],
                "article_quality_evaluation",
            )


if __name__ == "__main__":
    unittest.main()
