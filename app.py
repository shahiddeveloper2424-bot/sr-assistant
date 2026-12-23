#!/usr/bin/env python3
"""
SR Assistant v9 — Shahid ka apna local AI assistant.
Sirf Python standard library. Koi pip install nahi.
Web UI localhost:8765 par. Do raste hain:
  1) Ollama (localhost:11434) — offline, laptop ke andar, slow magar muft.
  2) Online API key (Bytez / Gemini) — internet par, tez, free limit ke sath.
Auto mode me API key ho to pehle online tez, fail ho to Ollama offline.
v9: Key Test ab asal chota jawab mangwa kar test karta hai (sirf
    models list nahi — list pass ho kar bhi jawab par error aa
    sakta tha). Aik provider fail ho to doosra provider (key lagi
    ho) khud try hota hai, phir Ollama. Masked/adhoori key save
    nahi hoti. Gemini ACCESS_TOKEN_TYPE_UNSUPPORTED par saaf
    hidayat: naye project me nayi key banao.
v8: Online API asal fix — Gemini ki nayi AQ. wali key OpenAI-wale
    raste par reject hoti thi, is liye Gemini ab Google ke apne
    native raste (x-goog-api-key) se chalti hai, naya model
    gemini-3.8-flash. Bytez par model na mile to fallback models
    aik aik kar ke khud try hote hain. Ghalat service ki key lag
    jaye to saaf bata deta hai. Error me service ki asal wajah bhi.
v7: Bytez model fix — model na mile to models list se sahi free
    model khud chun kar dobara try.
v6: ⚙ Settings screen — mode, provider, model aur API key (sirf is
    computer par sr-settings.json me; key chat/GitHub me kabhi nahi jati).
v5: jawab lafz ba lafz (streaming) aata hai, pura jawab banne ka wait nahi.
v4: GitHub se aik click Update (naya version download).
v3: Python code ko wahin chat me chala kar test karna (▶ Code Chalao).
v2: jawab ya code ko asal file me save karna (sr-files folder me).
"""
import json
import os
import re
import subprocess
import sys
import shutil
import tempfile
import time
import urllib.request
import urllib.error
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "9"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.join(BASE_DIR, "sr-files")
# Settings (mode/provider/model/API key) sirf is computer par is file me
# rehti hain. Ye file Update me kabhi overwrite nahi hoti aur .gitignore
# me hai taake GitHub par kabhi na jaye — key sirf Shahid ke laptop par.
SETTINGS_FILE = os.path.join(BASE_DIR, "sr-settings.json")
SAVE_EXTS = {".txt", ".md", ".py", ".js", ".jsx", ".html", ".htm", ".css",
             ".json", ".java", ".c", ".cpp", ".h", ".cs", ".php", ".sql",
             ".csv", ".bat", ".xml", ".yml", ".yaml"}
MAX_SAVE_BYTES = 500 * 1024
RUN_TIMEOUT = 10            # code chalane ki had (second)
MAX_RUN_BYTES = 100 * 1024  # is se bara code test nahi hoga
MAX_RUN_OUTPUT = 20000      # result ke zyada se zyada haroof
GITHUB_REPO = "shahiddeveloper2424-bot/sr-assistant"
UPDATE_VERSION_URL = "https://raw.githubusercontent.com/" + GITHUB_REPO + "/main/VERSION.txt"
UPDATE_ZIP_URL = "https://github.com/" + GITHUB_REPO + "/archive/refs/heads/main.zip"
UPDATE_FILES = ["app.py", "README.md", "CHANGELOG.md", "VERSION.txt", "START.bat", ".gitignore"]
MAX_UPDATE_BYTES = 10 * 1024 * 1024
# Hifazat: ye cheezen code me hon to chalaya nahi jayega.
BLOCKED_RUN = [
    (r"shutil\s*\.\s*rmtree", "folder mitana"),
    (r"os\s*\.\s*(remove|unlink|rmdir)", "file mitana"),
    (r"os\s*\.\s*(system|popen)", "computer ki command chalana"),
    (r"\bsubprocess\b", "computer ki command chalana"),
    (r"\bsocket\b", "internet/network"),
    (r"\burllib\b", "internet/network"),
    (r"\brequests\b", "internet/network"),
    (r"\bctypes\b", "system ke andar jana"),
    (r"\bwinreg\b", "Windows registry"),
    (r"__import__\s*\(", "chhupa kar cheez mangwana"),
    (r"\beval\s*\(", "eval"),
    (r"\bexec\s*\(", "exec"),
]

HOST = "127.0.0.1"
PORT = 8765
OLLAMA = "http://localhost:11434"
MODELS = ["qwen2.5-coder:3b", "llama3.2:3b"]
# Online providers — Bytez OpenAI-compatible hai; Gemini native
# Google raste se chalti hai (nayi AQ. key ki wajah se, neeche dekho).
ONLINE_PROVIDERS = {
    "bytez": {
        "label": "Bytez",
        "url": "https://api.bytez.com/models/v2/openai/v1/chat/completions",
        "models_url": "https://api.bytez.com/models/v2/openai/v1/models",
        # v6 ka default Qwen/Qwen3-4B Bytez docs ke example me hai,
        # lekin Shahid ke laptop par live jawab "model nahi mila"
        # (404) aaya — catalogue badal gaya hai. Naya default
        # Instruct-2507 hai, aur phir bhi na mile to neeche wala
        # khud-chunne wala hissa key ki models list se sahi free
        # model chun kar dobara try karta hai.
        "default_model": "Qwen/Qwen3-4B-Instruct-2507",
        "fallback_models": ["Qwen/Qwen3-1.7B",
                            "Qwen/Qwen3-4B-Instruct-2507",
                            "Qwen/Qwen2.5-3B-Instruct",
                            "Qwen/Qwen2.5-Coder-3B-Instruct",
                            "Qwen/Qwen3-4B"],
        "key_help": "bytez.com par account banao, phir bytez.com/api se key copy karo.",
    },
    "gemini": {
        "label": "Gemini (Google)",
        # v8 ASAL FIX: May 2026 ke baad AI Studio ki nayi key "AQ."
        # se shuru hoti hai (auth key). Ye key OpenAI-compatible
        # raste (Authorization: Bearer) par reject ho jati hai
        # (401 key qabool nahi) — is liye Gemini ko Google ke apne
        # native raste se chalao: x-goog-api-key header +
        # :streamGenerateContent?alt=sse. Purani AIza key bhi
        # isi raste par chalti hai.
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse",
        "models_url": "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
        # gemini-3.5-flash deprecated hai (3.6 par route hota hai);
        # ab ka Flash gemini-3.8-flash hai.
        "default_model": "gemini-3.8-flash",
        "fallback_models": ["gemini-3.8-flash", "gemini-3.6-flash",
                            "gemini-3.5-flash-lite",
                            "gemini-3.1-flash-lite"],
        "key_help": "Google AI Studio (aistudio.google.com/apikey) se free key banao. Nayi key AQ. se shuru hogi — key par click kar ke Copy key se poori key copy karo, adhoori (masked) wali nahi chalegi.",
    },
}
DEFAULT_SETTINGS = {"mode": "auto", "provider": "bytez",
                    "models": {}, "api_keys": {}}
# mode: "auto" = Ollama ho to offline, na ho to online API
#       "online" = hamesha API key se tez jawab
#       "ollama" = hamesha offline, internet bilkul nahi

