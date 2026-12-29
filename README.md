# NOTHING GROW – Agentic AI Agency

**Version:** 0.2.0  
**Goal:** A practical, local-first foundation for a multi-agent assistant.

## Current capabilities

- Master agent routes a task to a specialist planner.
- Specialist roles: Research, Coding, Content, Business and General.
- Each agent returns a structured plan.
- The prototype does not publish, message people, access accounts, spend money or modify external services.
- Human approval is required before any future external action is added.

## Project structure

```text
nothing_grow/
  __init__.py
  __main__.py
  agents.py
  orchestrator.py
tests/
  test_agents.py
.github/
  workflows/
    tests.yml
```

## Run locally

Requires Python 3.11 or newer. No third-party packages are required.

```bash
python -m unittest discover -s tests -v
python -m nothing_grow "Plan a beginner coding project"
```

On Android, this can be tested in a Python environment such as Termux, if installed.

## Important limitations

This is a working software foundation, not a fully autonomous AI system. It currently uses deterministic keyword routing and does not connect to paid or free external AI APIs. It does not run continuously in the background. Those capabilities should only be added after their privacy, cost, reliability and permission requirements are verified.

## Safety design

External actions must remain disabled by default. Any future feature that sends a message, publishes content, changes a repository, or spends money must show the proposed action and wait for explicit human approval.
