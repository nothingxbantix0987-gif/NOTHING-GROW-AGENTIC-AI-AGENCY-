"""Deterministic specialist agents. They plan; they do not execute external actions."""
from dataclasses import dataclass


@dataclass
class Agent:
    name: str
    specialty: str

    def run(self, task: str) -> dict:
        task = task.strip()
        if not task:
            raise ValueError("Task cannot be empty.")
        return {
            "agent": self.name,
            "specialty": self.specialty,
            "task": task,
            "plan": [
                "Clarify the desired outcome and constraints.",
                "Break the task into small, verifiable steps.",
                "Prepare a result and identify assumptions.",
                "Request human review before any external action.",
            ],
            "executed": False,
        }


class ResearchAgent(Agent):
    def __init__(self):
        super().__init__("Research Agent", "research and evidence gathering")


class CodingAgent(Agent):
    def __init__(self):
        super().__init__("Coding Agent", "software design, code and testing")


class ContentAgent(Agent):
    def __init__(self):
        super().__init__("Content Agent", "educational and marketing content")


class BusinessAgent(Agent):
    def __init__(self):
        super().__init__("Business Agent", "business planning and operations")


class GeneralAgent(Agent):
    def __init__(self):
        super().__init__("General Agent", "general task planning")
