# SR Assistant — Changelog

## v9 — 2026-12-23 (API key error asal fix)
- Wajah: Key Test sirf models list check karta tha — list pass ho
  kar bhi asal jawab par error aa sakta tha (Gemini AQ. key /
  model access), is liye test "theek" aur chat par error aata tha.
- Fix: Key Test ab asal chota jawab mangwa kar check karta hai.
- Aik provider fail ho to doosra provider (key lagi ho) khud try
  hota hai; Auto me API key ho to pehle online tez, fail ho to
  Ollama offline.
- Adhoori/masked (dots wali) key save nahi hoti, saaf wajah milti hai.
- Gemini ACCESS_TOKEN_TYPE_UNSUPPORTED par hidayat: AI Studio me
  naye project me nayi key banao.
- Gemini thought hisa jawab me nahi aata; Bytez list-content sambhala.
## v8 — 2026-12-23 (Online API asal fix: Bytez + Gemini)
- Asal wajah Gemini: May 2026 ke baad AI Studio ki nayi key AQ. se
  shuru hoti hai (auth key) aur OpenAI-compatible raste
  (Authorization: Bearer) par reject hoti hai — Shahid ko "key
  qabool nahi ki" aaya. Fix: Gemini ab Google native raste se
  chalti hai (x-goog-api-key + :streamGenerateContent?alt=sse),
  purani AIza key bhi isi par chalti hai.
- Gemini model: gemini-3.5-flash deprecated tha, naya default
  gemini-3.8-flash; fallback 3.6 / 3.5-flash-lite / 3.1-flash-lite.
  Save shuda purana naam khud hat jata hai.
- Bytez: model na mile (404) to fallback models aik aik kar ke
  khud try, phir models list se sahi free model; jo jawab de wahi
  save. Models list 32 MB tak parhi jati hai aur adhoori JSON se
  bhi naam nikaal liye jate hain (Bytez list bohat bari hai).
- Ghalat service ki key (Bytez ki Gemini me / Gemini ki Bytez me)
  save hi nahi hoti — saaf Roman Urdu wajah milti hai. Paste me
  quote/Bearer lag jaye to khud saaf ho jata hai.
- Error message me service ki asal wajah (HTTP code + detail)
  bhi aati hai; key kabhi message me nahi aati.
- Settings key box par browser ka password-save popup rokne ke
  liye autocomplete=new-password.

## v7 — 2026-12-22 (Bytez model fix)
- Wajah: v6 ka default Bytez model Qwen/Qwen3-4B (docs ke example
  wala naam) Shahid ke laptop par live "model nahi mila" (404) diya.
- Naya default: Qwen/Qwen3-4B-Instruct-2507 (4B, free had ke andar).
- Save shuda purana naam khud hat jata hai (migration), warna naya
  default kabhi lagta hi nahi.
- Model phir bhi na mile to key ki models list se sahi free model
  (7B tak, Qwen instruct/coder ko tarjeeh) khud chun kar usi sawal
  par dobara try; chuna hua naam save ho jata hai.
- 🧪 Key Test ab model bhi check karta hai; naam ghalat ho to sahi
  free model khud chun kar save kar deta hai.
- Key ghalat / limit khatam par retry nahi, wahi friendly error.

## v6 — 2026-12-22 (API key option, online tez jawab)
- Upar ⚙ Settings: mode (Auto / Online API / Ollama Offline),
  provider (Bytez / Gemini), model ka naam, API key.
- Auto: Ollama ho to offline, na ho to API key se online.
  Aik rasta jawab shuru hone se pehle band ho to doosra khud chal jata hai.
- Online jawab bhi lafz ba lafz (streaming) aata hai.
- Key sirf is computer par sr-settings.json me save hoti hai;
  browser ko wapis kabhi nahi bheji jati, .gitignore me hai,
  Update me overwrite nahi hoti. Key chat me kabhi mat bhejna.
