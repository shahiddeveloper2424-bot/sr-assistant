# SR Assistant v8 — Shahid ka apna AI assistant

Sirf aap ke computer par chalega. Do raste hain: Ollama model aik dafa
download ho jaye to internet ke baghair (offline) chalega, aur API key
(Bytez/Gemini) lagao to jawab internet se tez aayega. Koi monthly
kharcha nahi, free limit ke andar chalega.

## Chalane ka method (step by step)

### Pehli dafa (sirf aik baar)

1. **Python install karo** — python.org se Python download karo.
   Install karte waqt **"Add Python to PATH"** par tick lazmi lagana.
2. **Ollama install karo** — ollama.com se Windows wala Ollama
   download kar ke install karo.
3. **Model download karo** — Command Prompt kholo aur likho:

   ```
   ollama pull qwen2.5-coder:3b
   ```

   Model taqreeban 2 GB hai. Aik dafa download hoga, phir offline
   chalega. 8GB RAM par ye model aram se chalega.

### Har dafa chalana

1. Is folder me **START.bat** par double-click karo.
2. Browser khud khul jayega: http://localhost:8765
   (na khule to browser me khud ye address likho)
3. Neeche box me Roman Urdu ya English me likho aur **Bhejo** dabao.
4. Band karne ke liye kaali window (Command Prompt) band kar do.

> Agar SR Assistant pehle se chal raha ho aur START.bat dobara dabao,
> to error nahi aayega — window bata degi ke pehle se chal raha hai,
> browser me http://localhost:8765 khol lo.

## v8 me naya kya hai — 🔧 Online API asal fix (Bytez + Gemini)

Dono online raste error de rahe thay, wajah ye nikli:

- **Gemini:** May 2026 ke baad Google AI Studio ki nayi key `AQ.` se
  shuru hoti hai. Ye key OpenAI-wale raste par reject ho jati thi
  ("key qabool nahi ki"). Ab Gemini Google ke apne native raste se
  chalti hai (`x-goog-api-key` header), aur model bhi naya hai:
  `gemini-3.8-flash` (purana `gemini-3.5-flash` deprecated tha).
  Key lagate waqt key par click kar ke **Copy key** se poori key
  copy karo — adhoori masked wali nahi chalegi. Nayi key ko chalne
  me 1 minute lag sakta hai.
- **Bytez:** model na mile to ab fallback models aik aik kar ke khud
  try hote hain, phir models list se sahi free model chuna jata hai.
- **Ghalat service ki key** lag jaye (Bytez ki key Gemini me ya ulta)
  to SR Assistant saaf bata deta hai, ghumata nahi.
- Error aaye to service ki **asal wajah** bhi message me likhi aati hai.

## v7 me aaya tha — 🔧 Bytez model fix

Bytez ka purana model naam (`Qwen/Qwen3-4B`) live par nahi mila tha
("model nahi mila" error). Ab naya default naam hai
(`Qwen/Qwen3-4B-Instruct-2507`), purana save shuda naam khud hat
jata hai, aur model phir bhi na mile to SR Assistant key ki models
list se sahi free model khud chun kar dobara try karta hai — naam
tumhe dhundna nahi parega. 🧪 Key Test bhi model check kar ke sahi
naam khud save kar deta hai.

## v6 me aaya tha — ⚙ API key (online tez jawab)

Laptop par model slow hai to API key lagao, jawab internet par bane ga
aur bohat tez aayega:

1. Page par upar **⚙ Settings** dabao.
2. **Mode** chuno:
   - **Auto** — Ollama ho to offline, na ho to online API.
   - **Online API** — hamesha tez jawab (internet lazmi).
   - **Ollama Offline** — hamesha laptop ke andar, internet nahi.
3. **Provider** chuno: **Bytez** ya **Gemini (Google)**.
   Settings me likha hai key kahan se milegi (dono free key dete hain).
4. Key paste kar ke **💾 Save Karo**, phir **🧪 Key Test Karo**.
5. Model ka naam samajh na aaye to tajweez wala rehne do.

> **Key ki hifazat:** key sirf is computer ki `sr-settings.json` file me
> save hoti hai. Key chat me ya kisi ko kabhi mat bhejna, aur ye file
> GitHub par mat dalna. Online mode me sawal internet par jata hai,
> offline (Ollama) mode me kuch bahar nahi jata.
> Free limit khatam ho jaye to friendly message aayega — Auto mode me
> Ollama offline khud chal jayega.

## Agar error aaye

- **"Ollama chal nahi raha"** — Ollama install nahi hai ya band hai.
  ollama.com se install karo, phir START.bat dobara chalao.
- **"Model download nahi hua"** — Command Prompt me
  `ollama pull qwen2.5-coder:3b` chalao, mukammal hone do.
- **"Python nahi mila"** — python.org se Python install karo aur
  "Add Python to PATH" tick lagao.

