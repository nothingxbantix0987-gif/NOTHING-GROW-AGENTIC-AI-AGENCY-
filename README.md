# NOTHING GROW – Local Multi-Agent Assistant

**Version:** 0.4.0  
**Goal:** A practical, local-first, ₹0 multi-agent planning and drafting foundation.

## Included agents

The Master Agent can automatically route tasks or you can select a specialist manually:

- **Research Agent:** Creates a research brief with questions, source log and evidence-summary sections. It does not fetch live sources.
- **Coding Agent:** Creates an engineering work item with reproduction, root-cause, fix, test and review sections. It does not execute submitted code or edit a repository.
- **Content Agent:** Creates an editable content outline and first-draft script, plus metadata placeholders. It does not generate media or publish.
- **Business Agent:** Creates a lean business brief covering customer problem, target customer, offer, validation, delivery, costs and risks. It does not contact customers or sell.
- **General Agent:** Creates a structured action brief for tasks outside the specialist categories.
- **Master Agent:** Routes by transparent whole-word keyword scoring, or accepts manual agent selection.

## Android / Termux setup

```bash
pkg update
pkg install python git
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
```

## Run the Master Agent

```bash
python -m nothing_grow "Plan a coding project"
```

## Test specialists one by one

```bash
python -m nothing_grow --list-agents
python -m nothing_grow --agent research "Research renewable energy"
python -m nothing_grow --agent coding "Debug my Python project"
python -m nothing_grow --agent content "Make a short video about AI"
python -m nothing_grow --agent business "Plan a small local service"
python -m nothing_grow --agent general "Organize my study tasks"
```

## ₹0 and privacy design

- Uses only the Python standard library.
- No API keys, paid services, subscriptions, trial credits or billing setup.
- No network access is performed by the agent code.
- No accounts are accessed; no messages are sent; no content is published; no money is spent; no shell commands are run by agents.
- Plans and drafts are returned for human review. Any future external action must be separately implemented behind explicit approval.

## Important limitations

This release is a deterministic local planner and drafting prototype, **not an LLM-powered autonomous agent system**. Its research output is a brief template, not verified live research. Coding output is a work-item template, not code execution or automatic fixes. Content and business outputs are editable starting drafts, not finished/published deliverables. The system does not run continuously in the background or control Android apps.
