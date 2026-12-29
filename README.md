# NOTHING GROW – Local Multi-Agent Assistant

**Version:** 0.5.0 (local AI integration foundation)  
**Goal:** A practical, local-first, ₹0 multi-agent assistant with an optional on-device language model.

## Included agents

The Master Agent routes tasks automatically or accepts a manually selected specialist:

- **Research Agent:** Structures research questions, evidence logs and summaries. It does not browse by itself.
- **Coding Agent:** Structures engineering work items. It does not execute submitted code or edit a repository.
- **Content Agent:** Creates editable content drafts and metadata.
- **Business Agent:** Creates lean business and validation plans. It does not contact customers or sell.
- **General Agent:** Creates structured action plans.
- **Master Agent:** Transparent keyword routing plus optional local model reasoning.

## Two operating modes

- **Template mode (default):** Works offline with deterministic structured drafts.
- **Local AI mode:** Sends the task to a model server listening only on the same device at `127.0.0.1:8080`. There is no cloud fallback. The client rejects non-loopback endpoints.

The AI draft is additional to the specialist template. It does not execute code, browse the web, contact people, publish content, spend money or control Android apps.

## Android / Termux: local model setup

This is an optional, experimental setup. Building llama.cpp on a phone can take time, storage and battery. Keep the phone cool and do not run other heavy apps during compilation. Start with the small Qwen3 0.6B Q4 model (roughly 430–500 MB); it is a lightweight capability test, not a powerful desktop-grade model. Actual speed and memory use depend on the phone.

1. Install build tools:

```bash
pkg update
pkg install git cmake clang make
```

2. Build llama.cpp for the phone:

```bash
cd ~
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF
cmake --build build --config Release -j2 --target llama-server
```

If compilation fails or Android closes Termux due to memory pressure, stop. Do not repeatedly retry with more parallel jobs.

3. Start a small local model server:

```bash
./build/bin/llama-server -hf ggml-org/Qwen3-0.6B-GGUF:Q4_0 --host 127.0.0.1 --port 8080 -c 2048 -t 4
```

The first run downloads the model from Hugging Face. It requires internet for this one-time model download; inference after the model is downloaded runs locally. The model is based on Qwen3-0.6B and its published model card identifies the Apache-2.0 license. Check the model card and repository terms before redistributing model files.

4. Open a second Termux session, enter the project folder, and run:

```bash
python -m nothing_grow --ai --agent general "Create a daily execution plan for my AI agency"
```

Keep the server session open while using `--ai`. If it is not running, the command reports a local connection error. It never switches to a hosted API.

## Project setup and tests

```bash
pkg install python git
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
python -m nothing_grow --list-agents
```

## Commands

```bash
python -m nothing_grow "Plan a coding project"
python -m nothing_grow --agent research "Research renewable energy"
python -m nothing_grow --agent coding "Debug my Python project"
python -m nothing_grow --agent content "Make a short video about AI"
python -m nothing_grow --agent business "Plan a small local service"
python -m nothing_grow --agent general "Organize my study tasks"
python -m nothing_grow --ai --agent general "Plan my week"
```

## Privacy and safety

- Core project code uses only the Python standard library.
- No API keys, paid services, subscriptions, trial credits or billing are required.
- Local AI mode permits only a loopback HTTP endpoint. No remote endpoint or cloud fallback is accepted.
- No accounts are accessed; no messages are sent; no content is published; no money is spent; no shell commands are run by agents.
- AI output can be wrong. Review facts, code and recommendations before relying on them.
- Any future external action must be separately implemented behind explicit human approval.

## Honest limitations

The 0.6B model is intentionally small for a memory-constrained phone and may give shallow, incorrect or incomplete answers. Local inference is not guaranteed to be fast or stable on every Android device. The first model download uses internet and requires several hundred MB of free storage, in addition to space for llama.cpp build files. This version adds a local inference connection; it does not create five separate models or make agents fully autonomous. Live web research, code execution, publishing, background operation and Android app control are not included.
