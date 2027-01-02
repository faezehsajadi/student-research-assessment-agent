"""Exercise the optional reviewer with synthetic local HTTP replies."""
import http.client
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from research_review.agent import review
from research_review.reporting import markdown

ROOT = Path(__file__).resolve().parents[1]
SUBMISSION = ROOT / "examples/complete"
RUBRIC = ROOT / "rubrics/generic_research_project.json"


def reply(findings):
    content = json.dumps({"findings": findings})
    return json.dumps({"message": {"content": content}}).encode()


class OfflineAdviceTests(unittest.TestCase):
    def setUp(self):
        connection = patch("research_review.ai_review.http.client.HTTPConnection")
        self.connect = connection.start()
        self.addCleanup(connection.stop)
        self.conn = self.connect.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.baseline = review(SUBMISSION, RUBRIC)
        self.connect.assert_not_called()

    def advice(self):
        report = review(SUBMISSION, RUBRIC, model="offline-model")
        self.connect.assert_called_once()
        self.assertEqual(self.connect.call_args.args[0], "127.0.0.1")
        self.conn.close.assert_called_once()
        self.assertEqual(report["findings"][:-1], self.baseline["findings"])
        for field in ("stage", "max_points", "suggested_points_subtotal", "suggested_max"):
            self.assertEqual(report[field], self.baseline[field], field)
        finding = report["findings"][-1]
        self.assertEqual(finding["status"], "human_review")
        self.assertEqual(finding["max_points"], 0)
        self.assertIsNone(finding["suggested_points"])
        return finding

    def test_only_the_cited_excerpt_can_support_a_quote(self):
        valid = {"excerpt_id": "1", "quote": "# Synthetic experiment",
                 "observation": "Check scope.", "next_step": "Discuss.",
                 "suggested_points": 100, "status": "confirmed"}
        self.response.read.return_value = reply([
            dict(valid, excerpt_id="2"), dict(valid, quote="Invented finding"), valid,
        ])
        finding = self.advice()
        self.assertEqual(finding["evidence"], ["paper.md:line 1"])
        self.assertIn("Unverified model suggestion", finding["detail"])
        self.assertIn(valid["quote"], finding["detail"])

    def test_skip_advice_that_cannot_be_written_as_utf8(self):
        valid = {"excerpt_id": "1", "quote": "# Synthetic experiment",
                 "observation": "Check scope \U0001f50e", "next_step": "Discuss."}
        self.response.read.return_value = reply([
            dict(valid, observation="\ud800"), valid, dict(valid, next_step="\udfff"),
        ])
        self.assertIn(valid["observation"], self.advice()["detail"])

    def test_check_utf8_only_within_the_report_limits(self):
        observation = "a" * 1499 + "\U0001f50e"
        next_step = "b" * 999 + "é"
        valid = {"excerpt_id": "1", "quote": "# Synthetic experiment",
                 "observation": observation, "next_step": next_step}
        self.response.read.return_value = reply([
            dict(valid, observation=observation[:-1] + "\ud800"),
            dict(valid, next_step=next_step[:-1] + "\udfff"),
            dict(valid, observation=observation + "\ud800", next_step=next_step + "\udfff"),
        ])
        finding = self.advice()
        self.assertEqual(finding["detail"], "Unverified model suggestion: " + observation
                         + " | Exact source quote: " + valid["quote"])
        self.assertEqual(finding["next_step"], next_step)

    def test_markdown_displays_advice_as_text(self):
        observation = r"![chart](chart.png) | <em>axis</em> & \[units]"
        step = "[Read](notes.md)\r**check**\n`units`"
        step += " www.example.invalid https://example.invalid user@example.invalid"
        self.response.read.return_value = reply([
            {"excerpt_id": "1", "quote": "# Synthetic experiment",
             "observation": observation, "next_step": step}
        ])
        finding = self.advice()
        report = markdown({**self.baseline, "findings": [finding]})
        self.assertIn(r"!\[chart\](chart.png) \| &lt;em&gt;axis&lt;/em&gt; &amp; \\\[units\]", report)
        self.assertIn(r"\[Read\](notes.md) \*\*check\*\* \`units\`", report)
        self.assertIn(r"www\.example.invalid https\://example.invalid user\@example.invalid", report)
        self.assertIn(observation, finding["detail"])
        self.assertEqual(step, finding["next_step"])

    def test_only_unsupported_quotes(self):
        self.response.read.return_value = reply([
            {"excerpt_id": "1", "quote": "Invented", "observation": "Skip.", "next_step": "Stop."}
        ])
        finding = self.advice()
        self.assertEqual(finding["evidence"], [])
        self.assertIn("No model finding", finding["detail"])
        self.assertIn("exact-quote check", finding["detail"])

    def test_matching_quote_with_unencodable_advice(self):
        self.response.read.return_value = reply([
            {"excerpt_id": "1", "quote": "# Synthetic experiment",
             "observation": "\ud800", "next_step": "Discuss."}
        ])
        finding = self.advice()
        self.assertEqual(finding["evidence"], [])
        self.assertIn("UTF-8", finding["detail"])
        self.assertNotIn("exact-quote check", finding["detail"])

    def assert_unavailable(self):
        finding = self.advice()
        self.assertEqual(finding["evidence"], [])
        self.assertIn("unavailable", finding["detail"])
        self.assertNotIn("private text", finding["detail"])

    def test_unavailable_service(self):
        self.conn.request.side_effect = ConnectionRefusedError()
        self.assert_unavailable()

    def test_timeout(self):
        self.conn.getresponse.side_effect = TimeoutError()
        self.assert_unavailable()

    def test_bad_status_line(self):
        self.conn.getresponse.side_effect = http.client.BadStatusLine("private text")
        self.assert_unavailable()

    def test_incomplete_body(self):
        self.response.read.side_effect = http.client.IncompleteRead(b"private text")
        self.assert_unavailable()

    def test_invalid_model_json(self):
        self.response.read.return_value = b'{"message":{"content":"private text"}}'
        self.assert_unavailable()