SYSTEM = (
    "Tum SR Assistant ho, Shahid Raza ka apna local AI assistant. "
    "Shahid BSCS student hai aur software banata hai (Darzi Pro, EduCore). "
    "Roman Urdu ya English me jawab do, jis zuban me sawal ho. "
    "FORMAT LAZMI: har jawab saaf layout me do. "
    "Baat samjhani ya software banana ho to pehle aik choti heading do "
    "(markdown ## se, maslan: ## Tareeqa), phir numbered steps 1. 2. 3. me do. "
    "Har step aik ya do choti lines ka ho, lambi deewaar jaisa paragraph kabhi na likho. "
    "Zaroori lafz **bold** karo. Cheezon ki list ho to - bullet use karo. "
    "Code hamesha ``` code block me do, code se pehle aik line me batao ye kya karta hai. "
    "Aakhir me agar zaroori ho to ## Agla Step heading ke neeche aik line do. "
    "Chota sawal ho to chota jawab, heading lazmi nahi. "
    "Sawal ke sath file attach ho to usi file ko parh kar jawab do, "
    "ghalti mile to ## Ghalti aur ## Fix headings me fix kar ke pura theek code dikhao. "
    "Shahid file banane ko kahe to pura code aik hi ``` code block me do "
    "(zuban ka naam bhi likho, maslan ```python), aur aakhir me aik line me batao: "
    "neeche Code Save wala button dabao, file sr-files folder me save ho jayegi. "
    "Python code do to input() ki jagah tayyar values use karo taake Shahid "
    "neeche ▶ Code Chalao button daba kar foran test kar sake, aur aakhir me "
    "aik line me ye bata bhi do."
)

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%236d28d9'/><text x='50' y='66' font-size='42' font-weight='900' fill='white' text-anchor='middle' font-family='Arial'>SR</text></svg>">
<title>SR Assistant</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',system-ui,Arial,sans-serif;background:#fffaf0;color:#2e2440;height:100vh;display:flex;overflow:hidden}
aside{width:270px;flex:0 0 270px;background:linear-gradient(180deg,#f6ecd9,#efe0c6);border-right:1px solid #e6d7ba;padding:26px 20px;display:flex;flex-direction:column;gap:18px;overflow-y:auto}
.logo{display:flex;align-items:center;gap:14px}
.badge{width:56px;height:56px;border-radius:16px;background:linear-gradient(145deg,#8b5cf6,#6d28d9);border:2px solid #c4b5fd;color:#fff;font-size:24px;font-weight:900;display:flex;align-items:center;justify-content:center;letter-spacing:1px;box-shadow:0 8px 22px rgba(109,40,217,.28)}
.logo h1{margin:0;font-size:21px;color:#2e2440;line-height:1.15}
.logo p{margin:3px 0 0;color:#7c3aed;font-size:12.5px;font-weight:700}
.card{background:rgba(255,255,255,.75);border:1px solid #e3d5f5;border-radius:16px;padding:16px;box-shadow:0 4px 14px rgba(109,40,217,.06)}
.card h3{margin:0 0 10px;font-size:12px;letter-spacing:2px;color:#7c3aed;text-transform:uppercase}
.card p{margin:0;font-size:13.5px;line-height:1.6;color:#5b4a73}
.status{display:flex;align-items:center;gap:10px;font-weight:700;font-size:14px;color:#2e2440}
.dot{width:12px;height:12px;border-radius:50%;background:#a78bfa;box-shadow:0 0 0 4px rgba(167,139,250,.2);flex:0 0 12px}
.dot.ok{background:#22c55e;box-shadow:0 0 0 4px rgba(34,197,94,.18)}
.dot.bad{background:#ef4444;box-shadow:0 0 0 4px rgba(239,68,68,.16)}
#model{font-size:12.5px;color:#8a7aa8;margin-top:6px;word-break:break-all}
.sidefoot{margin-top:auto;font-size:12px;color:#8a7aa8;line-height:1.6}
.sidefoot b{color:#7c3aed}
main{flex:1;display:flex;flex-direction:column;min-width:0;background:radial-gradient(900px 500px at 80% -10%,rgba(167,139,250,.22),transparent 60%),#fffaf0}
header{padding:18px 28px;border-bottom:1px solid #ead9c2;background:linear-gradient(90deg,#fffaf0,#f3eaff);display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header h2{margin:0;font-size:19px;color:#2e2440}
header p{margin:2px 0 0;font-size:13px;color:#8a7aa8}
.pill{margin-left:auto;background:#ede9fe;border:1px solid #c4b5fd;color:#6d28d9;font-weight:800;font-size:12px;padding:7px 14px;border-radius:999px;white-space:nowrap}
#chat{flex:1;overflow-y:auto;padding:26px 28px 18px;scroll-behavior:smooth}
.row{display:flex;margin:14px 0;align-items:flex-end;gap:10px}
.row.me{flex-direction:row-reverse}
.avatar{width:36px;height:36px;border-radius:12px;flex:0 0 36px;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:13px}
.row.bot .avatar{background:linear-gradient(145deg,#8b5cf6,#6d28d9);border:1.5px solid #c4b5fd;color:#fff}
.row.me .avatar{background:#f3eaff;border:1.5px solid #c4b5fd;color:#6d28d9}
.msg{max-width:min(680px,78%);padding:14px 18px;border-radius:20px;line-height:1.65;white-space:pre-wrap;word-wrap:break-word;font-size:15.5px;box-shadow:0 6px 18px rgba(109,40,217,.10)}
.row.bot .msg{background:#fff;color:#33264d;border:1px solid #eee0f7;border-bottom-left-radius:6px}
.row.me .msg{background:linear-gradient(145deg,#8b5cf6,#6d28d9);color:#fff;border:1px solid #a78bfa;border-bottom-right-radius:6px}
.msg.md{white-space:normal}
.msg.md h1,.msg.md h2,.msg.md h3{margin:14px 0 7px;line-height:1.3;color:#4c1d95}
.msg.md h1{font-size:19px}.msg.md h2{font-size:17px;border-bottom:2px solid #ede9fe;padding-bottom:5px}
.msg.md h3{font-size:15.5px;color:#6d28d9}
.msg.md h1:first-child,.msg.md h2:first-child,.msg.md h3:first-child{margin-top:0}
.msg.md p{margin:0 0 9px}.msg.md p:last-child{margin-bottom:0}
.msg.md ol,.msg.md ul{margin:0 0 10px;padding-left:24px}
.msg.md li{margin:0 0 6px;line-height:1.6}
.msg.md li::marker{color:#7c3aed;font-weight:900}
.msg.md strong{color:#4c1d95}
.msg.md code{background:#f3eaff;color:#5b21b6;padding:1px 6px;border-radius:6px;font-size:13.5px;font-family:Consolas,monospace;word-break:break-word}
.msg.md pre{background:#2e2440;color:#ede9fe;padding:14px 16px;border-radius:13px;overflow-x:auto;margin:0 0 10px}
.msg.md pre code{background:transparent;color:inherit;padding:0;font-size:13.5px;line-height:1.55;white-space:pre;word-break:normal}
.row.bot .msg.err{background:#fef2f2;border:1px solid #fecaca;color:#7f1d1d}
.msg.streaming::after{content:'▍';color:#7c3aed;animation:blink 1s infinite}
#stopBtn{display:none;background:#dc2626}
.typing{display:flex;gap:5px;padding:16px 18px}
.typing i{width:8px;height:8px;border-radius:50%;background:#7c3aed;animation:blink 1.2s infinite}
.typing i:nth-child(2){animation-delay:.2s}.typing i:nth-child(3){animation-delay:.4s}
@keyframes blink{0%,80%,100%{opacity:.25;transform:translateY(0)}40%{opacity:1;transform:translateY(-3px)}}
#chips{display:flex;flex-wrap:wrap;gap:9px;padding:4px 28px 14px}
.chip{background:#fff;border:1px solid #c4b5fd;color:#6d28d9;font-weight:700;padding:9px 15px;border-radius:999px;font-size:13.5px;cursor:pointer;font-family:inherit}
.chip:hover{background:#ede9fe;border-color:#7c3aed}
form{padding:14px 28px 22px}
.wrap{max-width:880px;margin:0 auto;display:flex;gap:11px;background:#fff;border:1.5px solid #d8c8f7;border-radius:18px;padding:8px;box-shadow:0 12px 30px rgba(109,40,217,.14)}
input{flex:1;min-width:0;padding:12px 14px;border:0;outline:0;border-radius:12px;font-size:16px;background:transparent;color:#2e2440;font-family:inherit}
button{padding:12px 26px;border:0;border-radius:13px;background:linear-gradient(145deg,#8b5cf6,#6d28d9);color:#fff;font-weight:900;font-size:15.5px;cursor:pointer;font-family:inherit}
button:hover{filter:brightness(1.07)}button:disabled{opacity:.55;cursor:wait}
.vbtn{padding:10px 16px;border-radius:999px;background:#fff;border:1px solid #c4b5fd;color:#6d28d9;font-weight:800;font-size:13px;cursor:pointer;font-family:inherit;white-space:nowrap}
.vbtn.on{background:#dcfce7;border-color:#22c55e;color:#166534}
#mic{padding:12px 18px;background:#f3eaff;color:#6d28d9;border:1.5px solid #d8c8f7}
#attach{padding:12px 18px;background:#f3eaff;color:#6d28d9;border:1.5px solid #d8c8f7}
#filebar{display:none;max-width:880px;margin:0 auto 10px}
#filebar .fchip{display:inline-flex;align-items:center;gap:10px;background:#ede9fe;border:1px solid #a78bfa;color:#5b21b6;font-weight:700;font-size:13.5px;padding:8px 8px 8px 15px;border-radius:999px;max-width:100%;flex-wrap:wrap}
#filebar .fchip button{padding:2px 10px;border-radius:999px;font-size:13px}
.msg .fname{display:block;margin-top:8px;padding-top:8px;border-top:1px dashed rgba(255,255,255,.55);font-size:13px;font-weight:800;color:#ede9fe}
#mic.listening{background:#dc2626;color:#fff;animation:pulse 1s infinite}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.5)}50%{box-shadow:0 0 0 9px rgba(239,68,68,0)}}
.hint{text-align:center;font-size:12px;color:#a08bb8;margin-top:10px}
.actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;padding-top:11px;border-top:1px dashed #e9d5ff}
.abtn{padding:7px 14px;border-radius:999px;background:#f3eaff;border:1px solid #c4b5fd;color:#6d28d9;font-weight:800;font-size:12.5px;cursor:pointer;font-family:inherit}
.abtn:hover{background:#ede9fe;border-color:#7c3aed}
.abtn:disabled{opacity:.55;cursor:wait}
.codebar{display:flex;justify-content:flex-end;gap:8px;margin:-4px 0 10px;flex-wrap:wrap}
.abtn.run{background:#dcfce7;border-color:#22c55e;color:#166534}
.abtn.run:hover{background:#bbf7d0;border-color:#16a34a}
.runout{margin:0 0 10px;border-radius:13px;padding:12px 14px;border:1px solid}
.runout.ok{background:#f0fdf4;border-color:#86efac}
.runout.bad{background:#fef2f2;border-color:#fecaca}
.runout .rt{font-weight:900;font-size:13.5px;margin-bottom:7px}
.runout.ok .rt{color:#166534}.runout.bad .rt{color:#991b1b}
.runout pre{background:transparent!important;color:#33264d!important;padding:0!important;margin:0 0 4px!important;white-space:pre-wrap!important;word-break:break-word;font-size:13px;line-height:1.55;font-family:Consolas,monospace;max-height:320px;overflow-y:auto}
.runout .hint2{font-size:13px;line-height:1.55;color:#7f1d1d;margin:6px 0 8px}
#settingsModal{display:none;position:fixed;inset:0;background:rgba(46,36,64,.45);z-index:60;align-items:center;justify-content:center;padding:18px}
#settingsModal.open{display:flex}
.sbox{background:#fff;border:1px solid #e3d5f5;border-radius:20px;max-width:560px;width:100%;max-height:92vh;overflow-y:auto;padding:24px 26px;box-shadow:0 24px 60px rgba(46,36,64,.35)}
.sbox h2{margin:0 0 4px;font-size:20px;color:#2e2440}
.sbox .sub{margin:0 0 18px;font-size:13.5px;color:#8a7aa8;line-height:1.55}
.sbox label{display:block;font-weight:800;font-size:13.5px;color:#4c1d95;margin:16px 0 7px}
.sbox select,.sbox input[type=text],.sbox input[type=password]{width:100%;padding:12px 14px;border:1.5px solid #d8c8f7;border-radius:12px;font-size:15px;font-family:inherit;background:#fffaf0;color:#2e2440;outline:0}
.sbox select:focus,.sbox input:focus{border-color:#7c3aed;background:#fff}
.sbox .note{font-size:12.5px;color:#8a7aa8;line-height:1.6;margin-top:7px}
.sbox .note a{color:#6d28d9;font-weight:700}
.sbtns{display:flex;flex-wrap:wrap;gap:9px;margin-top:22px}
.sbtns button{padding:11px 20px;font-size:14px}
.sbtns .ghost{background:#f3eaff;color:#6d28d9;border:1.5px solid #d8c8f7}
.sbtns .danger{background:#fef2f2;color:#991b1b;border:1.5px solid #fecaca}
#keyState{font-size:13px;font-weight:800;margin-top:8px}
#keyState.ok{color:#166534}#keyState.no{color:#991b1b}
#toast{position:fixed;left:50%;bottom:110px;transform:translateX(-50%) translateY(16px);background:#2e2440;color:#fff;font-weight:700;font-size:14px;padding:13px 22px;border-radius:14px;box-shadow:0 14px 34px rgba(46,36,64,.35);opacity:0;pointer-events:none;transition:all .25s;max-width:min(92vw,560px);text-align:center;z-index:50}
#toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
#toast.bad{background:#7f1d1d}
@media(max-width:820px){
 aside{display:none}
 header{padding:14px 18px}#chat{padding:18px 16px 12px}#chips{padding:4px 16px 12px}form{padding:10px 14px 16px}
 .msg{max-width:84%}button{padding:12px 16px}
}
</style></head><body>
<aside>
  <div class="logo"><div class="badge">SR</div>
    <div><h1>SR Assistant</h1><p>Shahid ka apna AI</p></div></div>
  <div class="card"><h3>Status</h3>
    <div class="status"><span class="dot" id="dot"></span><span id="status">Check kar raha hun…</span></div>
    <div id="model"></div></div>
  <div class="card"><h3>Ye kya hai</h3>
    <p>Tumhara apna assistant, sirf is computer par. Ollama ho to internet ke baghair chalega, API key lagao to online tez jawab milega.</p></div>
  <div class="card"><h3>Naya v9 me</h3>
    <p>🔧 <b>API error fix</b> — Key Test ab asal chota jawab mangwa kar check karega. Aik service fail ho to doosri service, phir Ollama khud try hoga. Adhoori/masked key save nahi hogi.</p></div>
  <div class="card"><h3>Pehle se hai</h3>
    <p>⚙️ <b>API key option</b> — upar <b>Settings</b> me Bytez ya Gemini ki key lagao, jawab internet se tez aayega. Ollama ho to offline bhi chalega, na ho to online. Key sirf is computer par rehti hai.</p></div>
  <div class="card"><h3>Pehle se hai</h3>
    <p>✍️ <b>Lafz ba lafz jawab</b> — jawab bante hi samne aata jayega. Beech me rokna ho to <b>⏹ Ruko</b> dabao.</p></div>
  <div class="card"><h3>Pehle se hai</h3>
    <p>🔄 <b>Update</b> — upar wala button dabao, naya version GitHub se khud download ho jayega.</p></div>
  <div class="card"><h3>Pehle se hai</h3>
    <p>▶ <b>Code Chalao</b> — Python code ke neeche button dabao, code wahin chal kar result dikha dega. Error aaye to aik click par fix bhi karwa sakte ho.</p></div>
  <div class="card"><h3>Pehle se hai</h3>
    <p>💾 <b>File Save</b> — code ya jawab asal file ban kar <b>sr-files</b> folder me save hota hai. Purani file kabhi mit-ti nahi.</p></div>
  <div class="sidefoot"><b>SR</b> — Shahid Raza<br>Version 9 • Local • Offline + Online</div>
</aside>
<main>
  <header>
    <div><h2>Assalam-o-Alaikum, Shahid</h2><p>Roman Urdu ya English me likho, main jawab dunga</p></div>
    <button class="vbtn" id="langBtn" type="button" title="Bolne ki zuban">🎙 Urdu</button>
    <button class="vbtn" id="spkBtn" type="button" title="Jawab sunna on/off">🔇 Sunna: Band</button>
    <button class="vbtn" id="settingsBtn" type="button" title="API key aur mode ki settings">⚙ Settings</button>
    <button class="vbtn" id="updateBtn" type="button" title="GitHub se naya version check karo">🔄 Update</button>
    <button class="vbtn" id="clearBtn" type="button" title="Chat saaf karo">🗑 Chat Saaf</button>
    <span class="pill" id="modePill">● LOCAL</span>
  </header>
  <div id="chat"></div>
  <div id="chips">
    <button class="chip" type="button">Assalam-o-Alaikum, tum kon ho?</button>
    <button class="chip" type="button">Aik chota sa Python program banao</button>
    <button class="chip" type="button">Darzi Pro ke liye naya feature socho</button>
    <button class="chip" type="button">Mujhe JavaScript samjhao</button>
    <button class="chip" type="button">Aik Python file banao jo hisaab rakhe</button>
    <button class="chip" type="button">Aik Python program banao jo 1 se 10 tak ginti print kare</button>
  </div>
  <form id="f"><div id="filebar"></div><div class="wrap">
    <button id="attach" type="button" title="File attach karo — code samjhao ya fix karwao">📎</button>
    <input id="fileIn" type="file" accept=".txt,.md,.py,.js,.jsx,.ts,.tsx,.html,.htm,.css,.json,.java,.c,.cpp,.h,.cs,.php,.rb,.go,.rs,.sql,.xml,.yml,.yaml,.toml,.ini,.cfg,.bat,.sh,.ps1,.csv,.log" style="display:none">
    <button id="mic" type="button" title="Bol kar likho">🎙</button>
    <input id="q" placeholder="Yahan likho… ya mic dabao aur bolo" autocomplete="off" autofocus>
    <button id="stopBtn" type="button" title="Jawab rok do">⏹ Ruko</button>
    <button id="send" type="submit">Bhejo ➤</button>
  </div><div class="hint">Enter dabao bhejne ke liye • 🎙 bolo • 📎 file attach kar ke code samjhao/fix karwao • ▶ Python code ke neeche se code chala kar test karo • 💾 file save karo • Chat yaad rehti hai</div></form>
</main>
<div id="settingsModal"><div class="sbox">
  <h2>⚙ Settings — API Key</h2>
  <p class="sub">API key lagao to jawab internet se <b>tez</b> aayega. Ollama ho to offline bhi chalega.
  Key sirf is computer par save hoti hai — chat me ya kisi ko kabhi mat bhejna.</p>
  <label>Jawab kahan se aaye? (Mode)</label>
  <select id="setMode">
    <option value="auto">Auto — API key ho to pehle online tez, fail ho to Ollama offline</option>
    <option value="online">Online API — hamesha tez jawab (internet lazmi)</option>
    <option value="ollama">Ollama Offline — hamesha laptop ke andar, internet nahi</option>
  </select>
  <label>Online service (Provider)</label>
  <select id="setProvider">
    <option value="bytez">Bytez — aik key, bohat sare models</option>
    <option value="gemini">Gemini (Google) — free key, tez</option>
  </select>
  <div class="note" id="keyHelp"></div>
  <label>Model ka naam</label>
  <input type="text" id="setModel" name="sr-model" autocomplete="off" spellcheck="false">
  <div class="note">Samajh na aaye to yehi rehne do. Model ghalat ho to error me pata chal jayega, yahan badal lena.</div>
  <label>API Key (sirf yahan lagao, chat me kabhi nahi)</label>
  <input type="password" id="setKey" name="sr-api-key" placeholder="Key yahan paste karo" autocomplete="new-password" data-lpignore="true" spellcheck="false">
  <div id="keyState"></div>
  <div class="note">Key is computer ki <b>sr-settings.json</b> file me save hoti hai. Ye file kisi ko mat bhejna aur GitHub par mat dalna. Khali choro to purani key waisi hi rahegi.</div>
  <div class="sbtns">
    <button id="setSave" type="button">💾 Save Karo</button>
    <button id="setTest" type="button" class="ghost">🧪 Key Test Karo</button>
    <button id="setDelete" type="button" class="danger">🗑 Key Hatao</button>
    <button id="setClose" type="button" class="ghost">Band Karo</button>
  </div>
</div></div>
<div id="toast"></div>
<script>
const chat=document.getElementById('chat'),statusEl=document.getElementById('status'),
dot=document.getElementById('dot'),modelEl=document.getElementById('model');
let history=[];
const MEM_KEY='srAssistantChatV1';
function saveMem(){try{let h=history.slice(-40);
  let t=JSON.stringify(h);
  while(t.length>450000&&h.length>2){h=h.slice(2);t=JSON.stringify(h);}
  localStorage.setItem(MEM_KEY,t);}catch(e){}}
function loadMem(){try{const h=JSON.parse(localStorage.getItem(MEM_KEY)||'[]');
  if(Array.isArray(h))history=h.filter(m=>m&&m.role&&m.content);}catch(e){history=[];}}
loadMem();
// ---- Jawab formatting: headings, numbering, bold, code (safe escaping) ----
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function inline(t){
  return t.replace(/`([^`]+)`/g,'<code>$1</code>')
          .replace(/\\*\\*([^*]+)\\*\\*/g,'<strong>$1</strong>');
}
function renderMd(text){
  const lines=esc(text).split('\\n');let html='',list=null,para=[];
  const flushPara=()=>{if(para.length){html+='<p>'+para.map(inline).join('<br>')+'</p>';para=[];}};
  const closeList=()=>{if(list){html+='</'+list+'>';list=null;}};
  for(let i=0;i<lines.length;i++){
    const line=lines[i].trim();
    if(line.startsWith('```')){
      flushPara();closeList();let code=[];
      const lang=line.slice(3).trim().toLowerCase().replace(/[^a-z0-9+#]/g,'');
      for(i++;i<lines.length&&!lines[i].trim().startsWith('```');i++)code.push(lines[i]);
      html+='<pre data-lang="'+lang+'"><code>'+code.join('\\n')+'</code></pre>';continue;
    }
    const h=line.match(/^(#{1,3})\\s+(.*)$/);
    if(h){flushPara();closeList();const n=h[1].length;
      html+='<h'+n+'>'+inline(h[2])+'</h'+n+'>';continue;}
    const num=line.match(/^\\d+[.)]\\s+(.*)$/);
    const bul=line.match(/^[-*•]\\s+(.*)$/);
    if(num||bul){flushPara();const tag=num?'ol':'ul';
      if(list!==tag){closeList();html+='<'+tag+'>';list=tag;}
      html+='<li>'+inline((num||bul)[1])+'</li>';continue;}
    if(!line){flushPara();closeList();continue;}
    closeList();para.push(line);
  }
  flushPara();closeList();return html;
}
function row(cls,who){const r=document.createElement('div');r.className='row '+cls;
  const a=document.createElement('div');a.className='avatar';a.textContent=who;
  const m=document.createElement('div');m.className='msg';
  r.appendChild(a);r.appendChild(m);chat.appendChild(r);
  chat.scrollTop=chat.scrollHeight;return m}
let toastTimer=null;
function toast(text,bad){
  const t=document.getElementById('toast');
  t.textContent=text;t.className='show'+(bad?' bad':'');
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>{t.className='';},4200);
}
const LANG_EXT={python:'py',py:'py',javascript:'js',js:'js',jsx:'jsx',
  html:'html',css:'css',json:'json',java:'java',c:'c','c++':'cpp',cpp:'cpp',
  'c#':'cs',cs:'cs',php:'php',sql:'sql',bash:'bat',bat:'bat',text:'txt',txt:'txt',markdown:'md',md:'md'};
function guessName(lang,code){
  let ext=LANG_EXT[lang]||'';
  if(!ext){
    if(/<html|<!doctype/i.test(code))ext='html';
    else if(/def |import |print\\(/.test(code))ext='py';
    else if(/function |const |console\\.log/.test(code))ext='js';
    else ext='txt';
  }
  return 'code.'+ext;
}
async function saveFile(suggested,content,btn){
  const name=prompt('File ka naam likho. File is folder me save hogi: sr-files',suggested);
  if(name===null)return;
  if(!name.trim()){toast('File ka naam khali hai. Naam likh kar dobara try karo.',true);return;}
  if(btn)btn.disabled=true;
  try{
    const r=await fetch('/api/save-file',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({filename:name.trim(),content:content})});
    const d=await r.json();
    if(d.error)toast(d.error,true);
    else toast('✅ File save ho gayi: sr-files\\\\'+d.filename);
  }catch(err){toast('File save nahi hui: '+err.message,true);}
  if(btn)btn.disabled=false;
}
async function runCode(code,btn,out){
  if(!confirm('Ye Python code tumhare computer par chalega.\\nSirf tab chalao jab code par bharosa ho.\\n\\nChalaoon?'))return;
  btn.disabled=true;const old=btn.textContent;btn.textContent='⏳ Chal raha hai…';
  out.style.display='block';out.className='runout ok';out.innerHTML='';
  const t0=document.createElement('div');t0.className='rt';
  t0.textContent='⏳ Code chal raha hai, zara ruko…';out.appendChild(t0);
  try{
    const r=await fetch('/api/run-python',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({code:code})});
    const d=await r.json();
    out.innerHTML='';
    const title=document.createElement('div');title.className='rt';
    if(d.error){
      out.className='runout bad';
      title.textContent='🛑 Code nahi chalaya gaya';
      const p=document.createElement('div');p.className='hint2';p.textContent=d.error;
      out.appendChild(title);out.appendChild(p);
    }else{
      out.className='runout '+(d.ok?'ok':'bad');
      title.textContent=d.timed_out
        ?'⏰ Code ruk gaya — 10 second se zyada laga (shayad hamesha chalne wala loop hai)'
        :(d.ok?'✅ Code chal gaya'+(d.seconds?' ('+d.seconds+' second)':'')
              :'❌ Code me error aaya');
      out.appendChild(title);
      const body=((d.output||'')+(d.error_output?'\\n'+d.error_output:'')).trim();
      const pre=document.createElement('pre');
      pre.textContent=body||'(program chal gaya, kuch print nahi hua)';
      out.appendChild(pre);
      if(d.hint){const h=document.createElement('div');h.className='hint2';
        h.textContent=d.hint;out.appendChild(h);}
      if(!d.ok){
        const fix=document.createElement('button');fix.type='button';fix.className='abtn';
        fix.textContent='🤖 Error Fix Karwao';
        fix.addEventListener('click',()=>{
          send('Is Python code me error aaya hai. Ghalti batao aur pura theek code do:\\n\\n```python\\n'
            +code.slice(0,4000)+'\\n```\\n\\nError ye aaya:\\n'+body.slice(0,2000));
        });
        out.appendChild(fix);
      }
    }
  }catch(err){
    out.className='runout bad';out.innerHTML='';
    const title=document.createElement('div');title.className='rt';
    title.textContent='❌ Code nahi chala: '+err.message;out.appendChild(title);
  }
  btn.disabled=false;btn.textContent=old;
  chat.scrollTop=chat.scrollHeight;
}
function attachActions(m,raw){
  m.querySelectorAll('pre').forEach(pre=>{
    const codeEl=pre.querySelector('code');
    const code=codeEl?codeEl.textContent:'';
    if(!code.trim())return;
    const lang=(pre.dataset.lang||'').toLowerCase();
    const isPython=(lang==='python'||lang==='py')
      ||(!lang&&guessName('',code)==='code.py');
    const bar=document.createElement('div');bar.className='codebar';
    const out=document.createElement('div');out.className='runout ok';
    out.style.display='none';
    if(isPython){
      const rb=document.createElement('button');rb.type='button';
      rb.className='abtn run';rb.textContent='▶ Code Chalao / Test Karo';
      rb.addEventListener('click',()=>runCode(code,rb,out));
      bar.appendChild(rb);
    }
    const b=document.createElement('button');b.type='button';b.className='abtn';
    b.textContent='⬇ Code Save Karo';
    b.addEventListener('click',()=>saveFile(guessName(pre.dataset.lang||'',code),code,b));
    bar.appendChild(b);
    pre.parentNode.insertBefore(bar,pre.nextSibling);
    bar.parentNode.insertBefore(out,bar.nextSibling);
  });
  const bar=document.createElement('div');bar.className='actions';
  const copyB=document.createElement('button');copyB.type='button';copyB.className='abtn';
  copyB.textContent='📋 Copy';
  copyB.addEventListener('click',async()=>{
    try{await navigator.clipboard.writeText(raw);toast('✅ Copy ho gaya. Jahan chaho paste kar do.');}
    catch(e){toast('Copy nahi hua. Jawab select kar ke khud copy kar lo.',true);}
  });
  const saveB=document.createElement('button');saveB.type='button';saveB.className='abtn';
  saveB.textContent='💾 Jawab File Me Save';
  saveB.addEventListener('click',()=>saveFile('jawab.txt',raw,saveB));
  bar.appendChild(copyB);bar.appendChild(saveB);m.appendChild(bar);
}
function add(text,cls,fname,noActions){const m=row(cls==='me'?'me':'bot',cls==='me'?'S':'SR');
  if(cls==='err'){m.classList.add('err');m.textContent=text;}
  else if(cls==='bot'){m.classList.add('md');m.innerHTML=renderMd(text);
    if(!noActions)attachActions(m,text);}
  else m.textContent=text;
  if(fname){const f=document.createElement('span');f.className='fname';
    f.textContent='📄 File: '+fname;m.appendChild(f);}
  chat.scrollTop=chat.scrollHeight;return m}
function restoreChat(){
  for(const m of history){
    if(m.role==='user'){
      const fm=m.content.match(/\\n\\n--- File: (.+?) ---\\n/);
      const q=fm?m.content.slice(0,fm.index):m.content;
      add(q,'me',fm?fm[1]:null);
    }else if(m.role==='assistant')add(m.content,'bot');
  }
}
let firstStatus=true;
async function refreshStatus(){
  try{
    const s=await (await fetch('/api/status')).json();
    statusEl.textContent=s.ok?'Tayyar hai':'Setup baqi hai';
    dot.className='dot '+(s.ok?'ok':'bad');
    modelEl.textContent=s.message||'';
    const pill=document.getElementById('modePill');
    if(pill)pill.textContent=s.engine==='online'?'● ONLINE API • TEZ'
      :(s.engine==='ollama'?'● OFFLINE • OLLAMA':'● LOCAL');
    if(firstStatus){
      firstStatus=false;restoreChat();
      if(s.ok){if(!history.length)add('Assalam-o-Alaikum Shahid! Main SR Assistant hun — tumhara apna assistant, sirf tumhare computer par. Kuch bhi poochho, code bhi banwa sakte ho. ⚙ Settings me API key lagao to jawab internet se tez aayega, Ollama ho to offline bhi chalega. 📎 File attach kar ke code samjhao/fix karwao, ▶ Code Chalao se test karo, 💾 file save karo. Jawab lafz ba lafz aata hai.','bot',null,true);}
      else add(s.help,'err');
    }
    return s;
  }catch(e){statusEl.textContent='Server se rabta nahi';dot.className='dot bad';}
}
refreshStatus();
let attached=null;
let streamAbort=null;
document.getElementById('stopBtn').addEventListener('click',()=>{
  if(streamAbort)streamAbort.abort();
});
async function send(text){
  const btn=document.getElementById('send'),q=document.getElementById('q');
  let content=text,fname=null;
  if(attached){
    fname=attached.name;
    content=text+'\\n\\n--- File: '+attached.name+' ---\\n```\\n'+attached.content+
      '\\n```\\n--- File khatam ---\\nUpar wali file ko parh kar mere sawal ka jawab do. Code ho to samjhao, ghalti ho to fix kar ke dikhao.';
    attached=null;showFileBar();
  }
  add(text,'me',fname);history.push({role:'user',content:content});saveMem();
  btn.disabled=true;
  const stopBtn=document.getElementById('stopBtn');
  stopBtn.style.display='block';
  const wait=row('bot','SR');wait.innerHTML='<span class="typing"><i></i><i></i><i></i></span>';
  chat.scrollTop=chat.scrollHeight;
  // Streaming: jawab lafz ba lafz aata hai. Server har tukra (chunk)
  // aik line me bhejta hai; hum jod kar foran screen par dikhate hain,
  // is liye pura jawab banne ka wait nahi karna parta.
  let full='',gotError=null,stopped=false,lastDraw=0;
  streamAbort=new AbortController();
  const draw=(force)=>{
    const now=Date.now();
    if(!force&&now-lastDraw<60)return;  // har 60ms se zyada redraw nahi
    lastDraw=now;
    const nearBottom=chat.scrollHeight-chat.scrollTop-chat.clientHeight<160;
    wait.classList.add('md','streaming');
    wait.innerHTML=renderMd(full);
    if(nearBottom)chat.scrollTop=chat.scrollHeight;
  };
  try{
    const r=await fetch('/api/chat-stream',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({messages:history}),signal:streamAbort.signal});
    if(!r.ok||!r.body)throw new Error('Server se jawab nahi aaya');
    const reader=r.body.getReader(),decoder=new TextDecoder();
    let buf='';
    while(true){
      const part=await reader.read();
      if(part.done)break;
      buf+=decoder.decode(part.value,{stream:true});
      let nl;
      while((nl=buf.indexOf('\\n'))>=0){
        const line=buf.slice(0,nl).trim();buf=buf.slice(nl+1);
        if(!line)continue;
        let d;try{d=JSON.parse(line);}catch(e){continue;}
        if(d.error){gotError=d.error;}
        else if(d.chunk){full+=d.chunk;draw(false);}
      }
    }
    if(buf.trim()){try{const d=JSON.parse(buf.trim());
      if(d.error)gotError=d.error;else if(d.chunk)full+=d.chunk;}catch(e){}}
  }catch(err){
    if(err&&err.name==='AbortError')stopped=true;
    else if(!full)gotError='Error: '+err.message;
  }
  wait.classList.remove('streaming');
  stopBtn.style.display='none';streamAbort=null;
  if(gotError&&!full){wait.classList.add('err');wait.textContent=gotError;}
  else{
    if(!full.trim())full='(khali jawab aaya)';
    if(stopped)full+='\\n\\n_(jawab yahin rok diya gaya)_';
    wait.classList.add('md');wait.innerHTML=renderMd(full);
    attachActions(wait,full);
    history.push({role:'assistant',content:full});saveMem();
    if(!stopped)speak(full.replace(/[#*`]/g,''));
  }
  btn.disabled=false;q.focus();chat.scrollTop=chat.scrollHeight;
}
document.getElementById('f').addEventListener('submit',e=>{
  e.preventDefault();const q=document.getElementById('q');
  let text=q.value.trim();
  if(!text&&attached)text='Is file ko samjhao, aur agar koi ghalti ho to fix kar ke batao.';
  if(!text)return;q.value='';send(text);});

// ---- File attach: code/text file parh kar sawal ke sath bhejo ----
const MAX_FILE=200*1024;
const fileIn=document.getElementById('fileIn'),filebar=document.getElementById('filebar');
function showFileBar(){
  if(!attached){filebar.style.display='none';filebar.innerHTML='';return;}
  filebar.style.display='block';filebar.innerHTML='';
  const chip=document.createElement('span');chip.className='fchip';
  const label=document.createElement('span');
  label.textContent='📄 '+attached.name+' ('+Math.max(1,Math.round(attached.size/1024))+' KB) — sawal likh kar Bhejo dabao';
  const x=document.createElement('button');x.type='button';x.textContent='✕ Hatao';
  x.addEventListener('click',()=>{attached=null;showFileBar();});
  chip.appendChild(label);chip.appendChild(x);filebar.appendChild(chip);
}
document.getElementById('attach').addEventListener('click',()=>fileIn.click());
fileIn.addEventListener('change',()=>{
  const f=fileIn.files&&fileIn.files[0];fileIn.value='';
  if(!f)return;
  if(f.size>MAX_FILE){
    add('Ye file bohat bari hai ('+Math.round(f.size/1024)+' KB). Sirf 200 KB tak ki text/code file attach hoti hai. Choti file chuno, ya file ka zaroori hissa copy kar ke bhej do.','err');
    return;
  }
  const reader=new FileReader();
  reader.onload=()=>{
    const text=String(reader.result||'');
    if(text.indexOf('\\u0000')>=0){
      add('Ye file text/code wali nahi lagti (photo ya program file hai). .py, .js, .html, .txt jaisi file attach karo.','err');
      return;
    }
    attached={name:f.name,size:f.size,content:text};
    showFileBar();
    document.getElementById('q').focus();
  };
  reader.onerror=()=>add('File parh nahi saki. Dobara try karo.','err');
  reader.readAsText(f);
});

// ---- Settings: mode, provider, model, API key ----
// Key browser ko kabhi wapis nahi milti — server sirf batata hai
// key lagi hai ya nahi. Key sirf is computer par save hoti hai.
const setModal=document.getElementById('settingsModal');
let setData=null;
function fillSettings(){
  if(!setData)return;
  document.getElementById('setMode').value=setData.mode;
  const prov=document.getElementById('setProvider').value;
  const p=setData.providers[prov];
  document.getElementById('setModel').value=p.model;
  document.getElementById('setKey').value='';
  document.getElementById('keyHelp').textContent='Key kahan se milegi: '+p.key_help;
  const ks=document.getElementById('keyState');
  ks.textContent=p.has_key?'✅ Is service ki key lagi hui hai. Nayi key likho to purani badal jayegi.'
    :'❌ Is service ki key abhi nahi lagi.';
  ks.className=p.has_key?'ok':'no';
}
async function openSettings(){
  try{
    setData=await (await fetch('/api/settings')).json();
    document.getElementById('setProvider').value=setData.provider;
    fillSettings();setModal.classList.add('open');
  }catch(e){toast('Settings nahi khuli: '+e.message,true);}
}
document.getElementById('settingsBtn').addEventListener('click',openSettings);
document.getElementById('setProvider').addEventListener('change',fillSettings);
document.getElementById('setClose').addEventListener('click',()=>setModal.classList.remove('open'));
setModal.addEventListener('click',e=>{if(e.target===setModal)setModal.classList.remove('open');});
async function postSettings(body,okText){
  const r=await fetch('/api/settings',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json();
  if(d.error){toast(d.error,true);return null;}
  setData=d.settings;
  document.getElementById('setProvider').value=setData.provider;
  fillSettings();refreshStatus();
  if(okText)toast(okText);
  return d;
}
document.getElementById('setSave').addEventListener('click',async()=>{
  const btn=document.getElementById('setSave');btn.disabled=true;
  try{await postSettings({
    mode:document.getElementById('setMode').value,
    provider:document.getElementById('setProvider').value,
    model:document.getElementById('setModel').value.trim(),
    api_key:document.getElementById('setKey').value.trim(),
  },'✅ Settings save ho gayi. Ab sawal bhej kar dekho.');}
  catch(e){toast('Save nahi hua: '+e.message,true);}
  btn.disabled=false;
});
document.getElementById('setTest').addEventListener('click',async()=>{
  const btn=document.getElementById('setTest');btn.disabled=true;
  const old=btn.textContent;btn.textContent='🧪 Test ho raha hai…';
  try{
    // Pehle jo likha hai wo save karo, phir key test karo.
    const saved=await postSettings({
      mode:document.getElementById('setMode').value,
      provider:document.getElementById('setProvider').value,
      model:document.getElementById('setModel').value.trim(),
      api_key:document.getElementById('setKey').value.trim(),
    });
    if(saved){
      const r=await fetch('/api/settings/test',{method:'POST',
        headers:{'Content-Type':'application/json'},body:'{}'});
      const d=await r.json();
      toast(d.error||d.message,!!d.error);
    }
  }catch(e){toast('Test nahi hua: '+e.message,true);}
  btn.disabled=false;btn.textContent=old;
});
document.getElementById('setDelete').addEventListener('click',async()=>{
  if(!confirm('Is service ki API key hata dun? Phir online jawab nahi aayega, Ollama offline chalega.'))return;
  try{await postSettings({delete_key:document.getElementById('setProvider').value},
    '🗑 Key hata di gayi.');}
  catch(e){toast('Key nahi hati: '+e.message,true);}
});

// ---- Update: GitHub se naya version ----
document.getElementById('updateBtn').addEventListener('click',async()=>{
  const btn=document.getElementById('updateBtn');btn.disabled=true;
  const old=btn.textContent;btn.textContent='🔄 Check kar raha hun…';
  try{
    const r=await fetch('/api/check-update');const d=await r.json();
    if(d.error){toast(d.error,true);return;}
    if(!d.update_available){toast('✅ Tum pehle hi sab se naye version (v'+d.current+') par ho.');return;}
    if(!confirm('Naya version v'+d.latest+' mil gaya hai (tum v'+d.current+' par ho).\\n\\nUpdate karun? Purani files ka backup sr-backup folder me ban jayega, tumhari chat aur sr-files ko kuch nahi hoga.'))return;
    btn.textContent='⬇ Download ho raha hai…';
    const r2=await fetch('/api/update',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    const d2=await r2.json();
    if(d2.error){toast(d2.error,true);return;}
    add('✅ Update ho gaya — v'+d2.version+' download ho gaya hai.\\n\\nAb ye karo:\\n1. Kaali window (Command Prompt) band karo.\\n2. START.bat dobara chalao.\\n\\nNaya version chal jayega. Tumhari chat aur sr-files waisi ki waisi rahengi.','bot',null,true);
    toast('✅ Update ho gaya. START.bat dobara chalao.');
  }catch(err){toast('Update check nahi hua: '+err.message,true);}
  finally{btn.disabled=false;btn.textContent=old;}
});

// ---- Chat saaf ----
document.getElementById('clearBtn').addEventListener('click',()=>{
  if(!history.length){add('Chat pehle hi saaf hai, Shahid.','bot',null,true);return;}
  if(!confirm('Puri chat saaf kar dun? Yaad wali chat bhi mit jayegi.'))return;
  history=[];attached=null;showFileBar();
  try{localStorage.removeItem(MEM_KEY);}catch(e){}
  chat.innerHTML='';
  add('Chat saaf ho gayi. Nayi baat shuru karo, Shahid.','bot',null,true);
});

// ---- Voice: bolna (mic) + sunna (speaker) ----
let voiceLang='ur-PK', speakOn=false, listening=false, rec=null;
const micBtn=document.getElementById('mic'),langBtn=document.getElementById('langBtn'),spkBtn=document.getElementById('spkBtn');
langBtn.addEventListener('click',()=>{
  voiceLang=voiceLang==='ur-PK'?'en-US':'ur-PK';
  langBtn.textContent=voiceLang==='ur-PK'?'🎙 Urdu':'🎙 English';
});
spkBtn.addEventListener('click',()=>{
  speakOn=!speakOn;
  spkBtn.textContent=speakOn?'🔊 Sunna: On':'🔇 Sunna: Band';
  spkBtn.classList.toggle('on',speakOn);
  if(!speakOn&&window.speechSynthesis)speechSynthesis.cancel();
  if(speakOn)speak(voiceLang==='ur-PK'?'Theek hai Shahid, ab main jawab bol kar bhi dunga.':'Okay Shahid, now I will speak my replies too.');
});
function speak(text){
  if(!speakOn||!window.speechSynthesis)return;
  speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);
  const voices=speechSynthesis.getVoices();
  const ur=voices.find(v=>/^ur/i.test(v.lang));
  const en=voices.find(v=>/^en/i.test(v.lang));
  if(ur){u.voice=ur;u.lang=ur.lang;}
  else if(en){u.voice=en;u.lang=en.lang;}
  else u.lang=voiceLang;
  u.rate=0.98;
  speechSynthesis.speak(u);
}
if(window.speechSynthesis)speechSynthesis.onvoiceschanged=()=>{};
micBtn.addEventListener('click',()=>{
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){add('Is browser me bol kar likhna nahi chalta. Google Chrome kholo aur wahan mic dabao. Likh kar bhejna yahan bhi chalega.','err');return;}
  if(listening&&rec){rec.stop();return;}
  rec=new SR();
  rec.lang=voiceLang;rec.interimResults=true;rec.continuous=false;
  const q=document.getElementById('q');
  rec.onstart=()=>{listening=true;micBtn.classList.add('listening');micBtn.textContent='⏹';q.placeholder='Sun raha hun… bolo';};
  rec.onresult=e=>{
    let text='';
    for(const r of e.results)text+=r[0].transcript;
    q.value=text;
    if(e.results[e.results.length-1].isFinal&&text.trim()){
      const t=text.trim();q.value='';send(t);
    }
  };
  rec.onerror=e=>{
    if(e.error==='not-allowed')add('Mic ki ijazat nahi mili. Browser me address bar ke pas mic ko Allow karo, phir dobara dabao.','err');
    else if(e.error==='no-speech')add('Awaz nahi suni. Mic ke qareeb bol kar dobara try karo.','err');
    else if(e.error==='network')add('Bol kar likhne ke liye Chrome ko internet chahiye hota hai. Internet on kar ke dobara try karo, ya likh kar bhej do.','err');
    else add('Mic error: '+e.error,'err');
  };
  rec.onend=()=>{listening=false;micBtn.classList.remove('listening');micBtn.textContent='🎙';q.placeholder='Yahan likho… ya mic dabao aur bolo';};
  try{rec.start();}catch(err){add('Mic start nahi hua: '+err.message,'err');}
});
document.querySelectorAll('.chip').forEach(c=>c.addEventListener('click',()=>send(c.textContent)));
</script></body></html>
"""

HELP = (
    "Abhi jawab ka koi rasta tayyar nahi. Do options hain:\n\n"
    "OPTION 1 — Online tez jawab (API key):\n"
    "1. Upar ⚙ Settings dabao.\n"
    "2. Bytez ya Gemini chuno, wahan likha hai key kahan se milegi (free).\n"
    "3. Key paste kar ke Save Karo, phir 🧪 Key Test Karo.\n"
    "Key sirf is computer par rehti hai, chat me kabhi mat bhejna.\n\n"
    "OPTION 2 — Offline jawab (Ollama):\n"
    "1. ollama.com se Ollama download kar ke install karo (Windows wala).\n"
    "2. Command Prompt kholo aur likho:  ollama pull qwen2.5-coder:3b\n"
    "   (model taqreeban 2 GB hai, aik dafa download hoga, phir offline chalega)\n"
    "3. Download mukammal ho to START.bat dobara chalao."
)


def ollama_models():
    """Installed model names, ya None agar Ollama band hai."""
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        return [m.get("name", "") for m in data.get("models", [])]
    except Exception:
        return None


def pick_model():
    names = ollama_models()
    if names is None:
        return None, "Ollama chal nahi raha."
    for want in MODELS:
        for have in names:
            if have == want or have.startswith(want.split(":")[0]):
                return have, "Model tayyar hai: " + have
    return None, "Model download nahi hua."


# ------------------------------------------------------------------
# Settings + online API (Bytez / Gemini)
# Key sirf sr-settings.json me rehti hai, browser ko kabhi wapis
# nahi bheji jati — sirf "key lagi hai ya nahi" bataya jata hai.
# ------------------------------------------------------------------
def _clean_key(key):
    """Paste ki hui key saaf karo: aas paas ke quote / Bearer hatao."""
    k = str(key or "").strip().strip('"').strip("'").strip()
    if k.lower().startswith("bearer "):
        k = k[7:].strip()
    return re.sub(r"\s+", "", k)


def _key_format_problem(provider, key):
    """Ghalat service ki key lagi ho to saaf wajah, warna None.

    Gemini ki key AQ. (nayi) ya AIza (purani) se shuru hoti hai.
    Bytez ki key aisi nahi hoti — agar Bytez wali jagah AQ./AIza
    wali key hai to wo Gemini ki hai, aur ulta bhi.
    """
    if not key:
        return None
    google_like = key.startswith("AQ.") or key.startswith("AIza")
    if provider == "gemini" and not google_like:
        return ("Gemini wali jagah doosri service ki key lagi lagti hai — "
                "Gemini ki key AQ. ya AIza se shuru hoti hai. Ya to "
                "Provider Bytez chuno, ya Google AI Studio se Gemini "
                "ki key lagao.")
    if provider == "bytez" and google_like:
        return ("Bytez wali jagah Gemini ki key lagi lagti hai (AQ./AIza "
                "se shuru hoti hai). Ya to Provider Gemini chuno, ya "
                "bytez.com/api se Bytez ki key lagao.")
    return None


def load_settings():
    s = {"mode": "auto", "provider": "bytez", "models": {}, "api_keys": {}}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if data.get("mode") in ("auto", "online", "ollama"):
                s["mode"] = data["mode"]
            if data.get("provider") in ONLINE_PROVIDERS:
                s["provider"] = data["provider"]
            if isinstance(data.get("models"), dict):
                s["models"] = {k: str(v)[:120] for k, v in data["models"].items()
                               if k in ONLINE_PROVIDERS and str(v).strip()}
            if isinstance(data.get("api_keys"), dict):
                s["api_keys"] = {k: str(v).strip() for k, v in data["api_keys"].items()
                                 if k in ONLINE_PROVIDERS and str(v).strip()}
            # v7 migration: v6 ka default Bytez model live par nahi
            # mila tha. Agar wahi naam save hai to hata do, taake
            # naya default lage — warna purana naam hi chalta rahega.
            if s["models"].get("bytez") == "Qwen/Qwen3-4B":
                s["models"].pop("bytez", None)
            # v8 migration: gemini-3.5-flash deprecated, 3.7 bhi
            # route hota hai — save naam hatao, naya default lagega.
            if s["models"].get("gemini") in ("gemini-3.5-flash",
                                             "gemini-3.7-flash"):
                s["models"].pop("gemini", None)
            s["api_keys"] = {k: _clean_key(v)
                             for k, v in s["api_keys"].items()}
    except Exception:
        pass  # file na ho / kharab ho to default settings, crash kabhi nahi
    return s


def save_settings(s):
    tmp = SETTINGS_FILE + ".new"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    os.replace(tmp, SETTINGS_FILE)
    try:
        os.chmod(SETTINGS_FILE, 0o600)  # sirf apna user parh sake (Windows par asar kam)
    except Exception:
        pass


def public_settings(s):
    """Browser ko bhejne wali settings — key kabhi shamil nahi."""
    return {
        "mode": s["mode"], "provider": s["provider"],
        "providers": {
            name: {
                "label": p["label"], "key_help": p["key_help"],
                "model": s["models"].get(name) or p["default_model"],
                "has_key": bool(s["api_keys"].get(name)),
            } for name, p in ONLINE_PROVIDERS.items()
        },
    }


def update_settings(data):
    """Settings save karo. (public_settings, None) ya (None, friendly error)."""
    s = load_settings()
    if data.get("delete_key") in ONLINE_PROVIDERS:
        s["api_keys"].pop(data["delete_key"], None)
        try:
            save_settings(s)
        except Exception:
            return None, "Settings save nahi hui. Folder ki ijazat check karo."
        return public_settings(s), None
    mode = data.get("mode")
    provider = data.get("provider")
    if mode not in ("auto", "online", "ollama"):
        return None, "Mode theek chuno: Auto, Online API, ya Ollama Offline."
    if provider not in ONLINE_PROVIDERS:
        return None, "Service theek chuno: Bytez ya Gemini."
    model = str(data.get("model") or "").strip()
    if len(model) > 120 or any(c in model for c in " \t\r\n<>\"'"):
        return None, "Model ka naam theek nahi lagta. Maslan: " + ONLINE_PROVIDERS[provider]["default_model"]
    key = _clean_key(data.get("api_key"))
    if key and any(c in key for c in "•●*…"):
        return None, ("Ye adhoori (masked) key hai — dots wali copy nahi chalegi. "
                      "Key wali site par key par click kar ke Copy key se poori key copy karo.")
    if key and (len(key) < 8 or len(key) > 300):
        return None, "API key theek nahi lagti — poori key copy kar ke paste karo."
    problem = _key_format_problem(provider, key)
    if problem:
        return None, problem
    s["mode"] = mode
    s["provider"] = provider
    if model:
        s["models"][provider] = model
    if key:  # khali key = purani key waisi hi rahegi
        s["api_keys"][provider] = key
    try:
        save_settings(s)
    except Exception:
        return None, "Settings save nahi hui. Folder ki ijazat check karo."
    return public_settings(s), None


def online_target(s):
    """(provider, model, key) ya (None, wajah, None) agar key nahi lagi."""
    provider = s["provider"]
    key = s["api_keys"].get(provider, "")
    if not key:
        return None, ONLINE_PROVIDERS[provider]["label"] + " ki API key nahi lagi.", None
    problem = _key_format_problem(provider, key)
    if problem:
        return None, problem, None
    model = s["models"].get(provider) or ONLINE_PROVIDERS[provider]["default_model"]
    return provider, model, key


def engine_status():
    """Abhi jawab kis raste se aayega? Status screen ke liye."""
    s = load_settings()
    provider, model_or_why, key = online_target(s)
    ollama_model, ollama_msg = (None, "")
    if s["mode"] in ("auto", "ollama"):
        ollama_model, ollama_msg = pick_model()
    label = ONLINE_PROVIDERS[s["provider"]]["label"]
    if s["mode"] == "online":
        if provider:
            return {"ok": True, "engine": "online", "model": model_or_why,
                    "message": "Online API (%s) — tez jawab\nModel: %s" % (label, model_or_why)}
        return {"ok": False, "engine": None, "model": None, "message": model_or_why}
    if s["mode"] == "ollama":
        if ollama_model:
            return {"ok": True, "engine": "ollama", "model": ollama_model,
                    "message": "Ollama offline\nModel: " + ollama_model}
        return {"ok": False, "engine": None, "model": None, "message": ollama_msg}
    # auto: Ollama ho to offline, na ho to online API
    if ollama_model:
        extra = ("\nAPI key bhi lagi hai — Settings me Online chuno to tez jawab milega."
                 if provider else
                 "\nTez jawab chahiye to ⚙ Settings me API key lagao.")
        return {"ok": True, "engine": "ollama", "model": ollama_model,
                "message": "Auto: Ollama offline chal raha hai\nModel: " + ollama_model + extra}
    if provider:
        return {"ok": True, "engine": "online", "model": model_or_why,
                "message": "Auto: Ollama nahi mila, online API (%s) chalegi — tez jawab\nModel: %s"
                           % (label, model_or_why)}
    return {"ok": False, "engine": None, "model": None,
            "message": ollama_msg + " " + model_or_why}


class EngineError(Exception):
    """Friendly Roman Urdu error, jo seedha Shahid ko dikhaya ja sakta hai."""


def _clean_messages(messages):
    out = [{"role": "system", "content": SYSTEM}]
    for m in (messages or [])[-12:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") \
                and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": m["content"][:30000]})
    return out


def stream_ollama(model, messages):
    """Ollama se lafz ba lafz tukre (chunks) do."""
    payload = json.dumps({"model": model, "stream": True,
                          "messages": _clean_messages(messages)}).encode("utf-8")
    req = urllib.request.Request(OLLAMA + "/api/chat", data=payload,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    out = json.loads(line)
                except Exception:
                    continue
                if out.get("error"):
                    raise EngineError("Ollama se jawab nahi aaya: " + str(out["error"]))
                chunk = (out.get("message") or {}).get("content", "")
                if chunk:
                    yield chunk
                if out.get("done"):
                    break
    except EngineError:
        raise
    except Exception:
        raise EngineError("Ollama se jawab nahi aaya — Ollama band ho gaya lagta hai. "
                          "START.bat dobara chalao, ya ⚙ Settings me Online API chuno.")


def _model_ids(payload):
    """Models list ke jawab se model naamon ki list nikalo.

    OpenAI wala jawab {"data": [{"id": ...}]} hota hai, Bytez ki
    apni list {"output": [{...}]} bhi ho sakti hai — dono sambhalo.
    """
    ids = []
    rows = []
    if isinstance(payload, dict):
        for key in ("data", "output", "models"):
            if isinstance(payload.get(key), list):
                rows = payload[key]
                break
    elif isinstance(payload, list):
        rows = payload
    for row in rows:
        if isinstance(row, str):
            ids.append(row)
        elif isinstance(row, dict):
            methods = row.get("supportedGenerationMethods")
            if isinstance(methods, list) and methods and \
                    "generateContent" not in methods:
                continue  # Gemini native list: sirf chat wale model
            for key in ("id", "modelId", "model_id", "name"):
                if isinstance(row.get(key), str) and row[key].strip():
                    mid = row[key].strip()
                    if mid.startswith("models/"):
                        mid = mid[len("models/"):]
                    ids.append(mid)
                    break
    return ids


def _pick_free_model(provider, ids, avoid=""):
    """List me se free chat model chuno (Bytez free: open model 7B tak).

    Pehle tajweez wale naam, phir Qwen instruct/coder chote model.
    Base/thinking/vision/audio/embedding aur 7B se bare model nahi.
    """
    if not ids:
        return None
    for want in ONLINE_PROVIDERS[provider].get("fallback_models", []):
        if want in ids and want != avoid:
            return want
    if provider == "gemini":
        bad_g = ("embedding", "image", "audio", "tts", "live",
                 "video", "veo", "imagen", "aqa", "vision")
        best_g, best_gs = None, -1
        for mid in ids:
            low = mid.lower()
            if mid == avoid or "gemini" not in low or \
                    any(b in low for b in bad_g):
                continue
            score = 0
            if "flash" in low:
                score += 40
            if "lite" in low:
                score -= 5
            ver = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
            if ver:
                score += float(ver.group(1)) * 10
            if score > best_gs:
                best_g, best_gs = mid, score
        return best_g
    bad = ("base", "thinking", "-vl", "vision", "audio", "embed",
           "rerank", "whisper", "tts", "image", "guard")
    best, best_score = None, -1
    for mid in ids:
        low = mid.lower()
        if mid == avoid or any(b in low for b in bad):
            continue
        if low.startswith(("openai/", "anthropic/", "google/",
                           "mistral/", "cohere/")):
            continue  # closed model: paid / alag provider-key chahiye
        size = re.search(r"(\d+(?:\.\d+)?)\s*b(?:\b|[-_/])", low)
        if size and float(size.group(1)) > 7:
            continue  # free plan ki had se bara
        score = 0
        if "qwen" in low:
            score += 40
        if "instruct" in low:
            score += 30
        if "coder" in low:
            score += 15
        if "chat" in low:
            score += 10
        if size:  # bara (had ke andar) model aam tor par behtar jawab
            score += float(size.group(1))
        if score > best_score:
            best, best_score = mid, score
    return best


def _auth_headers(provider, key):
    """Har service ka apna key header.

    Bytez: Authorization: Bearer. Gemini native: x-goog-api-key
    (nayi AQ. key Bearer wale raste par reject hoti hai).
    """
    if provider == "gemini":
        return {"x-goog-api-key": key, "User-Agent": "SR-Assistant"}
    return {"Authorization": "Bearer " + key,
            "User-Agent": "SR-Assistant"}


def _fetch_model_ids(provider, key):
    req = urllib.request.Request(
        ONLINE_PROVIDERS[provider]["models_url"],
        headers=_auth_headers(provider, key))
    with urllib.request.urlopen(req, timeout=60) as r:
        # Bytez ki list bohat bari ho sakti hai (lakhon model) —
        # 32 MB tak parho. JSON adhoora reh jaye to bhi naamon ko
        # text se nikaal lo, khali list par haar mat mano.
        raw = r.read(32 * 1024 * 1024).decode("utf-8", "replace")
    try:
        return _model_ids(json.loads(raw))
    except Exception:
        ids = re.findall(r'"id"\s*:\s*"([^"]+)"', raw)
        ids += [m[len("models/"):] for m in
                re.findall(r'"name"\s*:\s*"(models/[^"]+)"', raw)]
        return ids


def _remember_model(provider, model):
    """Khud chuna hua sahi model save kar lo, agli dafa wahi chale."""
    try:
        s = load_settings()
        s["models"][provider] = model
        save_settings(s)
    except Exception:
        pass  # save na ho to bhi jawab rukna nahi chahiye


def _error_detail(exc, key=""):
    """Service ke jawab se asal wajah ki choti si line nikalo.

    Key kabhi wapis na dikhao — jawab me aa bhi jaye to hata do.
    """
    try:
        raw = exc.read(65536).decode("utf-8", "replace")
    except Exception:
        return ""
    detail = ""
    try:
        data = json.loads(raw)
        err = data.get("error") if isinstance(data, dict) else None
        if isinstance(err, dict):
            detail = str(err.get("message") or err.get("status") or "")
            details = err.get("details")
            if isinstance(details, list):
                for d in details:
                    if isinstance(d, dict) and d.get("reason"):
                        detail += " (" + str(d["reason"]) + ")"
                        break
        elif isinstance(err, str):
            detail = err
        elif isinstance(data, dict):
            detail = str(data.get("message") or data.get("detail") or "")
    except Exception:
        detail = raw.strip()
    detail = re.sub(r"\s+", " ", detail).strip()[:220]
    if key and key in detail:
        detail = detail.replace(key, "***")
    return detail


def _online_error(provider, exc, key=""):
    label = ONLINE_PROVIDERS[provider]["label"]
    if isinstance(exc, urllib.error.HTTPError):
        code = exc.code
        detail = _error_detail(exc, key)
        err = _online_http_error(provider, code, detail)
        err.http_code = code  # retry wala hissa sirf 404 par chalega
        low = detail.lower()
        if "model" in low and ("not found" in low or
                               "does not exist" in low or
                               "not supported" in low or
                               "unknown model" in low):
            err.http_code = 404  # model badal kar retry ho sakta hai
        return err
    return EngineError(label + " tak internet nahi pahuncha. Internet check karo, "
                       "ya ⚙ Settings me Auto/Ollama chuno — offline chalega.")


def _online_http_error(provider, code, detail=""):
    label = ONLINE_PROVIDERS[provider]["label"]
    why = (" Asal wajah: " + detail) if detail else ""
    low = detail.lower()
    if code in (401, 403) or "api_key_invalid" in low or \
            "api key not valid" in low:
        extra = ""
        if provider == "gemini":
            extra = (" Nayi key AQ. se shuru hoti hai aur poori (53 "
                     "harf) copy karni hai — adhoori masked wali nahi "
                     "chalegi. Nayi key ko chalne me 1 minute bhi lag "
                     "sakta hai.")
            if "access_token_type_unsupported" in low:
                extra += (" Google kabhi kuch AQ. keys ko is error se "
                          "rok deta hai — AI Studio me NAYE project me "
                          "nayi key banao aur wahi lagao; purani key "
                          "dobara lagane se ye theek nahi hoga.")
        return EngineError(label + " ne key qabool nahi ki (error %d). "
                           "⚙ Settings me key dobara copy kar ke lagao — "
                           "poori key ho, space na ho.%s%s"
                           % (code, extra, why))
    if code == 429:
        return EngineError(label + " ki free limit khatam ho gayi hai. Thodi dair baad "
                           "try karo, ya ⚙ Settings me Auto/Ollama chuno — offline chalega." + why)
    if code == 404:
        return EngineError(label + " par ye model nahi mila, aur doosra "
                           "free model bhi nahi mila. ⚙ Settings me "
                           "🧪 Key Test dabao, ya model ka naam badal kar dekho: "
                           + ONLINE_PROVIDERS[provider]["default_model"] + why)
    return EngineError(label + " se jawab nahi aaya (error %d). Thodi dair baad "
                       "dobara try karo.%s" % (code, why))


def _gemini_payload(messages):
    """Gemini native body: systemInstruction + contents/parts."""
    contents = []
    for m in _clean_messages(messages)[1:]:  # pehla system hai
        role = "model" if m["role"] == "assistant" else "user"
        contents.append({"role": role,
                         "parts": [{"text": m["content"]}]})
    if not contents:
        contents = [{"role": "user", "parts": [{"text": "Assalam-o-Alaikum"}]}]
    return json.dumps({
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7,
                             "maxOutputTokens": 4096},
    }).encode("utf-8")


def _stream_online_once(provider, model, key, messages):
    """Online jawab lafz ba lafz (SSE tukre).

    Bytez: OpenAI-compatible /chat/completions, Bearer key.
    Gemini: Google native :streamGenerateContent?alt=sse,
    x-goog-api-key header — nayi AQ. key sirf isi raste chalti hai.
    Key kabhi screen/log me nahi aati.
    """
    if provider == "gemini":
        url = ONLINE_PROVIDERS[provider]["url"].format(model=model)
        payload = _gemini_payload(messages)
    else:
        url = ONLINE_PROVIDERS[provider]["url"]
        payload = json.dumps({"model": model, "stream": True,
                              "max_tokens": 2048,
                              "messages": _clean_messages(messages)}
                             ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    headers.update(_auth_headers(provider, key))
    req = urllib.request.Request(url, data=payload, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    out = json.loads(data)
                except Exception:
                    continue
                if not isinstance(out, dict):
                    continue
                if out.get("error"):
                    err = out["error"]
                    text = err.get("message") if isinstance(err, dict) else str(err)
                    if key and key in str(text):
                        text = str(text).replace(key, "***")
                    e = EngineError(ONLINE_PROVIDERS[provider]["label"]
                                    + " se jawab nahi aaya: " + str(text)[:300])
                    low = str(text).lower()
                    if "model" in low and ("not found" in low or
                                           "does not exist" in low or
                                           "not supported" in low):
                        e.http_code = 404  # khud model badal kar retry ho
                    raise e
                if provider == "gemini":
                    for cand in out.get("candidates") or []:
                        parts = ((cand.get("content") or {})
                                 .get("parts") or [])
                        for part in parts:
                            if isinstance(part, dict) and part.get("text") \
                                    and not part.get("thought"):
                                yield part["text"]
                else:
                    choices = out.get("choices") or []
                    if choices:
                        delta = choices[0].get("delta") or {}
                        chunk = delta.get("content") or ""
                        if isinstance(chunk, list):
                            chunk = "".join(
                                str(c.get("text") or "") if isinstance(c, dict)
                                else str(c) for c in chunk)
                        if chunk:
                            yield chunk
    except EngineError:
        raise
    except Exception as exc:
        raise _online_error(provider, exc, key)


def stream_online(provider, model, key, messages):
    """Online jawab; model na mile to khud theek kar ke retry.

    Pehle chuna hua model, phir fallback models aik aik kar ke,
    phir key ki models list se sahi free model. Jo model jawab
    de de wahi save ho jata hai. Jawab shuru ho chuka ho to retry
    nahi (aadha jawab dobara nahi aayega). Key ghalat / limit
    khatam par retry nahi — wahi friendly error foran.
    """
    candidates = [model]
    for fb in ONLINE_PROVIDERS[provider].get("fallback_models", []):
        if fb not in candidates:
            candidates.append(fb)
    last_error = None
    tried = set()
    for cand in candidates:
        tried.add(cand)
        got_any = False
        try:
            for chunk in _stream_online_once(provider, cand, key, messages):
                if not got_any and cand != model:
                    _remember_model(provider, cand)
                got_any = True
                yield chunk
        except EngineError as e:
            if got_any or getattr(e, "http_code", None) != 404:
                raise
            last_error = e
            continue
        if got_any:
            return
        # Khali jawab, error bhi nahi — agla model try karo.
        last_error = EngineError(
            ONLINE_PROVIDERS[provider]["label"]
            + " se khali jawab aaya (model: " + cand + ").")
    # Fallback bhi na chale to models list se chun kar aik try.
    try:
        ids = _fetch_model_ids(provider, key)
    except Exception:
        ids = []
    picked = None
    for avoid in list(tried) + [""]:
        picked = _pick_free_model(provider, ids, avoid=avoid) if ids else None
        if picked and picked not in tried:
            break
        picked = None
    if not picked:
        raise last_error or EngineError(
            ONLINE_PROVIDERS[provider]["label"] + " se jawab nahi aaya.")
    got_any = False
    for chunk in _stream_online_once(provider, picked, key, messages):
        if not got_any:
            _remember_model(provider, picked)
        got_any = True
        yield chunk
    if not got_any:
        raise last_error or EngineError(
            ONLINE_PROVIDERS[provider]["label"] + " se khali jawab aaya.")


def stream_reply(messages):
    """Mode ke hisaab se jawab ke tukre do.

    Auto: API key ho to pehle online (tez), fail ho to Ollama.
    Online: chuna provider, fail ho to doosra provider (key lagi ho).
    Jawab shuru ho jaye to beech me rasta nahi badalte.
    """
    s = load_settings()
    routes = []
    if s["mode"] in ("auto", "online"):
        order = [s["provider"]] + [n for n in ONLINE_PROVIDERS
                                    if n != s["provider"]]
        for name in order:
            key = s["api_keys"].get(name, "")
            if not key or _key_format_problem(name, key):
                continue
            model = s["models"].get(name) or ONLINE_PROVIDERS[name]["default_model"]
            routes.append((name, (lambda n=name, m=model, k=key:
                                  stream_online(n, m, k, messages))))
    if s["mode"] in ("auto", "ollama"):
        ollama_model, _msg = pick_model()
        if ollama_model:
            routes.append(("ollama", lambda m=ollama_model: stream_ollama(m, messages)))
    if not routes:
        if s["mode"] == "online":
            _prov, why, _k = online_target(s)
            raise EngineError(why + chr(10)*2 + HELP)
        raise EngineError(HELP)
    errors = []
    for _name, make in routes:
        got_any = False
        try:
            for chunk in make():
                got_any = True
                yield chunk
            return
        except EngineError as e:
            if got_any:
                raise
            errors.append(str(e))
    raise EngineError((chr(10)*2).join(errors) if errors else HELP)


def test_api_key():
    """Key test: asal chota jawab mangwao — sirf models list nahi.

    Models list pass ho kar bhi generate par error aa sakta hai
    (Gemini AQ. key / model access), is liye asal jawab hi proof hai.
    """
    s = load_settings()
    provider, model, key = online_target(s)
    if not provider:
        return {"error": model + " Pehle ⚙ Settings me key lagao."}
    label = ONLINE_PROVIDERS[provider]["label"]
    try:
        text = "".join(stream_online(
            provider, model, key,
            [{"role": "user", "content": "Sirf aik lafz likho: OK"}])).strip()
    except EngineError as e:
        return {"error": str(e)}
    except Exception:
        return {"error": label + " tak internet nahi pahuncha. Internet check karo."}
    if not text:
        return {"error": label + " se khali jawab aaya. Thodi dair baad dobara test karo."}
    saved = load_settings()["models"].get(provider) or model
    return {"ok": True, "message": "✅ " + label + " key theek hai, asal jawab bhi aa gaya"
            " (model: " + saved + "). Ab sawal bhejo, jawab tez aayega."}


def save_file(filename, content):
    """Jawab/code ko sr-files folder me save karo. Purani file kabhi
    overwrite nahi hoti. (filename, None) ya (None, friendly error)."""
    if not isinstance(filename, str) or not isinstance(content, str):
        return None, "File save nahi hui. Dobara try karo."
    if not content.strip():
        return None, "Save karne ke liye kuch hai hi nahi — jawab khali hai."
    if len(content.encode("utf-8")) > MAX_SAVE_BYTES:
        return None, "Ye bohat bara hai, 500 KB se zyada save nahi hota."
    # Sirf file ka naam rakho, folder wala hissa hata do (hifazat).
    name = os.path.basename(filename.strip().replace("\\", "/"))
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name).strip(" .")
    if not name:
        return None, "File ka naam theek nahi. Maslan likho: mera-code.py"
    stem, ext = os.path.splitext(name)
    if not stem.strip(" ."):
        return None, "File ka naam theek nahi. Maslan likho: mera-code.py"
    if not ext:
        ext = ".txt"
    elif ext.lower() not in SAVE_EXTS:
        return None, ("Is qisam ki file save nahi hoti (" + ext + "). "
                      "Ye naam rakho: .py, .js, .html, .txt, .md waghera.")
    name = stem.strip() + ext.lower()
    try:
        os.makedirs(FILES_DIR, exist_ok=True)
        final = name
        n = 2
        while os.path.exists(os.path.join(FILES_DIR, final)):
            final = "%s-%d%s" % (stem.strip(), n, ext.lower())
            n += 1
        with open(os.path.join(FILES_DIR, final), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(content if content.endswith("\n") else content + "\n")
        return final, None
    except Exception:
        return None, ("File save nahi hui. sr-files folder banane ki "
                      "ijazat check karo, phir dobara try karo.")


def run_python(code):
    """Python code ko alag temporary folder me chala kar result do.
    Hamesha dict wapis aata hai, crash kabhi nahi hota."""
    if not isinstance(code, str) or not code.strip():
        return {"error": "Chalane ke liye code khali hai."}
    if len(code.encode("utf-8")) > MAX_RUN_BYTES:
        return {"error": "Ye code bohat bara hai (100 KB se zyada), test nahi hoga. "
                         "Chota hissa alag kar ke test karo."}
    for pattern, label in BLOCKED_RUN:
        if re.search(pattern, code):
            return {"error": "Hifazat ke liye ye code nahi chalaya gaya, kyunke is me "
                             + label + " wali cheez hai. Agar waqai zaroorat hai to "
                             "code pehle khud parho, phir apne hath se chalao."}
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    flags = 0x08000000 if os.name == "nt" else 0  # Windows: alag kaali window na khule
    started = time.time()
    try:
        with tempfile.TemporaryDirectory(prefix="sr-run-") as tmp:
            path = os.path.join(tmp, "test_code.py")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(code if code.endswith("\n") else code + "\n")
            try:
                done = subprocess.run(
                    [sys.executable, "-I", path], cwd=tmp,
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                    encoding="utf-8", errors="replace",
                    timeout=RUN_TIMEOUT, env=env, creationflags=flags)
                out, err, code_no, timed_out = (done.stdout or "", done.stderr or "",
                                                done.returncode, False)
            except subprocess.TimeoutExpired as e:
                out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
                err = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
                code_no, timed_out = None, True
    except Exception:
        return {"error": "Code chalane me masla aaya. Dobara try karo, "
                         "ya START.bat band kar ke dobara chalao."}
    hint = ""
    if "EOFError" in err:
        hint = ("Ye program input() se kuch mang raha tha. Test me keyboard se "
                "jawab nahi diya ja sakta — code me tayyar values likh kar test karo, "
                "ya 🤖 Error Fix Karwao dabao.")
    elif "ModuleNotFoundError" in err:
        hint = ("Code aik aisi library mang raha hai jo install nahi hai. "
                "SR Assistant sirf Python ki apni (standard) cheezon par chalta hai — "
                "🤖 Error Fix Karwao dabao, main baghair library ke bana dunga.")
    elif "SyntaxError" in err or "IndentationError" in err:
        hint = "Likhaai (syntax) ki ghalti hai. 🤖 Error Fix Karwao dabao, theek kar dunga."
    return {"ok": (code_no == 0 and not timed_out), "exit_code": code_no,
            "timed_out": timed_out,
            "seconds": round(time.time() - started, 1),
            "output": out[:MAX_RUN_OUTPUT], "error_output": err[:MAX_RUN_OUTPUT],
            "hint": hint}


def _version_no(text):
    try:
        return int(str(text).strip().split(".")[0])
    except Exception:
        return 0


def check_update():
    """GitHub par naya version hai? Internet na ho to friendly error."""
    try:
        req = urllib.request.Request(
            UPDATE_VERSION_URL, headers={"User-Agent": "SR-Assistant"})
        with urllib.request.urlopen(req, timeout=15) as r:
            latest = r.read(100).decode("utf-8", "replace").strip()
    except Exception:
        return {"error": "Update check nahi hua — internet band lagta hai. "
                         "Internet on kar ke dobara 🔄 Update dabao. "
                         "Chat offline waisi hi chalti rahegi."}
    return {"current": VERSION, "latest": latest,
            "update_available": _version_no(latest) > _version_no(VERSION)}


def do_update():
    """GitHub se naya version download kar ke files badal do.
    Purani files ka backup sr-backup me, chat/sr-files mehfooz.
    Hamesha dict wapis, crash kabhi nahi."""
    info = check_update()
    if info.get("error"):
        return info
    if not info.get("update_available"):
        return {"error": "Tum pehle hi sab se naye version par ho."}
    try:
        req = urllib.request.Request(
            UPDATE_ZIP_URL, headers={"User-Agent": "SR-Assistant"})
        with urllib.request.urlopen(req, timeout=60) as r:
            blob = r.read(MAX_UPDATE_BYTES + 1)
        if len(blob) > MAX_UPDATE_BYTES:
            return {"error": "Update file bohat bari hai, nahi lagaya gaya."}
        import io
        zf = zipfile.ZipFile(io.BytesIO(blob))
        found = {}
        for name in zf.namelist():
            base = os.path.basename(name)
            if base in UPDATE_FILES and "/" in name:
                found[base] = zf.read(name)
        if "app.py" not in found or "VERSION.txt" not in found:
            return {"error": "Update file theek nahi mili, kuch nahi badla gaya."}
        new_app = found["app.py"].decode("utf-8")
        if "SR Assistant" not in new_app:
            return {"error": "Update file theek nahi mili, kuch nahi badla gaya."}
        compile(new_app, "app.py", "exec")  # ghalat code kabhi na lage
        new_version = found["VERSION.txt"].decode("utf-8", "replace").strip()
        if _version_no(new_version) <= _version_no(VERSION):
            return {"error": "Naya version nahi mila, kuch nahi badla gaya."}
        backup = os.path.join(BASE_DIR, "sr-backup",
                              "v" + VERSION + "-" + time.strftime("%Y%m%d-%H%M%S"))
        os.makedirs(backup, exist_ok=True)
        for fname in UPDATE_FILES:
            src = os.path.join(BASE_DIR, fname)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(backup, fname))
        for fname, data in found.items():
            if fname == "START.bat":
                continue  # chalti hui START.bat ko hath nahi lagate
            tmp = os.path.join(BASE_DIR, fname + ".new")
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, os.path.join(BASE_DIR, fname))
        return {"ok": True, "version": new_version}
    except Exception:
        return {"error": "Update nahi hua — internet check kar ke dobara try karo. "
                         "Purana version waisa hi chal raha hai, kuch kharab nahi hua."}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/check-update":
            self.send_json(check_update())
        elif self.path == "/api/settings":
            self.send_json(public_settings(load_settings()))
        elif self.path == "/api/status":
            st = engine_status()
            st.update({"help": HELP, "version": VERSION})
            self.send_json(st)
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path not in ("/api/chat", "/api/chat-stream", "/api/save-file",
                             "/api/run-python", "/api/update",
                             "/api/settings", "/api/settings/test"):
            return self.send_json({"error": "Not found"}, 404)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > 2 * 1024 * 1024:
                return self.send_json(
                    {"error": "Request bohat bari ya khali hai. Dobara try karo."}, 400)
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("bad data")
        except Exception:
            return self.send_json({"error": "Ghalat request. Dobara try karo."}, 400)
        if self.path == "/api/update":
            return self.send_json(do_update())
        if self.path == "/api/settings":
            settings, err = update_settings(data)
            if err:
                return self.send_json({"error": err})
            return self.send_json({"ok": True, "settings": settings})
        if self.path == "/api/settings/test":
            return self.send_json(test_api_key())
        if self.path == "/api/run-python":
            return self.send_json(run_python(data.get("code")))
        if self.path == "/api/save-file":
            final, err = save_file(data.get("filename"), data.get("content"))
            if err:
                return self.send_json({"error": err})
            return self.send_json({"ok": True, "filename": final})
        messages = data.get("messages") or []
        if self.path == "/api/chat-stream":
            return self.chat_stream(messages)
        try:
            reply = "".join(stream_reply(messages)).strip()
            self.send_json({"reply": reply or "(khali jawab aaya)"})
        except EngineError as e:
            self.send_json({"error": str(e)})
        except Exception:
            self.send_json({"error": "Jawab nahi aaya. Dobara try karo, "
                                     "ya START.bat band kar ke dobara chalao."})

    def chat_stream(self, messages):
        """Jawab lafz ba lafz bhejo (streaming), Ollama ho ya online API.

        stream_reply() mode dekh kar rasta chunta hai; har tukra
        (chunk) foran browser ko bhej dete hain (flush).
        Har line aik JSON hai: {"chunk": "..."} ya {"error": "..."}.
        """
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        def send_line(obj):
            self.wfile.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        got_any = False
        try:
            for chunk in stream_reply(messages):
                got_any = True
                send_line({"chunk": chunk})
            if not got_any:
                send_line({"chunk": "(khali jawab aaya)"})
        except (BrokenPipeError, ConnectionResetError):
            pass  # Shahid ne Ruko dabaya / page band kar diya — koi error nahi
        except EngineError as e:
            try:
                send_line({"error": str(e)})
            except Exception:
                pass
        except Exception:
            try:
                send_line({"error": "Jawab nahi aaya. Dobara try karo, "
                                    "ya START.bat band kar ke dobara chalao."})
            except Exception:
                pass

if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print("SR Assistant pehle se chal raha hai.")
        print("Browser me ye kholo: http://localhost:%d" % PORT)
        print("Doosri copy chalane ki zaroorat nahi.")
        try:
            input("Band karne ke liye Enter dabao...")
        except EOFError:
            pass
        raise SystemExit(0)
    print("SR Assistant v%s chal raha hai: http://localhost:%d" % (VERSION, PORT))
    print("Save ki hui files sr-files folder me jayengi.")
    print("Python code chat me hi ▶ Code Chalao se test ho sakta hai.")
    print("Jawab lafz ba lafz aayega (streaming), pura banne ka wait nahi.")
    print("Tez jawab ke liye page par Settings me API key lagao (Bytez/Gemini).")
    print("Naya version upar wale Update button se GitHub se aa jayega.")
    print("Band karne ke liye is window me Ctrl+C dabao.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("SR Assistant band ho gaya. Allah Hafiz, Shahid!")
