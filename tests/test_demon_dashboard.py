import time
import unittest
from demon.dashboard import DemonController


class FakeMaster:
    def choose_agent(self, task):
        return "coding"

    def run(self, task, agent=None, use_ai=False):
        return {
            "selected_agent": agent,
            "brain_mode": "local_ai" if use_ai else "template_only",
            "deliverable": "A concise test plan for the supplied task.",
            "safety_note": "No external actions were performed.",
        }


class DemonControllerTests(unittest.TestCase):
    def wait_for(self, controller):
        for _ in range(100):
            state = controller.snapshot()
            if state["status"] != "running":
                return state
            time.sleep(0.01)
        self.fail("DEMON job did not finish in time")

    def test_task_runs_and_emits_visible_events(self):
        controller = DemonController(master=FakeMaster())
        submitted = controller.submit("Create a Python test plan")
        self.assertEqual(submitted["status"], "running")
        state = self.wait_for(controller)
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["agent"], "coding")
        names = [event["name"] for event in state["events"]]
        self.assertIn("routing", names)
        self.assertIn("working", names)
        self.assertIn("completed", names)

    def test_empty_task_is_rejected(self):
        controller = DemonController(master=FakeMaster())
        with self.assertRaises(ValueError):
            controller.submit("  ")

    def test_second_task_is_rejected_while_busy(self):
        class SlowMaster(FakeMaster):
            def run(self, task, agent=None, use_ai=False):
                time.sleep(0.1)
                return super().run(task, agent, use_ai)
        controller = DemonController(master=SlowMaster())
        controller.submit("first task")
        with self.assertRaises(RuntimeError):
            controller.submit("second task")


if __name__ == "__main__":
    unittest.main()
