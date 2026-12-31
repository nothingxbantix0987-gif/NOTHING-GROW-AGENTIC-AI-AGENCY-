import unittest
from nothing_grow.orchestrator import MasterAgent

class FakeWorkflowAI:
    def __init__(self): self.calls=[]
    def generate(self,task,agent="general",model="local-model"):
        self.calls.append((task,agent))
        if "Review the specialist draft" in task:
            return "Revised draft with clear steps, assumptions and limitations for human review."
        if "step-by-step plan" in task:
            return "1. Define goal. 2. Identify missing evidence. 3. Prepare draft."
        return "Specialist draft: create a concise plan, state assumptions and list verification steps."

class WorkflowTests(unittest.TestCase):
    def test_workflow_runs_three_stages_in_order(self):
        ai=FakeWorkflowAI()
        result=MasterAgent(ai_client=ai).run_workflow("Create a coding test strategy",use_ai=True)
        self.assertEqual([x["stage"] for x in result["stages"]],["plan","specialist_draft","review_and_revision"])
        self.assertEqual(result["selected_agent"],"coding")
        self.assertEqual(len(ai.calls),3)
        self.assertFalse(result["executed"])
        self.assertTrue(result["approval_required_for_external_actions"])
    def test_template_workflow_does_not_call_ai(self):
        ai=FakeWorkflowAI()
        result=MasterAgent(ai_client=ai).run_workflow("Plan a project")
        self.assertEqual(result["brain_mode"],"template_only")
        self.assertEqual(len(result["stages"]),3)
        self.assertEqual(ai.calls,[])
        self.assertFalse(result["executed"])
    def test_workflow_rejects_empty_task(self):
        with self.assertRaises(ValueError): MasterAgent(ai_client=FakeWorkflowAI()).run_workflow(" ")
    def test_workflow_rejects_unknown_agent(self):
        with self.assertRaises(ValueError): MasterAgent(ai_client=FakeWorkflowAI()).run_workflow("Plan",agent="unknown")

if __name__=="__main__": unittest.main()
