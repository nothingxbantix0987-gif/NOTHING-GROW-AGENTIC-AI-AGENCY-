# NOTHING GROW – DEMON Local Command Centre

**Version:** 0.8.0 (DEMON dashboard prototype)  
**Goal:** Android/Termux-first, local-first, ₹0 multi-agent assistant with an optional on-device language model.

## DEMON v0.8 dashboard prototype

DEMON adds a loopback-only browser dashboard that can:
- accept a text task from the phone browser;
- route it to one of the five existing specialist roles;
- show timestamped activity events and the selected agent;
- display the completed draft and deterministic quality-check result;
- optionally read the result aloud using the Android browser's installed text-to-speech voice;
- use template mode by default for fast results, or one local AI request for a slower on-device draft.

Start the dashboard from the repository root in Termux:

```bash
python -m demon.dashboard
```

Open this address in the browser on the same phone:

```text
http://127.0.0.1:8765
```

Keep the Termux dashboard session running. Press CTRL+C in that session to stop it. The dashboard binds only to 127.0.0.1 and is not exposed to the local Wi-Fi network.

### One-button Android voice assistant

The Command Centre has a **START DEMON** toggle. It uses Termux:API from the Python dashboard:
- `termux-speech-to-text` opens Android speech recognition and returns the transcript;
- the transcript is sent to the existing `/api/chat` path and local Qwen model;
- `termux-tts-speak` speaks the answer through the Android system TTS engine;
- the loop returns to listening for the next turn until **STOP DEMON** is pressed.

One-time setup on the phone:
1. Install the Termux:API Android add-on from the same distribution source/signing family as the installed Termux app. The official project documents the add-on and its signing requirement: https://github.com/termux/termux-api/
2. In Termux, run `pkg install termux-api`.
3. Grant microphone permission when Android asks. Keep the dashboard session running in Termux and keep the browser page open.
4. Refresh the dashboard and tap **START DEMON**. Tap **STOP DEMON** to stop the voice loop.

This is a free Android system integration, not a paid API. Speech recognition is supplied by the Android recognition service and may need internet or may use the device's configured provider; it is not guaranteed to be offline. TTS uses the device's selected engine and installed voice. The pitch setting can lower the tone, but it cannot guarantee a male voice. The speech-recognition prompt may appear for each turn. This is not a background always-on wake-word service, and it may stop if Android suspends Termux or the browser.
The dashboard uses the existing `MasterAgent.run()` path, which makes one local-model request when the "Use local Qwen brain" option is enabled. It does not run the three-request v0.7 workflow by default. Quick mode also uses a shorter system prompt and role-specific output caps (Research 160, Coding 320, Content 192, Business 192, General 160 tokens) to reduce generation time and avoid long rambling drafts. Template mode remains the fastest option. These caps reduce output length, not the model's underlying tokens-per-second; a 0.6B model on a phone cannot guarantee every complex task in a few seconds.

## Agents and workflow

Five specialist roles: Research, Coding, Content, Business and General. The Master Agent can route tasks automatically or accept a selected specialist.

The v0.7 workflow API still supports three sequential stages:
1. **Plan:** General role creates a short plan and identifies assumptions or missing evidence.
2. **Specialist draft:** selected specialist prepares the task-specific draft.
3. **Review and revision:** General role critiques the draft for unsupported claims, gaps, contradictions and uncertainty, then attempts a concise revision.

With local AI enabled, each stage makes a separate request to the same on-device model. This is sequential role prompting, not independent agents or independent model consensus. The small model can miss errors or introduce new ones. Review is not factual verification.

## Capabilities and limitations

- Research structures evidence questions and verification plans; it does not browse or fetch live sources.
- Coding drafts code and test strategies; it does not execute code or edit repositories.
- Content creates original drafts and metadata.
- Business creates lean offers and validation plans; it does not contact customers.
- General plans and reviews drafts.
- The dashboard displays task status and events, but the event log is not a hidden chain-of-thought or proof of real-world actions.
- The dashboard does not control Android apps, read notifications, access messages, or tap/type on the phone.
- Voice input is browser SpeechRecognition, not an offline speech model. Chrome may use a network speech service, so internet may be required and audio may be processed by the browser provider.
- Wake mode is best-effort only while the dashboard page stays open and active. Android may pause microphone recognition when the page is backgrounded, the screen locks, or battery restrictions apply. It is not a native always-on wake-word service.
- Microphone permission is requested by the browser. Voice input only fills/submits a task to the existing agent workflow; it does not execute Android actions, open apps, send messages, spend money, or change device settings.
- The read-aloud button uses browser text-to-speech when available.

## Local AI mode

The Termux setup uses llama.cpp and a Qwen3 0.6B Q4_0 GGUF model. Keep the server running in one Termux session. Qwen thinking is disabled in chat requests to avoid spending generation tokens on hidden reasoning:

```bash
llama-server -m ~/models/qwen3-0.6b-q4_0.gguf --host 127.0.0.1 --port 8080 -c 2048 -t 4
```

The dashboard can run in another Termux session. Template mode works without the model server; the local Qwen option requires it.

## Setup and tests

```bash
pkg install python git termux-api
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
python -m nothing_grow --list-agents
python -m demon.check_agents
# Optional second live pass across all five specialists:
python -m demon.check_agents --repeat 2
python -m demon.dashboard
```

## Next Android integration stages

1. Replace browser speech recognition with a verified offline speech engine and a wake-word detector running only as a visible Android foreground service with an ongoing microphone notification.
2. Build a native Android companion layer for explicitly granted app/navigation actions.
3. Add a narrow allowlist of low-risk actions and a visible approval screen for sensitive actions.
4. Add screen interaction only through user-granted Android accessibility permission, with clear status and a stop control.

A browser page cannot reliably provide an always-on wake word after it is backgrounded. Android background microphone limits, battery use, model size and device compatibility must be tested on the actual phone. Offline wake-word and speech recognition models must be verified before claiming they work.

## Privacy and approval

- Core code uses only the Python standard library.
- No paid APIs, subscriptions, trial credits or billing are required.
- Local AI endpoint must use loopback (127.0.0.1 / localhost).
- The dashboard binds only to loopback.
- No messages, publishing, spending, external account changes or code execution are performed.
- Future Android actions must use explicit Android permissions and an approval gate for sensitive operations.
- Do not grant accessibility or microphone permissions to unreviewed code.

## Honest limitations

The 0.6B model may produce shallow, incorrect or incomplete output. Three sequential prompts increase latency and do not guarantee better answers. Live web research, source retrieval, factual verification, code execution, publishing, background operation, wake-word listening and Android app control are not implemented in this prototype. All results require human review.
