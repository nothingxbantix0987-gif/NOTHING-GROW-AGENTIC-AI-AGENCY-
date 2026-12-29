# NOTHING GROW – Local Multi-Agent Assistant

**Version:** 0.6.0 (specialist prompting and draft-quality checks)  
**Goal:** A practical, local-first, ₹0 multi-agent assistant with an optional on-device language model.

## Included agents

The Master Agent routes tasks automatically or accepts a manually selected specialist:

- **Research Agent:** Structures research questions, evidence logs and summaries. It does not browse by itself and must label unverified claims.
- **Coding Agent:** Structures engineering work items. It does not execute submitted code or edit a repository.
- **Content Agent:** Creates editable content drafts and metadata.
- **Business Agent:** Creates lean business and validation plans. It does not contact customers or sell.
- **General Agent:** Creates structured action plans.
- **Master Agent:** Transparent keyword routing plus optional local model reasoning and deterministic draft checks.

## Version 0.6 improvements

- Each specialist now receives a distinct role instruction rather than the same generic prompt.
- Global instructions explicitly prohibit invented sources, fake teams, fictional clients, fabricated results and claims of tool use.
- The model is asked to prefer complete concise answers over long answers likely to be truncated.
- The client flags responses that hit the model output limit.
- The Master Agent scans for short drafts, unresolved placeholders, unsupported research claims and ungrounded team assumptions.
- These checks are text heuristics, not factual verification or a substitute for human review.

## Two operating modes

- **Template mode (default):** Works offline with deterministic structured drafts.
- **Local AI mode:** Sends the task to a model server listening only on the same device at `127.0.0.1:8080`. There is no cloud fallback. The client rejects non-loopback endpoints.

The AI draft is additional to the specialist template. It does not execute code, browse the web, contact people, publish content, spend money or control Android apps.

## Android / Termux: local model setup

The current phone setup uses the Termux `llama-cpp` package and a Qwen3 0.6B Q4_0 GGUF model. Keep the server running in one Termux session:

```bash
llama-server -m ~/models/qwen3-0.6b-q4_0.gguf --host 127.0.0.1 --port 8080 -c 2048 -t 4
```

Open a second Termux session, enter the project folder, and run:

```bash
python -m nothing_grow --ai --agent general "Create a practical plan"
```

If the server is not running, the command reports a local connection error. It never switches to a hosted API.

## Project setup and tests

```bash
pkg install python git
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
python -m nothing_grow --list-agents
```

## Privacy and safety

- Core project code uses only the Python standard library.
- No API keys, paid services, subscriptions, trial credits or billing are required.
- Local AI mode permits only a loopback HTTP endpoint. No remote endpoint or cloud fallback is accepted.
- No accounts are accessed; no messages are sent; no content is published; no money is spent; no shell commands are run by agents.
- AI output can be wrong. Review facts, code and recommendations before relying on them.
- Any future external action must be separately implemented behind explicit human approval.

## Honest limitations

The 0.6B model is intentionally small for a memory-constrained phone and may give shallow, incorrect or incomplete answers. The new specialist prompts improve task focus but cannot turn a small model into a frontier-scale model. Deterministic checks catch only simple text-quality warning signs; they do not verify truth, reasoning, code correctness or research. Live web research, code execution, publishing, background operation and Android app control are not included. This version still uses one shared local model for all five agents.
