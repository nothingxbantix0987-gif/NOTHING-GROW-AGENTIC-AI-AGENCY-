import unittest
from unittest.mock import patch

from demon.dashboard import DemonController
from nothing_grow.brain import LocalAIError


class FakeMaster:
    def choose_agent(self, task):
        return "coding"

    def run(self, task, agent=None, use_ai=False):
        return {
            "selected_agent": agent,
            "ai_draft": "A concise draft for review." if use_ai else None,
            "deliverable": {"type": "engineering_work_item"},
            "executed": False,
        }


class ImmediateThread:
    def __init__(self, target, args=(), daemon=None):
        self.target = target
        self.args = args

    def start(self):
        self.target(*self.args)


class FailingMaster(FakeMaster):
    def run(self, task, agent=None, use_ai=False):
        raise LocalAIError("Local model unavailable for test.")


class DashboardControllerTests(unittest.TestCase):
    def test_task_runs_and_records_all_activity_stages(self):
        controller = DemonController(master=FakeMaster())
        with patch("demon.dashboard.threading.Thread", ImmediateThread):
            accepted = controller.submit("Create a Python test plan", use_ai=True)

        state = controller.snapshot()
        self.assertEqual(accepted["status"], "running")
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["job_id"], 1)
        self.assertEqual(state["agent"], "coding")
        self.assertEqual(state["result"]["ai_draft"], "A concise draft for review.")
        self.assertFalse(state["result"]["executed"])
        self.assertEqual(
            [event["name"] for event in state["events"]],
            ["accepted", "routing", "working", "local_model", "review", "completed"],
        )

    def test_template_task_completes_without_local_model_event(self):
        controller = DemonController(master=FakeMaster())
        with patch("demon.dashboard.threading.Thread", ImmediateThread):
            controller.submit("Create a Python test plan", use_ai=False)

        state = controller.snapshot()
        self.assertEqual(state["status"], "completed")
        self.assertNotIn("local_model", [event["name"] for event in state["events"]])

    def test_local_model_failure_is_visible_in_status_and_events(self):
        controller = DemonController(master=FailingMaster())
        with patch("demon.dashboard.threading.Thread", ImmediateThread):
            controller.submit("Create a Python test plan", use_ai=True)

        state = controller.snapshot()
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["error"], "Local model unavailable for test.")
        self.assertEqual(state["events"][-1]["name"], "failed")

    def test_empty_task_is_rejected(self):
        controller = DemonController(master=FakeMaster())
        with self.assertRaises(ValueError):
            controller.submit("   ")

    def test_snapshot_is_a_copy(self):
        controller = DemonController(master=FakeMaster())
        snapshot = controller.snapshot()
        snapshot["status"] = "tampered"
        self.assertEqual(controller.snapshot()["status"], "idle")


if __name__ == "__main__":
    unittest.main()
