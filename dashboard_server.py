
#!/usr/bin/env python3
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from pathlib import Path

from phone_tools import (
    battery_status, storage_status, wifi_status,
    shizuku_status, open_app, flashlight
)

import ai_brain
from bleh_ai import (
    SYSTEM, load_memory, save_memory, load_profile,
    memory_command, MAX_MESSAGES
)
from proactive import (
    handle_reminder_command,
    handle_briefing_command,
    handle_morning_briefing_command,
    start_reminder_monitor
)

HOST = "127.0.0.1"
PORT = 8765
TOKEN = secrets.token_urlsafe(32)
CHAT_LOCK = threading.Lock()

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#090a0c">
<title>BLEH — Intelligence</title>
<style>
:root{
 --bg:#090a0c;--panel:#111316;--panel2:#171a1e;--line:rgba(255,255,255,.09);
 --white:#f4f4ef;--muted:#858a8d;--lime:#c6ff55;--violet:#a78bfa;
 --red:#ff6b6b;--green:#a9ed78;
}
*{box-sizing:border-box}
html{background:var(--bg);scroll-behavior:smooth}
body{margin:0;background:
 radial-gradient(ellipse at 50% 24%,rgba(154,128,255,.09),transparent 34%),
 radial-gradient(ellipse at 80% 65%,rgba(198,255,85,.045),transparent 30%),
 var(--bg);color:var(--white);font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;
 min-height:100vh;overflow-x:hidden}
body:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.13;
 background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.92' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.22'/%3E%3C/svg%3E")}