## v5 me aaya tha — ✍️ Lafz ba lafz jawab (streaming)

- Jawab pura banne ka wait nahi — lafz ba lafz samne aata jayega,
  pehla lafz foran nazar aayega.
- Model wahi accurate wala hai (qwen2.5-coder:3b), sirf dikhna
  foran shuru ho jata hai, is liye slow nahi lagega.
- Jawab bante waqt **⏹ Ruko** button aayega — dabao to jawab wahin
  ruk jayega, jo ban chuka wo chat me reh jayega.

## v4 me aaya tha — 🔄 Update button

- Upar **🔄 Update** button hai. Dabao to GitHub par naya version check hoga.
- Naya version ho to pooch kar khud download kar lega — zip dobara
  download/extract karne ki zaroorat nahi.
- Update ke baad kaali window band kar ke **START.bat** dobara chalao.
- Tumhari chat aur **sr-files** ko kuch nahi hota. Purani files ka backup
  **sr-backup** folder me ban jata hai.
- Internet na ho to friendly message aayega, chat offline chalti rahegi.
- Code yahan hai: https://github.com/shahiddeveloper2424-bot/sr-assistant

## v3 me aaya tha — ▶ Code Chalao (code test karna)

- Python code wale jawab ke neeche **▶ Code Chalao / Test Karo** button hai.
- Button dabao, pehle poochega ke code chalaoon? **OK** karo to code wahin
  chal kar result (jo print hua) chat me hi dikha dega.
- Error aaye to laal box me error dikhega aur **🤖 Error Fix Karwao**
  button aayega — aik click, assistant ghalti theek kar ke naya code dega.
- Maslan bolo: *"Aik Python program banao jo 1 se 10 tak ginti print kare"*
  — jawab aaye to ▶ dabao, ginti samne.
- **Hifazat:** code 10 second se zyada chale to khud ruk jata hai.
  File mitane, internet ya computer ki command wala code chalaya hi nahi
  jata — friendly Roman Urdu message aata hai. Phir bhi code parh kar
  hi chalana, jis code par bharosa na ho wo mat chalana.
- Test alag temporary jagah par hota hai, is liye test me bani file
  bachi nahi rehti. Asal file chahiye to **⬇ Code Save Karo** dabao,
  file **sr-files** me save ho jayegi.
- `input()` wala program test me jawab nahi mang sakta — assistant ko
  bolo tayyar values ke sath banaye, ya Error Fix Karwao dabao.

## v2 me aaya tha — 💾 File Save (file likhna)

- Har jawab ke neeche **📋 Copy** aur **💾 Jawab File Me Save** button hai.
- Jawab me code ho to code ke neeche **⬇ Code Save Karo** bhi aata hai —
  sirf code save hota hai, naam khud tajweez ho jata hai (maslan `code.py`).
- Button dabao, file ka naam likho (ya tajweez wala rehne do), OK karo.
- File isi folder ke andar **sr-files** folder me save hoti hai.
  Pehli dafa folder khud ban jata hai.
- **Purani file kabhi overwrite/mit-ti nahi** — naam pehle se ho to
  nayi file `naam-2.py`, `naam-3.py` ban jati hai.
- Ghalat naam ya ajeeb qisam (maslan `.exe`) par friendly Roman Urdu
  message aata hai, program crash nahi hota.
- Maslan bolo: *"Aik Python file banao jo hisaab rakhe"* — jawab aaye to
  **⬇ Code Save Karo** dabao, file tayyar.

## Pehle se hai (v1)

- Roman Urdu / English chat
- Chota code likhna aur samjhana
- 🎙 Bol kar baat (mic) aur jawab sunna (Sunna: On)
- 📎 **File attach** — code/text file (200 KB tak) attach karo,
  sawal likho, assistant file parh kar samjhayega ya fix karega.
  Sirf file bhej do, sawal na likho, to khud samjha dega.
- **Chat yaad** — page refresh ho jaye to chat wapis aa jati hai.
  Upar **🗑 Chat Saaf** se puri chat mit sakti hai.
- Poori tarah offline (model download ke baad;
  sirf bol kar likhne ke liye Chrome ko internet chahiye)

## Aage ke upgrades (rozana)

- v1: chat, voice, file parhna (attach), chat yaad ✅
- v2: file likhna / save karna ✅
- v3: code chalana aur test karna ✅
- v4: 🔄 Update button (GitHub se naya version) ✅
- v5: ✍️ streaming jawab, lafz ba lafz ✅
- v6: ⚙ API key option (Bytez/Gemini), Ollama optional offline ✅
- v7: 🔧 Bytez model fix — model na mile to khud sahi free model ✅
- v8: 🔧 Online API asal fix — Gemini AQ. key native raste se, Bytez fallback models ✅ (aaj)
- v9: yaad (projects aur pasand)
- v10: bara software khud plan kar ke banana
