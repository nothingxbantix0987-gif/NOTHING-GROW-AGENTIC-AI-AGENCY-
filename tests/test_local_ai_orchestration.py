import unittest

from nothing_grow.orchestrator import MasterAgent


class FakeLocalAI:
    def generate(self, task, agent="general", model="local-model"):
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
        self.assertEqual(result["brain_mode"], "local_ai")
        self.assertEqual(result["ai_draft"], "Local draft for general: Plan a project")
        self.assertFalse(result["executed"])
        self.assertTrue(result["approval_required_for_external_actions"])
        self.assertIn("local device", result["capability_note"])


if __name__ == "__main__":
    unittest.main()