- 🧪 Key Test button; ghalat key / limit khatam / model na mile /
  internet band — sab par friendly Roman Urdu message, crash nahi.

## v5 — 2026-12-22 (streaming jawab, lafz ba lafz)
- Jawab ab pura ban kar aik sath nahi aata — lafz ba lafz samne
  aata jata hai (streaming), pehla lafz foran nazar aata hai.
- Wajah: Shahid ne kaha jawab slow lagta hai kyunke sara jawab
  aik bar aata hai. Model wahi accurate wala hai, sirf dikhna
  foran shuru ho jata hai.
- Jawab bante waqt ⏹ Ruko button aata hai — dabao to jawab wahin
  ruk jata hai, jo ban chuka wo chat me reh jata hai.
- Server: /api/chat-stream, Ollama stream=True, har tukra (chunk)
  JSON line me foran flush. Purana /api/chat bhi rehta hai.
- Ollama band ho to wahi friendly Roman Urdu hidayat, crash nahi.

## v4 — 2026-12-22 (Update button, GitHub)
- Upar 🔄 Update button: GitHub (shahiddeveloper2424-bot/sr-assistant)
  par VERSION.txt check, naya ho to confirm ke baad zip download.
- Downloaded app.py pehle compile-check hota hai, ghalat code nahi lagta.
- Purani files ka backup sr-backup/v<version>-<time> me; chat (localStorage)
  aur sr-files mehfooz. Chalti hui START.bat ko hath nahi lagaya jata.
- Internet na ho / update fail ho to friendly Roman Urdu error, crash nahi.
- Update ke baad START.bat dobara chalana hai.

## v3 — 2026-12-22 (code chalana / test karna)
- Python code block ke neeche ▶ Code Chalao / Test Karo button.
- Chalane se pehle confirm; code alag temporary folder me chalta hai,
  10 second ki had, result/error wahin chat me (green/laal box).
- Error par 🤖 Error Fix Karwao — code + error assistant ko bhej kar
  theek code mangwata hai.
- Hifazat: file/folder mitana, os.system/subprocess, internet
  (socket/urllib/requests), ctypes, winreg, eval/exec wala code
  chalaya nahi jata — friendly Roman Urdu message, crash kabhi nahi.
- input() / library na milne / syntax ghalti par asaan Roman Urdu hint.
- System prompt: Python code input() ke baghair, tayyar values ke sath,
  taake ▶ se foran test ho sake.

## v2 — 2026-12-21 (file likhna)
- Har jawab ke neeche 📋 Copy aur 💾 Jawab File Me Save button.
- Code block ke neeche ⬇ Code Save Karo — sirf code save hota hai,
  naam zuban dekh kar tajweez hota hai (code.py / code.js / code.html).
- Files `sr-files/` folder me save hoti hain (folder khud ban jata hai).
- Purani file kabhi overwrite nahi hoti — naam takraye to `-2`, `-3` lag jata hai.
- Ghalat naam / ajeeb extension (`.exe` waghera) par friendly Roman Urdu
  error, crash kabhi nahi. Save ki had 500 KB.
- START.bat dobara dabane par (pehle se chal raha ho) traceback ki jagah
  saaf Roman Urdu message.
- System prompt: file banane par pura code aik block me + Code Save ki hidayat.

## v1 — 2026-12-21
- Roman Urdu / English chat (Ollama, qwen2.5-coder:3b, offline).
- VIP cream/purple UI, headings + numbering wala saaf jawab layout.
- 🎙 Bol kar likhna (Urdu/English) aur jawab sunna (Sunna On/Band).
  Bol kar likhne ke liye Chrome ko internet chahiye, chat offline hai.
- 📎 File attach — code/text file 200 KB tak parh kar samjhana/fix karna.
- Chat yaad (refresh par wapis) aur 🗑 Chat Saaf.
- Ollama/model na ho to friendly Roman Urdu hidayat, crash nahi.