*{scrollbar-width:thin;scrollbar-color:#45494a transparent}
button,input{font:inherit}
button{cursor:pointer}
.shell{position:relative;z-index:1;max-width:1180px;margin:auto;padding:0 25px 45px}
.topbar{height:76px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:12px;font-size:19px;font-weight:850;letter-spacing:.19em}
.brandmark{width:29px;height:29px;border:1px solid var(--lime);border-radius:9px;display:grid;place-items:center;color:var(--lime);font-size:15px;transform:rotate(-8deg);box-shadow:0 0 20px #c6ff5520}
.brand small{display:block;font-size:8px;color:var(--muted);letter-spacing:.23em;font-weight:600;margin-top:3px}
.topright{display:flex;align-items:center;gap:9px;color:var(--muted);font-size:10px;letter-spacing:.13em}
.live{width:7px;height:7px;background:var(--lime);border-radius:50%;box-shadow:0 0 12px var(--lime);animation:blink 2s infinite}
@keyframes blink{50%{opacity:.35;box-shadow:0 0 2px var(--lime)}}
.intro{padding:34px 0 13px;display:flex;justify-content:space-between;align-items:end}
.eyebrow{font-size:9px;color:var(--lime);letter-spacing:.27em;font-weight:750}
h1{font-size:clamp(32px,6vw,57px);letter-spacing:-.065em;line-height:.98;margin:12px 0 8px;font-weight:760}
h1 span{color:#777d80}
.intro p{margin:0;color:var(--muted);font-size:12px}
.clock{font-size:11px;color:#9da1a2;letter-spacing:.12em;text-align:right}
.stage{position:relative;min-height:385px;border:1px solid var(--line);border-radius:24px;overflow:hidden;
 background:linear-gradient(140deg,#17191c 0%,#0d0f12 48%,#141318 100%);
 display:flex;align-items:center;justify-content:center;margin-top:19px;isolation:isolate}
.stage:before{content:"";position:absolute;width:470px;height:470px;border-radius:50%;
 background:radial-gradient(circle,rgba(167,139,250,.13),rgba(198,255,85,.045) 34%,transparent 68%);
 filter:blur(12px);animation:ambient 8s ease-in-out infinite alternate;z-index:-1}
@keyframes ambient{to{transform:scale(1.25) translate(25px,-12px);opacity:.6}}
.stagegrid{position:absolute;inset:0;opacity:.16;background-image:linear-gradient(#ffffff0a 1px,transparent 1px),linear-gradient(90deg,#ffffff0a 1px,transparent 1px);background-size:52px 52px;mask-image:radial-gradient(ellipse at center,#000,transparent 75%)}
.stageleft,.stageright{position:absolute;top:25px;font-size:9px;letter-spacing:.2em;color:#777e80}
.stageleft{left:25px}.stageright{right:25px;text-align:right}
.corewrap{width:250px;height:250px;position:relative;display:grid;place-items:center;filter:drop-shadow(0 0 35px #a78bfa24)}
.core{width:137px;height:137px;border-radius:42% 58% 53% 47% / 44% 40% 60% 56%;
 background:radial-gradient(circle at 32% 25%,#f5ffe4 0%,#d7ffa0 5%,#a4d85b 13%,#536d43 27%,#262d29 48%,#101316 69%);
 box-shadow:inset -13px -17px 30px #000b,inset 8px 8px 24px #ffffff38,0 0 38px #c6ff5540,0 0 100px #a78bfa26;
 animation:morph 9s ease-in-out infinite,hover 5s ease-in-out infinite}
@keyframes morph{0%,100%{border-radius:42% 58% 53% 47% / 44% 40% 60% 56%;transform:rotate(0)}50%{border-radius:55% 45% 42% 58% / 53% 58% 42% 47%;transform:rotate(18deg)}}
@keyframes hover{50%{translate:0 -9px}}
.orbit{position:absolute;border:1px solid #c6ff5555;border-radius:50%;width:218px;height:78px;transform:rotate(-28deg);animation:spin 13s linear infinite}
.orbit.two{width:235px;height:102px;border-color:#a78bfa70;transform:rotate(65deg);animation:spin 17s linear infinite reverse}
.orbit.three{width:275px;height:145px;border-color:#ffffff20;transform:rotate(18deg);animation:spin 25s linear infinite}
@keyframes spin{to{rotate:360deg}}
.spark{position:absolute;width:7px;height:7px;background:var(--lime);border-radius:50%;box-shadow:0 0 15px var(--lime)}
.spark.a{top:23%;left:24%}.spark.b{bottom:20%;right:25%;width:4px;height:4px;background:var(--violet);box-shadow:0 0 13px var(--violet)}
.spark.c{top:17%;right:31%;width:3px;height:3px}
.float{position:absolute;border-radius:50%;background:linear-gradient(145deg,#f5f6e9,#778174 45%,#202622 75%);box-shadow:inset -5px -7px 12px #0009,0 0 22px #c6ff5522;animation:drift 7s ease-in-out infinite}
.float.one{width:17px;height:17px;left:19%;top:31%}.float.two{width:9px;height:9px;right:21%;top:26%;animation-delay:-3s}.float.three{width:25px;height:25px;right:17%;bottom:22%;animation-delay:-5s}.float.four{width:6px;height:6px;left:29%;bottom:18%;animation-delay:-2s}
@keyframes drift{50%{transform:translate(12px,-17px) rotate(30deg)}}
.corelabel{position:absolute;bottom:27px;text-align:center}
.corelabel strong{display:block;font-size:11px;letter-spacing:.32em;font-weight:700}
.corelabel span{display:block;margin-top:7px;font-size:9px;color:var(--muted);letter-spacing:.15em}
.stagefoot{position:absolute;bottom:22px;left:24px;font-size:9px;color:#777e80;letter-spacing:.15em}
.stagefoot b{color:var(--lime);font-weight:600}
.stageaction{position:absolute;bottom:19px;right:22px;border:1px solid #ffffff20;border-radius:30px;padding:8px 13px;background:#ffffff08;color:#dfe4dc;font-size:9px;letter-spacing:.12em}
.stage.listening .core{box-shadow:inset -13px -17px 30px #000b,inset 8px 8px 24px #ffffff38,0 0 45px #c6ff5580,0 0 130px #c6ff5550}
.stage.thinking .orbit{animation-duration:2s}
.sectionhead{display:flex;justify-content:space-between;align-items:center;margin:27px 2px 12px}
.sectionhead strong{font-size:10px;letter-spacing:.19em}
.sectionhead span{font-size:9px;color:var(--muted);letter-spacing:.1em}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.metric{padding:17px 16px 15px;background:linear-gradient(145deg,#171a1d,#101215);border:1px solid var(--line);border-radius:16px;min-width:0;transition:.25s}
.metric:hover{border-color:#c6ff5540;transform:translateY(-2px)}
.metrichead{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:9px;letter-spacing:.14em}
.metricicon{color:var(--lime);font-size:14px}
.metric strong{display:block;font-size:clamp(16px,2.5vw,23px);margin-top:15px;letter-spacing:-.04em;overflow-wrap:anywhere}
.metric small{display:block;color:#777e80;font-size:9px;margin-top:5px}
.columns{display:grid;grid-template-columns:1.1fr .9fr;gap:12px;margin-top:13px}
.panel{background:linear-gradient(145deg,#15181b,#101215);border:1px solid var(--line);border-radius:18px;padding:18px;min-width:0}
.panelhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px}
.panelhead strong{font-size:10px;letter-spacing:.17em}
.panelhead span{font-size:9px;color:var(--muted)}
.chat{height:235px;overflow-y:auto;padding:2px 2px 12px;display:flex;flex-direction:column;gap:11px}
.msg{max-width:88%;font-size:12px;line-height:1.55;padding:11px 13px;border-radius:13px;white-space:pre-wrap;overflow-wrap:anywhere}
.msg.bot{align-self:flex-start;background:#ffffff09;border:1px solid #ffffff0d;color:#d9ded9;border-top-left-radius:4px}
.msg.user{align-self:flex-end;background:#c6ff5517;border:1px solid #c6ff5530;color:#efffdc;border-top-right-radius:4px}
.composer{display:flex;gap:8px;border-top:1px solid var(--line);padding-top:13px}
.composer input{flex:1;min-width:0;background:#090b0d;border:1px solid #ffffff18;border-radius:11px;padding:12px;color:var(--white);outline:none;font-size:12px}
.composer input:focus{border-color:#c6ff5570}
.send{border:0;border-radius:11px;padding:0 17px;background:var(--lime);color:#12150c;font-size:10px;font-weight:850;letter-spacing:.12em}
.send:disabled{opacity:.5}
.controls{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
.ctrl{min-height:47px;text-align:left;padding:10px 12px;background:#ffffff06;border:1px solid #ffffff12;border-radius:11px;color:#e1e5df;font-size:11px;transition:.2s}
.ctrl:hover{border-color:#c6ff5570;background:#c6ff550c}
.ctrl i{font-style:normal;color:var(--lime);margin-right:7px}
.voicebar{display:flex;gap:8px;margin-top:13px}
.voicebar button{flex:1;border:1px solid #ffffff18;background:#ffffff08;color:#dce2d9;border-radius:10px;padding:10px;font-size:10px}
.voicebar button.active{border-color:#c6ff5570;color:var(--lime)}
.activity{min-height:90px;display:flex;flex-direction:column;gap:10px}
.event{display:flex;gap:10px;align-items:flex-start;font-size:10px;color:#aeb3ad;line-height:1.4}
.event i{width:6px;height:6px;border-radius:50%;background:var(--lime);margin-top:4px;flex:none}
.event time{display:block;color:#676e6d;font-size:9px;margin-top:3px}
.footer{display:flex;justify-content:space-between;gap:12px;margin-top:19px;padding:14px 2px;border-top:1px solid var(--line);font-size:9px;color:#62696a;letter-spacing:.13em}
.footer b{color:var(--lime);font-weight:600}
@media(max-width:650px){
 .shell{padding:0 14px 30px}.topbar{height:64px}.intro{padding-top:27px}
 .stage{min-height:340px}.corewrap{transform:scale(.88)}
 .metrics{grid-template-columns:repeat(2,1fr);gap:8px}
 .metric{padding:14px}.columns{grid-template-columns:1fr}
 .clock{font-size:9px}.stageleft{left:15px}.stageright{right:15px}
 .stagefoot{left:15px;bottom:17px}.stageaction{right:13px;bottom:13px}
 .footer{font-size:8px}
}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important}}
</style>
</head>
<body>
<div class="shell">
 <header class="topbar">
  <div class="brand"><div class="brandmark">B</div><div>BLEH<small>PERSONAL INTELLIGENCE</small></div></div>
  <div class="topright"><span class="live"></span><span id="connection">LOCAL SYSTEM</span></div>
 </header>

 <section class="intro">
  <div><div class="eyebrow">YOUR SPACE. YOUR INTELLIGENCE.</div><h1>Think beyond<span> ordinary.</span></h1><p>A personal command centre for the things that matter.</p></div>
  <div class="clock" id="clock">SYSTEM TIME<br>--:--:--</div>
 </section>

 <section class="stage" id="stage">
  <div class="stagegrid"></div>
  <div class="stageleft">CORE / 001<br>NEURAL INTERFACE</div>
  <div class="stageright">BLEH ENGINE<br>PERSONAL SYSTEM</div>
  <div class="float one"></div><div class="float two"></div><div class="float three"></div><div class="float four"></div>
  <div class="corewrap"><div class="orbit"></div><div class="orbit two"></div><div class="orbit three"></div><div class="core"></div><div class="spark a"></div><div class="spark b"></div><div class="spark c"></div></div>
  <div class="corelabel"><strong id="corestate">BLEH IS READY</strong><span id="corehint">AWARE · CONNECTED · WAITING</span></div>
  <div class="stagefoot">SYSTEM STATE &nbsp; <b id="statefoot">STANDBY</b></div>
  <button class="stageaction" onclick="document.getElementById('message').focus()">OPEN CONSOLE ↗</button>
 </section>

 <div class="sectionhead"><strong>DEVICE TELEMETRY</strong><span>LIVE PHONE DATA · AUTO REFRESH</span></div>
 <section class="metrics">
  <div class="metric"><div class="metrichead">BATTERY <span class="metricicon">◉</span></div><strong id="battery">Loading</strong><small>Power status</small></div>
  <div class="metric"><div class="metrichead">STORAGE <span class="metricicon">▤</span></div><strong id="storage">Loading</strong><small>Device capacity</small></div>
  <div class="metric"><div class="metrichead">NETWORK <span class="metricicon">⌁</span></div><strong id="wifi">Loading</strong><small>Wi-Fi connection</small></div>
  <div class="metric"><div class="metrichead">SHIZUKU <span class="metricicon">⌘</span></div><strong id="shizuku">Checking</strong><small>Android bridge</small></div>
 </section>

 <div class="sectionhead"><strong>COMMAND DECK</strong><span>INTERACT WITH YOUR ASSISTANT</span></div>
 <section class="columns">
  <div class="panel">
   <div class="panelhead"><strong>BLEH / CONVERSATION</strong><span id="chatstate">READY</span></div>
   <div class="chat" id="chat"><div class="msg bot">I'm here. Talk to me, ask a question, or give me a supported phone command.</div></div>
   <form class="composer" id="form"><input id="message" placeholder="Message BLEH..." autocomplete="off" maxlength="2000"><button class="send" id="send">SEND ↗</button></form>
   <div class="voicebar"><button id="listenbtn" type="button" onclick="listen()">◉ &nbsp; SPEAK</button><button id="voicebtn" type="button" class="active" onclick="speakToggle()">♫ &nbsp; VOICE ON</button></div>
   <div id="voiceStatus" style="font-size:9px;color:#777e80;margin-top:10px">Voice availability depends on Android browser support.</div>
  </div>
  <div class="panel">
   <div class="panelhead"><strong>QUICK OPERATIONS</strong><span>APPROVED ACTIONS</span></div>
   <div class="controls">
    <button class="ctrl" onclick="action('open_app','whatsapp')"><i>↗</i> WhatsApp</button>
    <button class="ctrl" onclick="action('open_app','settings')"><i>⚙</i> Settings</button>
    <button class="ctrl" onclick="action('open_app','camera')"><i>◎</i> Camera</button>
    <button class="ctrl" onclick="action('open_app','discord')"><i>◈</i> Discord</button>
    <button class="ctrl" onclick="action('flashlight','on')"><i>✳</i> Flashlight ON</button>
    <button class="ctrl" onclick="action('flashlight','off')"><i>✳</i> Flashlight OFF</button>
    <button class="ctrl" onclick="refreshStatus()"><i>↻</i> Refresh device</button>
    <button class="ctrl" onclick="document.getElementById('message').focus()"><i>⌁</i> Ask BLEH</button>
   </div>
   <div class="sectionhead" style="margin-top:24px"><strong>ACTIVITY STREAM</strong><span>SESSION EVENTS</span></div>
   <div class="activity" id="activity"><div class="event"><i></i><div>Dashboard interface initialized<time>Just now</time></div></div></div>
  </div>
 </section>
 <footer class="footer"><span>BLEH INTELLIGENCE <b>●</b> PERSONAL SYSTEM</span><span>LOCAL ANDROID INTERFACE · 2026</span></footer>
</div>

<script>
const TOKEN="__TOKEN__";
const chat=document.getElementById("chat");
let voiceReplies=true,busy=false;
function logEvent(message){
 const box=document.getElementById("activity"),row=document.createElement("div"),body=document.createElement("div"),dot=document.createElement("i"),time=document.createElement("time");
 row.className="event";body.textContent=message;time.textContent=new Date().toLocaleTimeString();
 body.appendChild(time);row.append(dot,body);box.prepend(row);
 while(box.children.length>7)box.lastChild.remove();
}
function setState(state,hint){
 document.getElementById("corestate").textContent=state;
 document.getElementById("corehint").textContent=hint;
 document.getElementById("statefoot").textContent=state;
 document.getElementById("stage").classList.toggle("thinking",state==="THINKING");
 document.getElementById("stage").classList.toggle("listening",state==="LISTENING");
}
function addMessage(text,who){
 let d=document.createElement("div");d.className="msg "+who;d.textContent=text;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d;
}
async function api(path,data){
 let response=await fetch(path,{method:data?"POST":"GET",headers:{"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"},body:data?JSON.stringify(data):undefined});
 let result=await response.json();if(!response.ok)throw Error(result.error||"Request failed");return result;
}
async function refreshStatus(){
 try{
  let s=await api("/api/status");
  for(let id of ["battery","storage","wifi","shizuku"])document.getElementById(id).textContent=s[id]??"Unavailable";
  document.getElementById("connection").textContent="SYSTEM CONNECTED";
 }catch(e){document.getElementById("connection").textContent="CONNECTION ISSUE";document.getElementById("shizuku").textContent="Unavailable";}
}
document.getElementById("form").addEventListener("submit",async e=>{
 e.preventDefault();if(busy)return;
 let input=document.getElementById("message"),text=input.value.trim();if(!text)return;
 input.value="";addMessage(text,"user");let pending=addMessage("Thinking...","bot");
 busy=true;document.getElementById("send").disabled=true;document.getElementById("chatstate").textContent="PROCESSING";setState("THINKING","PROCESSING YOUR REQUEST");
 try{
  let result=await api("/api/chat",{message:text});pending.textContent=result.reply;logEvent("Conversation response received");
  if(voiceReplies&&"speechSynthesis"in window){speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(result.reply));}
 }catch(err){pending.textContent="BLEH error: "+err.message;logEvent("Conversation request failed");}
 finally{busy=false;document.getElementById("send").disabled=false;document.getElementById("chatstate").textContent="READY";setState("BLEH IS READY","AWARE · CONNECTED · WAITING");input.focus();}
});
async function action(type,value){
 setState("EXECUTING","PHONE ACTION REQUESTED");logEvent("Action: "+type+" / "+value);
 try{let result=await api("/api/action",{type,value});addMessage(result.result,"bot");logEvent("Action response received");}
 catch(e){addMessage("Action failed: "+e.message,"bot");logEvent("Action failed");}
 finally{setState("BLEH IS READY","AWARE · CONNECTED · WAITING");}
}
function speakToggle(){
 voiceReplies=!voiceReplies;let b=document.getElementById("voicebtn");
 b.textContent=voiceReplies?"♫  VOICE ON":"♫  VOICE OFF";b.classList.toggle("active",voiceReplies);
 document.getElementById("voiceStatus").textContent="Voice replies "+(voiceReplies?"enabled":"disabled");
}
async function backendListen(){
 try{
  document.getElementById("voiceStatus").textContent="Listening... speak within 10 seconds";
  let result=await api("/api/voice",{});
  document.getElementById("message").value=String(result.transcript||"");
  if(!document.getElementById("message").value.trim())throw Error("No speech was recognised");
  document.getElementById("form").requestSubmit();
 }catch(e){document.getElementById("voiceStatus").textContent="Voice input failed: "+e.message;}
}
function listen(){
 const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!Speech){backendListen();return;}
 let recognition=new Speech();recognition.lang=navigator.language||"en-US";recognition.interimResults=false;
 recognition.onstart=()=>{document.getElementById("voiceStatus").textContent="Listening...";document.getElementById("listenbtn").classList.add("active");setState("LISTENING","VOICE INPUT ACTIVE");};
 recognition.onresult=e=>{document.getElementById("message").value=e.results[0][0].transcript;document.getElementById("form").requestSubmit();};
 recognition.onerror=e=>{document.getElementById("voiceStatus").textContent="Voice error: "+e.error;setState("BLEH IS READY","AWARE · CONNECTED · WAITING");if(["not-allowed","service-not-allowed","network"].includes(e.error))backendListen();};
 recognition.onend=()=>{document.getElementById("listenbtn").classList.remove("active");if(!busy)setState("BLEH IS READY","AWARE · CONNECTED · WAITING");};
 try{recognition.start()}catch(e){backendListen()}
}
function updateClock(){document.getElementById("clock").innerHTML="SYSTEM TIME<br>"+new Date().toLocaleTimeString();}
updateClock();setInterval(updateClock,1000);refreshStatus();setInterval(refreshStatus,30000);
</script>
</body>
</html>"""

def profile_history():
    history = [{"role":"system","content":SYSTEM}]
    restored = load_memory()
    history.extend(restored)
    profile = load_profile()
    if profile:
        history.insert(1, {
            "role":"system",
            "content":"User-approved preferences:\n" +
                     "\n".join("- "+x for x in profile)
        })
    return history

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, code, data):
        raw = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        try:
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, OSError):
            # A disconnected browser must not generate a server traceback.
            return

    def authorized(self):
        return secrets.compare_digest(
            self.headers.get("Authorization",""),
            "Bearer "+TOKEN
        )

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            try:
                page_source = Path(__file__).with_name("dashboard_void_violet.html").read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                page_source = HTML
            page = page_source.replace("__TOKEN__",TOKEN).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(page)))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(page)
            return

        if not self.authorized():
            self.send_json(401,{"error":"Unauthorized"})
            return

        if path == "/api/status":
            from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
            from phone_tools import shizuku_status
            checks = {
                "battery": battery_status,
                "storage": storage_status,
                "wifi": wifi_status,
                "shizuku": shizuku_status,
            }
            # Run independent checks concurrently.
            with ThreadPoolExecutor(max_workers=4, thread_name_prefix="bleh-status") as pool:
                pending = {key: pool.submit(fn) for key, fn in checks.items()}
                status = {}
                for key, future in pending.items():
                    try:
                        status[key] = future.result(timeout=18)
                    except FutureTimeout:
                        status[key] = "Status check timed out; try refreshing again."
                    except Exception as exc:
                        status[key] = "Status unavailable: " + str(exc)[:180]
            self.send_json(200, status)
        else:
            self.send_json(404,{"error":"Not found"})

    def do_POST(self):
        if not self.authorized():
            self.send_json(401,{"error":"Unauthorized"})
            return
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length<1 or length>12000:
                raise ValueError("Invalid request size")
            data=json.loads(self.rfile.read(length))
            path=urlparse(self.path).path

            if path == "/api/voice":
                from speech_input import listen
                transcript = listen()
                if not isinstance(transcript, str) or not transcript.strip():
                    raise ValueError("No speech was recognised")
                self.send_json(200, {"transcript": transcript.strip()})
                return

            if path == "/api/action":
                kind=data.get("type")
                value=data.get("value")
                if kind=="open_app" and value in (
                    "whatsapp","settings","camera","discord"
                ):
                    result=open_app(value)
                elif kind=="flashlight" and value in ("on","off"):
                    result=flashlight(value)
                else:
                    raise ValueError("Action not approved")
                self.send_json(200,{"result":str(result)})
                return

            if path == "/api/chat":
                message=data.get("message","")
                if not isinstance(message,str) or not message.strip() or len(message)>2000:
                    raise ValueError("Message must contain 1-2000 characters")

                with CHAT_LOCK:
                    history=profile_history()
                    history.append({"role":"user","content":message.strip()})

                    reply=handle_morning_briefing_command(message)
                    if reply is None:
                        reply=handle_briefing_command(message)
                    if reply is None:
                        reply=handle_reminder_command(message)
                    if reply is None:
                        reply=memory_command(message,load_profile())

                    if reply is None:
                        # The dashboard never authorizes typing into another app.
                        # Hide the terminal-only typing tool from dashboard AI.
                        original_tools=ai_brain.TOOLS
                        try:
                            ai_brain.TOOLS=[
                                tool for tool in original_tools
                                if tool.get("function",{}).get("name")!="type_text"
                            ]
                            history[0]["content"] += (
                                "\nYou are responding through the BLEH phone dashboard. "
                                "Never claim to type or send messages. "
                                "Ask the user to use an approved control for phone actions."
                            )
                            reply=ai_brain.ask_brain(history)
                        finally:
                            ai_brain.TOOLS=original_tools

                    history.append({"role":"assistant","content":str(reply)})
                    if len(history)>MAX_MESSAGES+2:
                        history=history[:2]+history[-MAX_MESSAGES:]
                    save_memory(history)

                self.send_json(200,{"reply":str(reply)})
                return

            self.send_json(404,{"error":"Not found"})
        except Exception as exc:
            self.send_json(400,{"error":str(exc)[:300]})

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

def main():
    # Start reminder and scheduled morning-briefing monitors for dashboard users.
    start_reminder_monitor()
    server=ThreadingHTTPServer((HOST,PORT),Handler)
    server.daemon_threads=True
    print("BLEH dashboard listening on http://127.0.0.1:8765")
    print("Local-only server. Keep this process running.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__=="__main__":
    main()
