# Yojana Sahayak (योजना सहायक)

Helps people in Jharkhand find government welfare schemes they qualify for, and actually get them. Built for people with little time, patchy internet and no one to ask: Hindi first, voice friendly, and no login.

Two front doors to the same data:

- **Web app** (`index.html`): browse schemes by group (women, elderly, farmers, students, workers), check eligibility with yes/no questions, get the document checklist, which office and official to visit, a script for what to say, and a ready complaint letter if nothing happens within the time limit.
- **WhatsApp bot** (`bot/`): the same help inside WhatsApp, in Hindi and English, by text or voice note. Voice answers are read back and confirmed before they are saved. See [bot/README.md](bot/README.md).

The app never asks for Aadhaar or bank numbers, and the web app keeps everything on the phone.

## Data

- `collector/myscheme_collect.py` pulls every scheme myScheme.gov.in lists for Jharkhand, in English and Hindi, and reports what changed since the last run. A person reviews changes before they are marked checked.
- `collector/panchayat_collect.py` collects panchayat finance and works data from eGramSwaraj (`data/panchayat/`), shown in `panchayat.html`.
- `data/schemes.js` holds hand-written scheme details (offices, time limits, scripts) that myScheme doesn't have. Verify amounts and limits on the official sites before relying on them.

Product plan and roadmap: [PLAN.md](PLAN.md).

## Run it

```bash
python3 -m http.server 8791            # web app at http://localhost:8791
python3 bot/simulate.py                # try the bot in the terminal, no WhatsApp needed
python3 -m unittest discover -s bot/tests
```

Plain Python 3, no packages needed for the core. To connect a real WhatsApp number, follow [bot/README.md](bot/README.md) and copy `bot/.env.example` to `bot/.env`.

## Licence

MIT. Scheme information comes from public government sources; always check the official site before applying.
