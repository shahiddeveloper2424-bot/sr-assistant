# SR Assistant v5 — Shahid ka apna AI assistant

Sirf aap ke computer par chalega. Model aik dafa download ho jaye to
internet ke baghair (offline) chalega. Koi credits nahi, koi monthly
kharcha nahi.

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

## Agar error aaye

- **"Ollama chal nahi raha"** — Ollama install nahi hai ya band hai.
  ollama.com se install karo, phir START.bat dobara chalao.
- **"Model download nahi hua"** — Command Prompt me
  `ollama pull qwen2.5-coder:3b` chalao, mukammal hone do.
- **"Python nahi mila"** — python.org se Python install karo aur
  "Add Python to PATH" tick lagao.

## v5 me naya kya hai — ✍️ Lafz ba lafz jawab (streaming)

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
- v5: ✍️ streaming jawab, lafz ba lafz ✅ (aaj)
- v6: yaad (projects aur pasand)
- v7: bara software khud plan kar ke banana
