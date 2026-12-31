"""Loopback-only DEMON dashboard with visible agent activity.

This prototype supports text tasks and optional one-call local AI drafts.
It does not control Android or implement always-on wake-word listening.
"""
import json
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from nothing_grow.brain import LocalAIError
from nothing_grow.orchestrator import MasterAgent


class DemonController:
    def __init__(self, master=None):
        self.master = master or MasterAgent()
        self._lock = threading.Lock()
        self._state = {
            "status": "idle", "job_id": None, "task": "", "agent": None,
            "events": [], "result": None, "error": None,
        }
        self._next_id = 1
        self._chat_history = []
        self._voice_stop = threading.Event()
        self._voice_thread = None
        self._voice_process = None
        self._voice_state = {"active": False, "status": "off", "transcript": "", "reply": "", "error": None}

    def _event(self, name, message, agent=None):
        with self._lock:
            self._state["events"].append({
                "time": time.strftime("%H:%M:%S"), "name": name,
                "message": message, "agent": agent,
            })

    def submit(self, task, use_ai=False, agent=None):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")
        task = task.strip()
        with self._lock:
            if self._state["status"] == "running":
                raise RuntimeError("DEMON is already working on a task.")
            job_id = self._next_id
            self._next_id += 1
            self._state = {
                "status": "running", "job_id": job_id, "task": task,
                "agent": agent, "events": [], "result": None, "error": None,
            }
        self._event("accepted", "Task accepted by DEMON.")
        worker = threading.Thread(
            target=self._run_job, args=(task, bool(use_ai), agent), daemon=True
        )
        worker.start()
        return {"job_id": job_id, "status": "running"}

    def _run_job(self, task, use_ai, requested_agent):
        try:
            selected = requested_agent or self.master.choose_agent(task)
            with self._lock:
                self._state["agent"] = selected
            self._event("routing", "Master selected the specialist agent.", selected)
            self._event("working", "Specialist is preparing a draft.", selected)
            if use_ai:
                self._event(
                    "local_model",
                    "Quick mode: one specialist request with a capped output budget. Waiting for the phone model.",
                    selected,
                )
            result = self.master.run(task, agent=selected, use_ai=use_ai)
            self._event("review", "Running deterministic draft-quality checks.", "general")
            with self._lock:
                self._state["result"] = result
                self._state["status"] = "completed"
            self._event("completed", "Draft is ready. Human review is still required.", selected)
        except (ValueError, RuntimeError, LocalAIError) as exc:
            with self._lock:
                self._state["error"] = str(exc)
                self._state["status"] = "failed"
            self._event("failed", str(exc))
        except Exception as exc:
            with self._lock:
                self._state["error"] = "Unexpected internal error: " + str(exc)
                self._state["status"] = "failed"
            self._event("failed", "Unexpected internal error. Check the Termux output.")

    def chat(self, message):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")
        message = message.strip()[:3000]
        with self._lock:
            history = list(self._chat_history[-10:])
        transcript = "\n".join(
            ("User: " if role == "user" else "DEMON: ") + content
            for role, content in history
        )
        prompt = (
            "Continue this natural conversation as DEMON. Reply in the same language "
            "as the latest user message. Be concise, conversational and useful. "
            "Use the recent conversation for context. Do not claim to perform actions.\n\n"
            + (transcript + "\n" if transcript else "")
            + "User: " + message + "\nDEMON:"
        )
        answer = self.master.ai_client.generate(prompt, agent="general", max_tokens=320)
        with self._lock:
            self._chat_history.extend([("user", message), ("assistant", answer)])
            self._chat_history = self._chat_history[-20:]
        return {"reply": answer, "turns_kept": len(self._chat_history) // 2}

    def speak_test(self):
        command = shutil.which("termux-tts-speak")
        if not command:
            raise RuntimeError("Termux:API is not ready. Install the Termux:API Android add-on, then run: pkg install termux-api")
        result = subprocess.run(
            [command, "-s", "MUSIC", "-p", "0.82", "-r", "0.92",
             "Namaste. Main DEMON hoon. Meri awaaz ka test chal raha hai."],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout or "Android TTS failed.").strip())
        return {"status": "speaking"}

    def voice_snapshot(self):
        with self._lock:
            return dict(self._voice_state)

    def start_voice(self):
        missing = [name for name in ("termux-speech-to-text", "termux-tts-speak") if not shutil.which(name)]
        if missing:
            raise RuntimeError("Termux:API is not ready. Install the Termux:API Android add-on, then run: pkg install termux-api")
        with self._lock:
            if self._voice_state["active"]:
                return {"status": "already_running"}
            self._voice_stop.clear()
            self._voice_state = {"active": True, "status": "starting", "transcript": "", "reply": "", "error": None}
            self._voice_thread = threading.Thread(target=self._voice_loop, daemon=True)
            self._voice_thread.start()
        return {"status": "starting"}

    def stop_voice(self):
        self._voice_stop.set()
        with self._lock:
            process = self._voice_process
            if self._voice_state["active"]:
                self._voice_state["status"] = "stopping"
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
        return {"status": "stopping"}

    def _voice_loop(self):
        command = shutil.which("termux-speech-to-text")
        tts = shutil.which("termux-tts-speak")
        empty_count = 0
        try:
            while not self._voice_stop.is_set():
                with self._lock:
                    self._voice_state["status"] = "listening"
                process = subprocess.Popen(
                    [command], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
                )
                with self._lock:
                    self._voice_process = process
                while process.poll() is None and not self._voice_stop.wait(0.2):
                    pass
                if self._voice_stop.is_set() and process.poll() is None:
                    process.terminate()
                try:
                    stdout, stderr = process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    stdout, stderr = process.communicate()
                with self._lock:
                    self._voice_process = None
                if self._voice_stop.is_set():
                    break
                if process.returncode:
                    raise RuntimeError((stderr or stdout or "Android speech recognition failed.").strip())
                transcript = (stdout or "").strip().splitlines()
                transcript = transcript[-1].strip() if transcript else ""
                if not transcript:
                    empty_count += 1
                    if empty_count >= 2:
                        raise RuntimeError("No speech captured. Start DEMON again and speak when Android opens the microphone prompt.")
                    with self._lock:
                        self._voice_state["status"] = "No speech captured. Listening again…"
                    continue
                empty_count = 0
                with self._lock:
                    self._voice_state["transcript"] = transcript
                    self._voice_state["status"] = "thinking"
                result = self.chat(transcript)
                reply = str(result.get("reply", "")).strip()
                with self._lock:
                    self._voice_state["reply"] = reply
                    self._voice_state["status"] = "speaking"
                spoken = subprocess.run(
                    [tts, "-s", "MUSIC", "-p", "0.82", "-r", "0.92", reply[:1400]],
                    capture_output=True, text=True, timeout=120,
                )
                if spoken.returncode:
                    raise RuntimeError((spoken.stderr or spoken.stdout or "Android TTS failed.").strip())
        except subprocess.TimeoutExpired:
            with self._lock:
                self._voice_state["error"] = "Voice service timed out. Check the Android speech/TTS service."
        except Exception as exc:
            with self._lock:
                self._voice_state["error"] = str(exc)
        finally:
            with self._lock:
                self._voice_process = None
                self._voice_state["active"] = False
                self._voice_state["status"] = "stopped" if self._voice_stop.is_set() else (
                    "error" if self._voice_state["error"] else "idle"
                )

    def snapshot(self):
        with self._lock:
            return json.loads(json.dumps(self._state))


HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DEMON Command Centre</title><style>
:root{color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;background:#03050d;color:#f4f8ff;--cyan:#54e8ff;--blue:#6b8cff;--violet:#a56bff;--muted:#91a0bd;--line:rgba(124,160,255,.18);--glass:rgba(13,19,39,.78)}
*{box-sizing:border-box}
html{min-height:100%;background:#050711}
body{position:relative;isolation:isolate;margin:0;padding:24px 18px 42px;max-width:1040px;margin-inline:auto;min-height:100vh;background:radial-gradient(ellipse at 50% -18%,rgba(83,103,255,.38),transparent 48%),radial-gradient(ellipse at 100% 42%,rgba(149,65,255,.22),transparent 38%),radial-gradient(ellipse at 0% 78%,rgba(39,213,255,.08),transparent 34%),#050711}
body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:.34;background-image:linear-gradient(rgba(115,145,255,.09) 1px,transparent 1px),linear-gradient(90deg,rgba(115,145,255,.09) 1px,transparent 1px);background-size:34px 34px;mask-image:linear-gradient(to bottom,black,transparent 92%)}
body:after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient(115deg,transparent 0 48%,rgba(73,115,255,.035) 49%,transparent 50% 100%);background-size:9px 9px;opacity:.25}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 4px 22px;border-bottom:1px solid var(--line)}
.brand{font-size:clamp(27px,6vw,40px);font-weight:900;letter-spacing:.22em;color:#f3f7ff;text-shadow:0 0 18px #6b8cffaa,0 0 38px #6b8cff55}
.pill{border:1px solid rgba(84,232,255,.35);color:var(--cyan);background:rgba(31,190,220,.08);border-radius:30px;padding:7px 12px;font-size:10px;font-weight:800;letter-spacing:.15em;box-shadow:inset 0 0 16px rgba(84,232,255,.06),0 0 18px rgba(84,232,255,.06)}
.panel{position:relative;overflow:hidden;background:linear-gradient(145deg,rgba(22,34,72,.88),rgba(7,12,29,.91));border:1px solid rgba(105,166,255,.32);border-radius:20px;padding:20px;margin:16px 0;box-shadow:0 0 0 1px rgba(84,232,255,.06),0 0 26px rgba(62,119,255,.14),0 18px 55px rgba(0,0,0,.42),inset 0 1px rgba(255,255,255,.09);backdrop-filter:blur(16px)}
.panel:before{content:"";position:absolute;left:0;top:0;width:100%;height:2px;background:linear-gradient(90deg,transparent,var(--cyan),#fff,var(--violet),transparent);opacity:.95;box-shadow:0 0 14px var(--cyan)}
.panel h2,.panel h3{letter-spacing:.035em;color:#f2f6ff}
.panel h3{font-size:16px;margin:0 0 14px}
.panel[style*="text-align:center"]{text-align:center}
.panel:first-of-type{background:radial-gradient(ellipse at 50% 0%,rgba(76,112,255,.16),transparent 65%),linear-gradient(145deg,rgba(17,25,51,.94),rgba(8,13,28,.95))}
.orb{position:relative;width:132px;height:132px;border-radius:50%;margin:18px auto 20px;background:radial-gradient(circle at 36% 30%,#d9fbff 0 3%,#77eaff 7%,#5b7dff 28%,#312b78 58%,#10162e 72%);display:grid;place-items:center;font-size:38px;color:white;box-shadow:0 0 18px rgba(84,232,255,.8),0 0 42px rgba(84,232,255,.65),0 0 95px rgba(101,105,255,.58),0 0 150px rgba(165,107,255,.28),inset 0 0 32px rgba(255,255,255,.32);animation:orbPulse 2.8s ease-in-out infinite}
.orb:before,.orb:after{content:"";position:absolute;inset:-10px;border:1px solid rgba(84,232,255,.72);border-radius:50%;transform:rotateX(68deg) rotateZ(-18deg);box-shadow:0 0 18px rgba(84,232,255,.16)}
.orb:after{inset:-18px;border-color:rgba(165,107,255,.65);transform:rotateX(68deg) rotateZ(42deg)}
@keyframes orbPulse{0%,100%{filter:brightness(.95);transform:scale(1)}50%{filter:brightness(1.2);transform:scale(1.035)}}
.muted{color:var(--muted);font-size:13px;line-height:1.55}
.status{display:inline-block;font-weight:800;color:var(--cyan);font-size:12px;letter-spacing:.12em;text-transform:uppercase;padding:8px 14px;border:1px solid rgba(84,232,255,.22);border-radius:99px;background:rgba(84,232,255,.07)}
textarea{display:block;width:100%;min-height:105px;resize:vertical;background:rgba(4,9,22,.86);color:#f3f7ff;border:1px solid rgba(121,151,222,.25);border-radius:14px;padding:14px;font:inherit;outline:none;box-shadow:inset 0 2px 12px rgba(0,0,0,.22);transition:border-color .2s,box-shadow .2s}
textarea:focus{border-color:rgba(84,232,255,.72);box-shadow:0 0 0 3px rgba(84,232,255,.09),0 0 24px rgba(84,232,255,.08)}
textarea::placeholder{color:#657492}
button{position:relative;border:1px solid rgba(143,166,255,.34);border-radius:12px;padding:11px 16px;background:linear-gradient(135deg,#526ff0,#7751d7);color:#fff;font-weight:750;letter-spacing:.015em;margin:6px 6px 0 0;box-shadow:0 0 14px rgba(84,232,255,.12),0 7px 20px rgba(67,85,220,.32),inset 0 1px rgba(255,255,255,.2);transition:transform .18s,filter .18s,box-shadow .18s}
button:active{transform:scale(.97);filter:brightness(1.12)}
button:hover{filter:brightness(1.12);box-shadow:0 9px 27px rgba(82,111,240,.34)}
button:disabled{opacity:.4;filter:grayscale(.6);box-shadow:none}
#voiceTestTop{background:linear-gradient(100deg,#087f9e,#405ee9 55%,#8549d6);border-color:rgba(84,232,255,.6);box-shadow:0 0 18px rgba(84,232,255,.45),0 0 42px rgba(84,232,255,.22),0 10px 28px rgba(76,91,226,.4);letter-spacing:.07em}
#voiceTestTop:before{content:"";position:absolute;inset:0;border-radius:inherit;background:linear-gradient(110deg,transparent,rgba(255,255,255,.16),transparent);transform:translateX(-100%);animation:buttonShine 5s ease-in-out infinite}
@keyframes buttonShine{0%,65%{transform:translateX(-100%)}85%,100%{transform:translateX(100%)}}
label{font-size:13px;color:#c0cce0}
input{accent-color:#54e8ff}
.actions{display:flex;flex-wrap:wrap;gap:7px}
.event{position:relative;border:1px solid rgba(104,139,222,.15);border-left:3px solid var(--cyan);padding:11px 13px;margin:9px 0;background:linear-gradient(90deg,rgba(24,46,77,.52),rgba(9,15,31,.6));border-radius:0 10px 10px 0}
.event small{color:var(--cyan);font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase}
.output{white-space:pre-wrap;line-height:1.65;overflow-wrap:anywhere;color:#dce8ff}
.danger{color:#ff9aab}
#chatLog{max-height:330px;overflow:auto;padding:12px;border:1px solid rgba(117,144,212,.14);border-radius:12px;background:rgba(3,8,19,.48);margin-bottom:12px}
#voiceDiag{min-height:20px}
#hint{display:block;margin-top:10px}
body>.muted:last-child{display:block;text-align:center;padding:20px 0 4px;font-size:10px;letter-spacing:.12em;text-transform:uppercase}
@media(min-width:760px){body{padding:30px 26px 50px}.panel{padding:24px;margin:19px 0}.panel:nth-of-type(3),.panel:nth-of-type(4){display:inline-block;vertical-align:top;width:calc(50% - 10px)}.panel:nth-of-type(3){margin-right:12px}}
@media(max-width:520px){body{padding:15px 12px 30px}.panel{padding:16px;border-radius:16px;margin:13px 0}.pill{font-size:8px;padding:6px 8px}.brand{letter-spacing:.16em}.actions button{flex:1 1 auto;min-width:42%}#voiceTestTop{width:100%;margin:8px 0 2px}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}

/* High-energy holographic lighting layer */
body:after{background:radial-gradient(ellipse at 50% 18%,rgba(67,218,255,.11),transparent 35%),linear-gradient(115deg,transparent 0 48%,rgba(73,115,255,.06) 49%,transparent 50% 100%);background-size:auto,9px 9px;animation:ambientDrift 12s ease-in-out infinite alternate}
@keyframes ambientDrift{from{filter:hue-rotate(0deg);opacity:.42}to{filter:hue-rotate(24deg);opacity:.9}}
.panel{transition:border-color .25s,box-shadow .25s,transform .25s}
.panel:hover{border-color:rgba(84,232,255,.48);box-shadow:0 0 0 1px rgba(84,232,255,.09),0 0 34px rgba(84,232,255,.16),0 20px 60px rgba(0,0,0,.45),inset 0 1px rgba(255,255,255,.1)}
.orb:before{animation:orbitSpin 9s linear infinite;box-shadow:0 0 22px rgba(84,232,255,.34)}
.orb:after{animation:orbitSpin 13s linear infinite reverse;box-shadow:0 0 24px rgba(165,107,255,.28)}
@keyframes orbitSpin{to{transform:rotateX(68deg) rotateZ(342deg)}}
#voiceTestTop{filter:saturate(1.25);text-shadow:0 0 12px rgba(255,255,255,.45)}
#voiceTestTop:hover{box-shadow:0 0 20px rgba(84,232,255,.55),0 0 48px rgba(84,232,255,.24),0 10px 30px rgba(76,91,226,.42)}
.status{box-shadow:0 0 18px rgba(84,232,255,.13),inset 0 0 18px rgba(84,232,255,.06)}

.command-panel{position:relative;overflow:hidden;margin:20px 0;padding:22px;border:1px solid rgba(84,232,255,.72);border-radius:22px;background:radial-gradient(ellipse at 85% 0%,rgba(84,232,255,.18),transparent 42%),linear-gradient(145deg,rgba(10,29,52,.98),rgba(8,12,29,.98));box-shadow:0 0 0 1px rgba(84,232,255,.12),0 0 34px rgba(35,201,255,.22),0 20px 60px rgba(0,0,0,.45),inset 0 1px rgba(255,255,255,.14)}
.command-panel:before{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,#54e8ff,#7188ff,#bd72ff);box-shadow:0 0 18px #54e8ff}
.command-heading{margin-bottom:17px}.command-kicker{font-size:10px;font-weight:900;letter-spacing:.2em;color:#54e8ff}.command-heading h2{margin:7px 0;font-size:clamp(22px,5vw,30px);letter-spacing:.12em;text-shadow:0 0 18px rgba(84,232,255,.35)}.command-heading p{margin:0;color:#9eb0d2;font-size:12px}.command-panel textarea{min-height:118px;border-color:rgba(84,232,255,.42);background:rgba(1,7,19,.88);font-size:15px}.command-options{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin:12px 0;color:#c5d6ef;font-size:12px}.command-local{color:#54e8ff;font-size:9px;font-weight:900;letter-spacing:.16em}.command-actions button:first-child{background:linear-gradient(105deg,#087f9e,#405ee9 60%,#8549d6);border-color:rgba(84,232,255,.72);box-shadow:0 0 20px rgba(84,232,255,.24)}
@media(max-width:520px){.command-panel{padding:17px;border-radius:18px}.command-actions button{width:100%;margin:4px 0}}
</style></head><body>
<div class="top"><div class="brand">DEMON</div><span class="pill">LOCAL COMMAND CENTRE</span></div>
<div class="panel" style="border-color:#627ee8;text-align:center"><h3 style="margin-top:0">DEMON VOICE OUTPUT</h3><p class="muted">Tap once to make DEMON speak through your phone speaker.</p><button id="voiceTestTop" type="button" style="font-size:16px;padding:14px 22px">🔊 PLAY DEMON VOICE TEST</button><p id="voiceDiag" class="muted">Voice engine not tested yet.</p></div>
<div class="panel" style="text-align:center"><div class="orb">◉</div><h2 style="margin:4px">Your command centre</h2><div class="muted">Text commands • Agent activity • Local AI option</div><p class="status" id="status">System idle</p></div>
<section class="command-panel" id="commandPanel"><div class="command-heading"><span class="command-kicker">01 / DIRECT INPUT</span><h2>COMMAND CENTRE</h2><p>Give DEMON a task. Chat and agent activity remain in their own panels.</p></div><textarea id="task" placeholder="Type a command for DEMON…"></textarea><div class="command-options"><label><input id="ai" type="checkbox"> Use local Qwen brain</label><span class="command-local">LOCAL PROCESSING</span></div><div class="actions command-actions"><button id="send">▶ EXECUTE COMMAND</button><button id="voiceMaster" type="button">⚡ START DEMON</button></div><p class="muted" id="voiceStatus">One button starts voice input → local Qwen → spoken reply. Termux:API required.</p><span class="muted" id="hint">Template mode is instant; local AI creates a richer draft but depends on phone speed.</span></section>
<div class="panel"><h3>Talk with DEMON</h3><div id="chatLog" class="output muted">Start a conversation. Chat uses your local Qwen model and keeps recent turns while this dashboard process stays running.</div><textarea id="chatMessage" placeholder="Type a message, or start voice chat…"></textarea><div class="actions"><button id="chatSend" type="button">Send message</button></div><div hidden><button id="talk" type="button"></button><button id="wake" type="button"></button><button id="voiceChat" type="button"></button><button id="voiceTest" type="button"></button><button id="voiceStop" type="button" disabled></button></div><p class="muted" id="chatStatus">Voice chat uses Chrome speech recognition and Android browser text-to-speech.</p></div>
<div class="panel"><h3>Live agent activity</h3><div id="events" class="muted">No task running yet.</div></div>
<div class="panel"><h3>Agent output</h3><div id="output" class="output muted">Your result will appear here.</div><div class="actions"><button id="speak" disabled>Read reply aloud</button></div><p class="muted">Read-aloud uses Android browser text-to-speech. Voice input uses Chrome's speech recognition service when available; it may need internet and is not guaranteed to work offline. Wake mode listens only while this page remains open and visible.</p></div>
<div class="muted">DEMON v0.8 prototype • Loopback only • No Android actions are enabled.</div>
<script>
const $=id=>document.getElementById(id);let lastText='';let recognition=null;let wakeEnabled=false;let voiceBusy=false;let wakeArmed=false;let chatListening=false;let chatBusy=false;let wakeWaitingForReply=false;
const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
function voiceSupported(){return !!SpeechRecognition}
function makeRecognition(){const r=new SpeechRecognition();r.lang='hi-IN';r.continuous=false;r.interimResults=false;r.maxAlternatives=1;r.onstart=()=>{$('voiceStatus').textContent=wakeEnabled?'Wake mode active. Say “Demon” followed by your command.':'Listening… speak now.'};r.onerror=e=>{$('voiceStatus').textContent='Voice error: '+e.error+'. Check microphone permission and network.'};r.onend=()=>{voiceBusy=false;if(wakeEnabled&&!wakeWaitingForReply){setTimeout(startWakeListen,350)}else if(!wakeEnabled){$('talk').disabled=false}};r.onresult=e=>{const transcript=e.results[e.results.length-1][0].transcript.trim();$('voiceStatus').textContent='Heard: '+transcript; if(wakeEnabled){let command='';if(wakeArmed){command=transcript;wakeArmed=false}else{const match=transcript.match(/(?:hey\s*)?demon|(?:हे\s*)?डेमन|(?:हे\s*)?डीमन/i);if(!match){$('voiceStatus').textContent='Wake mode active. Say “Hey DEMON”.';return}command=transcript.slice(match.index+match[0].length).replace(/^[,.:;\s]+/,'').trim();if(!command){wakeArmed=true;wakeWaitingForReply=true;$('voiceStatus').textContent='DEMON is listening. Now say your command.';speakDemon('Main sun raha hoon. Boliye.',()=>{wakeWaitingForReply=false;if(wakeEnabled)setTimeout(startWakeListen,400)});return}}if(!command){$('voiceStatus').textContent='I did not catch the task. Say it again.';return}$('chatMessage').value=command;sendChat(command,true)}else{$('task').value=transcript; $('voiceStatus').textContent='Command captured. Tap Assign task to send it.'}};return r}
function startWakeListen(){if(!wakeEnabled||voiceBusy)return;try{recognition=makeRecognition();voiceBusy=true;recognition.start()}catch(e){voiceBusy=false;$('voiceStatus').textContent='Could not start wake listener. Tap Wake mode again.'}}
function stopVoice(){wakeEnabled=false;if(recognition){try{recognition.stop()}catch(e){}}voiceBusy=false;$('wake').textContent='Wake mode: OFF';$('voiceStatus').textContent='Voice is off.'}
function chooseDemonVoice(){if(!('speechSynthesis'in window))return null;const voices=window.speechSynthesis.getVoices();if(!voices.length)return null;const hindi=voices.filter(v=>/^hi(-|_)?/i.test(v.lang)||/hindi/i.test(v.name));const defaultHindi=hindi.find(v=>v.default);const maleHindi=hindi.find(v=>/male|man|ravi|hemant|madhur|david|mark|daniel|alex|fred|aaron/i.test(v.name));const defaultVoice=voices.find(v=>v.default);return defaultHindi||maleHindi||defaultVoice||hindi[0]||voices[0]}
function speakDemon(text,onend){
 if(!text||!('speechSynthesis'in window)){ $('chatStatus').textContent='Android browser speech output is unavailable. Enable a Text-to-speech engine in Android settings.'; return false; }
 const synth=window.speechSynthesis;
 const speak=()=>{
  const u=new SpeechSynthesisUtterance(String(text));
  const voice=chooseDemonVoice();
  if(voice)u.voice=voice;
  u.lang=voice?.lang||'hi-IN';
  u.pitch=0.72;u.rate=0.90;u.volume=1;
  u.onstart=()=>{$('chatStatus').textContent='DEMON is speaking…'};
  u.onend=()=>{if(onend)onend()};
  u.onerror=e=>{$('chatStatus').textContent='Voice output error: '+e.error+'. Check Android Text-to-speech settings.';if(onend)onend()};
  synth.cancel();
  setTimeout(()=>{try{synth.resume();synth.speak(u)}catch(e){$('chatStatus').textContent='Could not start voice: '+e.message;if(onend)onend()}},180);
 };
 let voices=synth.getVoices();
 if(voices.length){speak()}
 else{
  let finished=false;
  const ready=()=>{if(finished)return;finished=true;synth.onvoiceschanged=null;speak()};
  synth.onvoiceschanged=ready;
  setTimeout(ready,1200);
 }
 return true;
}
function submitTask(task){$('send').disabled=true;fetch('/api/task',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({task,use_ai:$('ai').checked})}).then(async r=>{const data=await r.json();if(!r.ok)throw new Error(data.error||'Could not submit task');$('output').textContent='Voice task accepted. Watching agent activity…'}).catch(e=>{$('output').textContent=e.message}).finally(refresh)}
async function refresh(){try{const r=await fetch('/api/status');const s=await r.json();$('status').textContent=s.status==='running'?'DEMON is working…':s.status.toUpperCase();$('events').innerHTML='';for(const e of s.events){const d=document.createElement('div');d.className='event';const small=document.createElement('small');small.textContent=e.time+' · '+(e.agent||'DEMON');const p=document.createElement('div');p.textContent=e.message;d.append(small,p);$('events').append(d)}if(s.error){$('output').textContent=s.error;$('output').className='output danger'}if(s.result){const r=s.result;lastText=r.ai_draft||r.deliverable||JSON.stringify(r,null,2);$('output').textContent=lastText;$('output').className='output';$('speak').disabled=!('speechSynthesis'in window)}$('send').disabled=s.status==='running'}catch(e){$('status').textContent='Dashboard connection lost'}}
$('send').onclick=()=>{const task=$('task').value.trim();if(task)submitTask(task)};
$('talk').onclick=()=>{if(!voiceSupported()){$('voiceStatus').textContent='Speech recognition is not supported in this browser. Try current Chrome.';return}if(wakeEnabled)stopVoice();$('talk').disabled=true;try{recognition=makeRecognition();voiceBusy=true;recognition.start()}catch(e){voiceBusy=false;$('talk').disabled=false;$('voiceStatus').textContent='Could not start microphone. Check site permission.'}};
$('wake').onclick=()=>{if(!voiceSupported()){$('voiceStatus').textContent='Speech recognition is not supported in this browser.';return}if(wakeEnabled){stopVoice();return}wakeEnabled=true;$('wake').textContent='Wake mode: ON';$('voiceStatus').textContent='Starting wake listener…';startWakeListen()};
async function sendChat(message,fromWake=false){if(!message.trim()||chatBusy)return;chatBusy=true;if(fromWake)wakeWaitingForReply=true;$('chatSend').disabled=true;$('chatStatus').textContent='DEMON is thinking on local Qwen…';$('chatLog').textContent+='\n\nYou: '+message;try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});const data=await r.json();if(!r.ok)throw new Error(data.error||'Chat request failed');$('chatLog').textContent+='\nDEMON: '+data.reply;$('chatMessage').value='';if(fromWake&&wakeEnabled){speakDemon(data.reply,()=>{wakeWaitingForReply=false;if(wakeEnabled)setTimeout(startWakeListen,500)})}else if(chatListening)speakDemon(data.reply)}catch(e){$('chatStatus').textContent=e.message;$('chatLog').textContent+='\n[Error: '+e.message+']';if(fromWake){speakDemon('Maaf kijiye, abhi jawab nahi mil paya. Dobara boliye.',()=>{wakeWaitingForReply=false;if(wakeEnabled)setTimeout(startWakeListen,500)})}}finally{chatBusy=false;$('chatSend').disabled=false;if(chatListening)setTimeout(listenChatTurn,700)}}
$('chatSend').onclick=()=>sendChat($('chatMessage').value);
$('chatMessage').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();sendChat($('chatMessage').value)}});
$('voiceChat').onclick=()=>{if(!SpeechRecognition){$('chatStatus').textContent='Speech recognition unavailable. Use text chat.';return}chatListening=true;$('voiceChat').disabled=true;$('voiceStop').disabled=false;$('chatStatus').textContent='DEMON is greeting you, then listening.';speakDemon('Namaste. DEMON mein aapka swagat hai. Main sun raha hoon. Boliye.',()=>{if(chatListening)listenChatTurn()})};
$('voiceTestTop').onclick=async()=>{const diag=$('voiceDiag');diag.textContent='Testing Android system voice…';try{const r=await fetch('/api/voice/test',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.error||'Voice test failed');diag.textContent='Android TTS test sent. Check phone media volume and selected TTS voice.'}catch(e){diag.textContent=e.message}};
$('voiceTest').onclick=()=>fetch('/api/voice/test',{method:'POST'}).then(r=>r.json()).then(d=>{$('chatStatus').textContent=d.error||'Android voice test sent.'});
$('voiceStop').onclick=()=>{chatListening=false;if(recognition){try{recognition.stop()}catch(e){}}if('speechSynthesis'in window)window.speechSynthesis.cancel();$('voiceChat').disabled=false;$('voiceStop').disabled=true;$('chatStatus').textContent='Voice chat stopped.'};
function listenChatTurn(){if(!chatListening||chatBusy)return;try{const r=new SpeechRecognition();r.lang='hi-IN';r.continuous=false;r.interimResults=false;r.maxAlternatives=1;recognition=r;r.onresult=e=>{const msg=e.results[0][0].transcript.trim();$('chatStatus').textContent='You: '+msg;sendChat(msg)};r.onerror=e=>{$('chatStatus').textContent='Mic error: '+e.error;chatListening=false;$('voiceChat').disabled=false;$('voiceStop').disabled=true};r.onend=()=>{if(chatListening&&!chatBusy)setTimeout(listenChatTurn,700)};r.start()}catch(e){$('chatStatus').textContent='Could not start microphone: '+e.message;chatListening=false;$('voiceChat').disabled=false;$('voiceStop').disabled=true}}
$('speak').onclick=()=>speakDemon(lastText.slice(0,4500));
$('voiceMaster').onclick=async()=>{const button=$('voiceMaster');if(button.dataset.active==='1'){button.disabled=true;try{await fetch('/api/voice/stop',{method:'POST'});$('voiceStatus').textContent='Stopping after the current speech step…'}catch(e){$('voiceStatus').textContent=e.message}finally{button.disabled=false}return}button.disabled=true;$('voiceStatus').textContent='Starting Android voice assistant…';try{const r=await fetch('/api/voice/start',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.error||'Could not start voice assistant');button.dataset.active='1';button.textContent='■ STOP DEMON';$('voiceStatus').textContent='DEMON is starting. Speak when Android opens the microphone prompt.'}catch(e){$('voiceStatus').textContent=e.message;button.dataset.active='0';button.textContent='⚡ START DEMON'}finally{button.disabled=false}};
async function refreshVoice(){try{const r=await fetch('/api/voice/status');const s=await r.json();const b=$('voiceMaster');b.dataset.active=s.active?'1':'0';b.textContent=s.active?'■ STOP DEMON':'⚡ START DEMON';if(s.active){$('voiceStatus').textContent='DEMON '+s.status+'. '+(s.transcript?'Heard: '+s.transcript:'')+(s.reply?' | Reply ready.':'')}else if(s.error){$('voiceStatus').textContent='Voice error: '+s.error}else if(s.status==='stopped'){$('voiceStatus').textContent='DEMON voice stopped.'}}catch(e){$('voiceStatus').textContent='Voice status unavailable.'}}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState!=='visible'&&'speechSynthesis'in window){window.speechSynthesis.cancel()}});
refresh();refreshVoice();setInterval(refresh,1000);setInterval(refreshVoice,800);
</script></body></html>'''


class DemonHandler(BaseHTTPRequestHandler):
    controller = None

    def _send(self, status, payload, content_type="application/json; charset=utf-8"):
        body = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # Browsers can cancel a navigation or refresh before the response
            # finishes. The task server should remain alive in that case.
            return

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            return self._send(200, HTML, "text/html; charset=utf-8")
        if path == "/api/status":
            return self._send(200, self.controller.snapshot())
        if path == "/api/voice/status":
            return self._send(200, self.controller.voice_snapshot())
        self._send(404, {"error": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/voice/start":
            try:
                return self._send(202, self.controller.start_voice())
            except RuntimeError as exc:
                return self._send(503, {"error": str(exc)})
        if path == "/api/voice/stop":
            return self._send(200, self.controller.stop_voice())
        if path == "/api/voice/test":
            try:
                return self._send(200, self.controller.speak_test())
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                return self._send(503, {"error": str(exc)})
        if path == "/api/chat":
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 12000:
                    return self._send(413, {"error": "Chat message is empty or too large."})
                data = json.loads(self.rfile.read(size).decode("utf-8"))
                return self._send(200, self.controller.chat(data.get("message", "")))
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._send(400, {"error": str(exc)})
            except LocalAIError as exc:
                return self._send(503, {"error": str(exc)})
        if path != "/api/task":
            return self._send(404, {"error": "Not found"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > 12000:
                return self._send(413, {"error": "Task request is empty or too large."})
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            result = self.controller.submit(
                data.get("task", ""), use_ai=data.get("use_ai", False),
                agent=data.get("agent"),
            )
            self._send(202, result)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._send(400, {"error": str(exc)})
        except RuntimeError as exc:
            self._send(409, {"error": str(exc)})

    def log_message(self, fmt, *args):
        print("DEMON:", fmt % args)


def main():
    controller = DemonController()
    handler = type("BoundDemonHandler", (DemonHandler,), {"controller": controller})
    server = ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    print("DEMON dashboard running at http://127.0.0.1:8765")
    print("Loopback only. Keep this Termux session open; press CTRL+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping DEMON dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
