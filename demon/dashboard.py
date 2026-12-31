"""Loopback-only DEMON dashboard with visible agent activity.

This prototype supports text tasks and optional one-call local AI drafts.
It does not control Android or implement always-on wake-word listening.
"""
import json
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

    def snapshot(self):
        with self._lock:
            return json.loads(json.dumps(self._state))


HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DEMON Command Centre</title><style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#090d14;color:#e8eefc}*{box-sizing:border-box}body{margin:0;padding:18px;max-width:850px;margin:auto}.top{display:flex;align-items:center;justify-content:space-between}.brand{font-size:30px;letter-spacing:5px;color:#9fb6ff}.pill{border:1px solid #42634f;color:#91e4ae;border-radius:30px;padding:5px 10px;font-size:12px}.panel{background:#121a28;border:1px solid #26354b;border-radius:16px;padding:16px;margin:14px 0}.orb{width:92px;height:92px;border-radius:50%;margin:12px auto;background:radial-gradient(circle,#667fe8,#1c2946 65%);display:grid;place-items:center;font-size:34px;box-shadow:0 0 35px #4059a655}.muted{color:#9aa9c4;font-size:13px}textarea{width:100%;min-height:92px;background:#0b1220;color:#fff;border:1px solid #34445e;border-radius:10px;padding:12px;font:inherit}button{border:0;border-radius:10px;padding:11px 15px;background:#627ee8;color:#fff;font-weight:650;margin:6px 6px 0 0}button:disabled{opacity:.45}label{font-size:13px;color:#c0cce0}input{accent-color:#8098ff}.event{border-left:3px solid #627ee8;padding:8px 10px;margin:9px 0;background:#0d1523;border-radius:0 8px 8px 0}.event small{color:#95a5c1}.output{white-space:pre-wrap;line-height:1.5;overflow-wrap:anywhere}.status{font-weight:700;color:#a8bdff}.danger{color:#ff9a9a}.actions{display:flex;flex-wrap:wrap;gap:6px}
</style></head><body>
<div class="top"><div class="brand">DEMON</div><span class="pill">LOCAL COMMAND CENTRE</span></div>
<div class="panel" style="border-color:#627ee8;text-align:center"><h3 style="margin-top:0">DEMON VOICE OUTPUT</h3><p class="muted">Tap once to make DEMON speak through your phone speaker.</p><button id="voiceTestTop" type="button" style="font-size:16px;padding:14px 22px">🔊 PLAY DEMON VOICE TEST</button><p id="voiceDiag" class="muted">Voice engine not tested yet.</p></div>
<div class="panel" style="text-align:center"><div class="orb">◉</div><h2 style="margin:4px">Your command centre</h2><div class="muted">Text commands • Agent activity • Local AI option</div><p class="status" id="status">System idle</p></div>
<div class="panel"><h3>Give DEMON a task</h3><textarea id="task" placeholder="Example: Create a practical test strategy for my beginner Python project."></textarea><p><label><input id="ai" type="checkbox"> Use local Qwen brain (one compact AI request)</label></p><div class="actions"><button id="send">Assign task</button><button id="talk" type="button">🎙 Speak command</button><button id="wake" type="button">Wake mode: OFF</button></div><p class="muted" id="voiceStatus">Voice is off. Tap Speak command, or enable wake mode while this page stays open.</p><span class="muted" id="hint">Template mode is instant; local AI creates a richer draft but depends on phone speed.</span></div>
<div class="panel"><h3>Talk with DEMON</h3><div id="chatLog" class="output muted">Start a conversation. Chat uses your local Qwen model and keeps recent turns while this dashboard process stays running.</div><textarea id="chatMessage" placeholder="Type a message, or start voice chat…"></textarea><div class="actions"><button id="chatSend" type="button">Send message</button><button id="voiceChat" type="button">🎧 Start voice chat</button><button id="voiceTest" type="button">🔊 Test DEMON voice</button><button id="voiceStop" type="button" disabled>Stop voice chat</button></div><p class="muted" id="chatStatus">Voice chat uses Chrome speech recognition and Android browser text-to-speech.</p></div>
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
$('voiceTestTop').onclick=()=>{
 const diag=$('voiceDiag');
 if(!('speechSynthesis'in window)||!('SpeechSynthesisUtterance'in window)){
  diag.textContent='ERROR: This browser does not expose Text-to-Speech. Open this page in updated Chrome and check Android Text-to-speech settings.';
  return;
 }
 const synth=window.speechSynthesis;
 const voices=synth.getVoices();
 diag.textContent='Speech engine found. Available voices: '+voices.length+'. Starting spoken test…';
 const message='Namaste. Main DEMON hoon. Meri awaaz ka test chal raha hai.';
 const utterance=new SpeechSynthesisUtterance(message);
 const hindi=voices.filter(v=>/^hi([_-]|$)/i.test(v.lang)||/hindi/i.test(v.name));
 const chosen=hindi.find(v=>/male|ravi|hemant|madhur|man/i.test(v.name))||hindi[0]||voices.find(v=>v.default)||voices[0];
 if(chosen){utterance.voice=chosen;utterance.lang=chosen.lang;diag.textContent+=' Using '+chosen.name+' ('+chosen.lang+').';}
 else{utterance.lang='hi-IN';diag.textContent+=' No listed voice; requesting Android Hindi voice.';}
 utterance.pitch=0.72;utterance.rate=0.90;utterance.volume=1;
 utterance.onstart=()=>{diag.textContent+=' Speaking now. Turn up media volume.';};
 utterance.onend=()=>{diag.textContent+=' Test finished.';};
 utterance.onerror=e=>{diag.textContent='TTS ERROR: '+e.error+'. Check Android Settings > Accessibility > Text-to-speech output, install/select a speech engine, and raise media volume.';};
 synth.cancel();synth.resume();synth.speak(utterance);
};
$('voiceTest').onclick=()=>speakDemon('Namaste. Main DEMON hoon. Ab meri awaaz test ho rahi hai.');
$('voiceStop').onclick=()=>{chatListening=false;if(recognition){try{recognition.stop()}catch(e){}}if('speechSynthesis'in window)window.speechSynthesis.cancel();$('voiceChat').disabled=false;$('voiceStop').disabled=true;$('chatStatus').textContent='Voice chat stopped.'};
function listenChatTurn(){if(!chatListening||chatBusy)return;try{const r=new SpeechRecognition();r.lang='hi-IN';r.continuous=false;r.interimResults=false;r.maxAlternatives=1;recognition=r;r.onresult=e=>{const msg=e.results[0][0].transcript.trim();$('chatStatus').textContent='You: '+msg;sendChat(msg)};r.onerror=e=>{$('chatStatus').textContent='Mic error: '+e.error;chatListening=false;$('voiceChat').disabled=false;$('voiceStop').disabled=true};r.onend=()=>{if(chatListening&&!chatBusy)setTimeout(listenChatTurn,700)};r.start()}catch(e){$('chatStatus').textContent='Could not start microphone: '+e.message;chatListening=false;$('voiceChat').disabled=false;$('voiceStop').disabled=true}}
$('speak').onclick=()=>speakDemon(lastText.slice(0,4500));
let welcomeAttempted=false;function pageWelcome(){if(welcomeAttempted||document.visibilityState!=='visible')return;welcomeAttempted=true;speakDemon('Namaste. DEMON mein aapka swagat hai. Voice conversation shuru karne ke liye Start voice chat dabaiye.')}window.addEventListener('load',()=>setTimeout(pageWelcome,900));document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'){welcomeAttempted=false;setTimeout(pageWelcome,700)}else if('speechSynthesis'in window){window.speechSynthesis.cancel()}});refresh();setInterval(refresh,1000);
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
        self._send(404, {"error": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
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
