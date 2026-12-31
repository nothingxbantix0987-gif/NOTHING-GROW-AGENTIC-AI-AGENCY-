import unittest

from nothing_grow.orchestrator import MasterAgent


class FakeLocalAI:
    def __init__(self):
        self.last_max_tokens = None

    def generate(self, task, agent="general", model="local-model", max_tokens=256):
        self.last_max_tokens = max_tokens
        return f"Local draft for {agent}: {task}"


class LocalAIOrchestrationTests(unittest.TestCase):
    def test_template_mode_does_not_call_ai(self):
        master = MasterAgent(ai_client=FakeLocalAI())
        result = master.run("Plan a project", agent="general")
        self.assertEqual(result["brain_mode"], "template_only")
        self.assertNotIn("ai_draft", result)
        self.assertFalse(result["executed"])

    def test_ai_mode_adds_local_draft_without_execution(self):
        master = MasterAgent(ai_client=FakeLocalAI())
        result = master.run("Plan a project", agent="general", use_ai=True)
        self.assertEqual(master.ai_client.last_max_tokens, 160)
        self.assertEqual(result["brain_mode"], "local_ai")
        self.assertEqual(result["ai_draft"], "Local draft for general: Plan a project")
        self.assertEqual(result["ai_quality_review"]["status"], "review_required")
        self.assertFalse(result["executed"])
        self.assertTrue(result["approval_required_for_external_actions"])
        self.assertIn("local device", result["capability_note"])

    def test_quality_review_flags_placeholders_and_fake_team(self):
        review = MasterAgent.review_draft(
            "The team of 3 will help. Audience: To be confirmed. TODO."
        )
        self.assertEqual(review["status"], "review_required")
        self.assertGreaterEqual(len(review["warnings"]), 2)
        self.assertIn("human review", review["scope"])

    def test_quality_review_does_not_claim_fact_checking(self):
        review = MasterAgent.review_draft("A complete draft with clear steps and useful details.")
        self.assertIn("human review", review["scope"])


if __name__ == "__main__":
    unittest.main()
