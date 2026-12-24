"""Deterministic starter agents; no network or account actions are performed."""
from dataclasses import dataclass
from typing import Dict


@dataclass
class AgentResult:
    agent: str
    summary: str
    details: Dict[str, str]
    requires_approval: bool = False


class ResearchAgent:
    name = "research"

    def run(self, task: str) -> AgentResult:
        return AgentResult(self.name, f"Research plan for: {task}", {
            "question": task,
            "steps": "Define the question; identify primary sources; cross-check claims; record dates and citations.",
            "status": "Checklist created only; no live web search was performed."
        })


class CodingAgent:
    name = "coding"

    def run(self, task: str) -> AgentResult:
        return AgentResult(self.name, f"Coding work breakdown for: {task}", {
            "steps": "Reproduce the issue; inspect inputs and outputs; make the smallest change; run tests; review the diff.",
            "safety": "This starter does not execute submitted code or modify repository files."
        })


class ContentAgent:
    name = "content"

    def run(self, task: str) -> AgentResult:
        return AgentResult(self.name, f"Content brief for: {task}", {
            "hook": "Open with one surprising, accurate question or fact.",
            "body": "Explain one idea in three short beats using plain language.",
            "close": "End with a useful takeaway; verify factual claims before publishing.",
            "status": "Draft brief only; no video generated or published."
        })


class GeneralAgent:
    name = "general"

    def run(self, task: str) -> AgentResult:
        return AgentResult(self.name, f"Task clarified: {task}", {
            "next_step": "Break the task into small, testable steps and define a success condition."
        })
