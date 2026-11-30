# Yojana Sahayak – WhatsApp bot

The same help as the web app, inside WhatsApp, in Hindi and English, by text or voice note.
It reads `data/schemes.js` and `data/myscheme.json`, so the app and the bot always show the same schemes.
Plain Python 3 with no packages to install (optional: `faster-whisper` for local voice).

## What a conversation looks like
1. User sends anything → welcome + 12 groups (women, elderly, farmers…). They reply with a number, **say** the number ("तीन"), or type/say a scheme name ("पेंशन").
2. Pick a scheme → menu: 1 details · 2 am I eligible · 3 documents · 4 where to go / whom to meet · 5 what to say · 6 complaint letter.
3. **Eligibility:** one question at a time with हाँ / नहीं buttons. At the end the bot reads back every answer and asks for a final "हाँ" (tap or voice). If not eligible, it suggests other schemes from the same group.
4. **Complaint letter:** asks name, father/husband, village, panchayat, block, district, application number, date applied, and whom to send it to. **Anything that came from a voice note is read back ("मैंने सुना: …") and saved only after the user says हाँ.** The letter arrives as its own message, ready to copy or forward, with how to submit it and the next step if nothing happens.
5. Commands anywhere: `0`/`मेनू` main menu · `English`/`Hindi` language · `मिटाएँ`/`delete` erase my data.

## Try it now (no WhatsApp needed)
```bash
python3 bot/simulate.py          # chat in the terminal; start a line with "v:" to act as a voice note
python3 -m unittest discover -s bot/tests -v
```

## Connect a real WhatsApp number
1. **Create the app:** developers.facebook.com → My Apps → Create app → *Business* → add the **WhatsApp** product. Meta gives you a free test number and lets you add up to 5 phones that may message it.
2. **Copy settings** into `bot/.env` (start from `.env.example`):
   - *WhatsApp → API Setup:* temporary access token → `WA_TOKEN`, Phone number ID → `WA_PHONE_NUMBER_ID`
   - *App settings → Basic:* App secret → `WA_APP_SECRET`
   - make up a random string → `WA_VERIFY_TOKEN`
3. **Start the bot and give it a public HTTPS address:**
   ```bash
   python3 bot/server.py
   cloudflared tunnel --url http://localhost:8080     # or: ngrok http 8080
   ```
4. **Webhook:** *WhatsApp → Configuration → Webhook → Edit*: callback URL `https://<tunnel-address>/webhook`, verify token = your `WA_VERIFY_TOKEN` → *Verify and save* → **Subscribe** to the `messages` field.
5. Send "hi" from one of your allowed test phones to the test number.

Without `WA_TOKEN` the server runs in **dry-run** mode and only logs replies. When a token is set, the server **refuses unsigned webhooks** unless `WA_APP_SECRET` is configured, so nobody can make your number message strangers.

## Voice notes
Set `STT_PROVIDER` in `.env`:
| Provider | Setting | Notes |
|---|---|---|
| Groq Whisper | `openai` + Groq base URL, `whisper-large-v3` | Cheap and fast, good Hindi |
| OpenAI | `openai`, `whisper-1` | Small per-minute price |
| Local | `local` (`pip install faster-whisper`) | Free, runs on your machine; `small` model is a fair start |
| none | `none` | Voice notes get "please type" |

Bhashini (Govt of India, free) would add Santhali, Kurukh, Mundari, Ho and Nagpuri. It's a good next provider to plug into `voice.py`.

## Going live (beyond the test number)
- **Meta Business verification**, a real phone number not already on WhatsApp, and display-name approval.
- A **permanent token** from a System User in Meta Business Manager (the API Setup token expires in 24 hours).
- A **privacy policy URL** (Meta asks for one). State that you keep only name/village details for letters and that `मिटाएँ` erases them.
- **Hosting:** any small server or Render/Railway/Fly.io; keep `bot.db` on persistent disk.
- **Cost:** replies within 24 hours of a user's message are free. Messages *you* start later (reminders) must use approved templates and are charged per message. Check Meta's current India rate card.

## Files
| File | Purpose |
|---|---|
| `engine.py` | Whole conversation logic (no WhatsApp code; this is what the tests drive) |
| `texts.py` | Every bot message in Hindi and English |
| `letter.py` | Complaint letter (same wording as the web app) |
| `data.py` | Loads the app's scheme data |
| `server.py` | Webhook server: verification, signature check, dedupe, one-at-a-time per user |
| `whatsapp.py` | Cloud API: parse webhooks, send text/buttons, download voice notes |
| `voice.py` | Speech-to-text providers |
| `store.py` | Conversation state in SQLite (`bot.db`) |
