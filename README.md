# NOTHING GROW – Agentic Assistant

**Version:** 0.3.0  
**Goal:** A practical, local-first, ₹0 foundation for a multi-agent assistant.

## Current capabilities

- Master Agent routes tasks to Research, Coding, Content, Business or General planners.
- Routing is deterministic and transparent: it scores whole-word keyword matches.
- Each specialist returns a task-specific checklist rather than one generic plan.
- The package uses only the Python standard library.
- No API key, paid service, subscription or billing setup is required.

## Run on Android

1. Install Termux from its official F-Droid or GitHub distribution.
2. Open Termux and run:

```bash
pkg update
pkg install python git
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
python -m nothing_grow "Plan a beginner coding project"
```

No laptop is required. The project is lightweight, but Termux must be installed by the user.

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

## Important limitations

This is a deterministic planning prototype, not a fully autonomous AI system or an LLM. It does not perform live web research, generate media, execute submitted code, run continuously in the background, or control Android apps. It does not connect to free or paid external AI APIs.

## Safety and privacy

Agents only prepare plans. They do not access accounts, send messages, publish content, spend money, run shell commands or modify external services. Any future external action must be shown to the user and require explicit human approval. Never place passwords, API keys or access tokens in source files.
