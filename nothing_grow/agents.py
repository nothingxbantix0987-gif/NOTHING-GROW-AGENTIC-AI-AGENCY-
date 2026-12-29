"""Deterministic specialist planners; no network or external actions are performed."""
from dataclasses import dataclass

from .deliverables import build_deliverable


@dataclass
class Agent:
    name: str
    specialty: str
    steps: tuple[str, ...]

    def run(self, task: str) -> dict:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")
        return {
            "agent": self.name,
            "specialty": self.specialty,
            "task": task.strip(),
            "plan": list(self.steps),
            "executed": False,
            "approval_required_for_external_actions": True,
            "deliverable": build_deliverable(self.name, task.strip()),
            "capability_note": "Local deterministic draft; no live AI model or external service is used.",
        }


class ResearchAgent(Agent):
    def __init__(self):
        super().__init__("Research Agent", "research and evidence gathering", (
            "Turn the request into 2–4 answerable research questions.",
            "Prioritize primary and authoritative sources; record publication dates.",
            "Cross-check important claims against independent sources.",
            "Separate verified facts, uncertainty and opinion.",
            "Deliver a concise evidence summary with source links.",
        ))


class CodingAgent(Agent):
    def __init__(self):
        super().__init__("Coding Agent", "software design, code and testing", (
            "Reproduce the issue and record the expected behaviour.",
            "Inspect the smallest relevant files and identify the root cause.",
            "Propose the smallest maintainable change; avoid unnecessary dependencies.",
            "Add or update tests for normal, edge and invalid inputs.",
            "Run tests and review the diff before proposing a merge.",
        ))


class ContentAgent(Agent):
    def __init__(self):
        super().__init__("Content Agent", "educational and marketing content", (
            "Define the audience, platform, language and one clear takeaway.",
            "Create a strong opening hook without misleading claims.",
            "Build a short, coherent script with a beginning, explanation and close.",
            "Check facts, attribution, permissions and platform format.",
            "Prepare title, description and captions for human review.",
        ))


class BusinessAgent(Agent):
    def __init__(self):
        super().__init__("Business Agent", "business planning and operations", (
            "Define the customer problem and the measurable outcome.",
            "Identify the target customer and validate demand with low-cost research.",
            "Design a small service or offer with clear scope and delivery limits.",
            "Estimate time, costs and risks before setting a price.",
            "Prepare a reviewable action plan; do not contact prospects automatically.",
        ))


class GeneralAgent(Agent):
    def __init__(self):
        super().__init__("General Agent", "general task planning", (
            "Restate the desired outcome and constraints.",
            "Break the task into small, verifiable steps.",
            "Identify dependencies, assumptions and likely failure points.",
            "Define what a successful result looks like.",
            "Summarize the next action and what needs human review.",
        ))
