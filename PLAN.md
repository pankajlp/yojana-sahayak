# Yojana Sahayak – Jharkhand: product plan

## What the prototype does today
Run it: `python3 -m http.server 8791 -d jharkhand-yojana-sahayak` and open http://localhost:8791

| Step | What the user gets |
|---|---|
| Discover | Browse by group (women, elderly, farmers, students, workers…), search, or speak the search (Hindi voice) |
| 1. About | What the scheme gives, which department runs it, 🔊 read-aloud |
| 2. Eligibility | Self-declared yes/no questions → eligible or "try these other schemes" → confirm by tap **or by voice ("haan")** |
| 3. Documents | Checklist with ticks, saved on the phone |
| 4. Where to go | Office, official to meet (with escalation), portal, helpline, expected days, "always get a receipt" tips |
| 5. What to say | A ready script with the person's name/village, and a polite line to use if they are refused |
| 6. Complaint | Days-since-applied vs time limit → ready letter (Hindi/English) with subject → Copy / Email app / WhatsApp / read aloud, plus the complaint ladder (BDO/CO → DC → CM Jan Samvad 181 → CPGRAMS) |
| Support | Pay-what-you-want UPI QR (your own photo, or generated from your UPI ID) + share |

Everything stays on the phone: no login and no server. The app never asks for Aadhaar or bank numbers.

**⚠️ Before launch:** the 11 schemes in `data/schemes.js` were written from general public information and have **not been verified**. Check every amount, age limit and portal URL on the official site, then set `LAST_REVIEWED`. Edit `config.js` to add your UPI ID.

---

## Phase 1: Data pipeline (the core asset)
Wrong information hurts poor people the most, so **never publish raw scraped data.** The flow is: scrape → AI extracts → a person checks → publish.

**Sources (in priority order)**
1. **myScheme.gov.in**: the national scheme catalogue already filters by state = Jharkhand, and its data is fairly well structured. Start here.
2. Jharkhand department sites under `jharkhand.gov.in` (Social Security, Rural Development, Food & PDS, Welfare, Agriculture, Higher Education), plus scheme portals (mmmsy, jssp, aahar, gscc, jharsewa).
3. The 24 district sites (`<district>.nic.in`): officer names, emails and phone numbers for BDO/CO/DC. This is what turns a generic letter into one with a real recipient.
4. Gazette notifications and cabinet decisions, which is where amount and age changes appear first.

**✅ Built: myScheme collector** (`collector/myscheme_collect.py`, plain Python, no installs)
- Pulls every scheme myScheme lists for Jharkhand: details, eligibility, documents, application steps, links and FAQs, in English **and** Hindi.
- Writes `data/myscheme.js`, which the app loads automatically, plus `data/myscheme.json` (full data with FAQs) and keeps raw copies in `collector/raw/`.
- Each run writes `collector/reports/changes-<date>.md` listing new, changed and removed schemes.
- Review step: `--approve <slug>` marks a scheme as checked. If myScheme later changes it, the scheme goes back to "not checked" automatically.
- Run weekly: `python3 collector/myscheme_collect.py`. To rebuild from saved copies without the internet: add `--use-cache`.
- It uses the same JSON routes the myScheme website uses. For production, apply for official access through API Setu.
- What myScheme does **not** have: officer names, time limits, or a "what to say" script. Those still come from district sites and from people.

**Pipeline (next)**
- Crawler (Python + Playwright, since many govt sites use JavaScript or PDFs) → store raw HTML/PDF with the date fetched.
- An LLM extracts each page into the same JSON schema as `schemes.js` (name, benefit, questions, docs, where, official, days, source URL).
- Change detection: re-crawl weekly and diff. If something changed, flag it for review instead of overwriting.
- A small admin screen where a reviewer approves each change. Show the "last checked" date and source link in the app.
- Translate into Hindi, then **Santhali, Nagpuri/Sadri, Kurukh, Ho, Mundari**. Have native speakers review; tribal-language reach is a real advantage here.

## Phase 2: Proper app
- Keep it a **PWA** (works offline, installs from a link, runs on cheap Android phones, no Play Store needed at first). Later, wrap it with Capacitor if you want a Play Store listing.
- Backend: Supabase or Firebase for the scheme database, officer directory and anonymous usage stats.
- Add an application tracker: "I applied on X", with a reminder when the time limit passes, which leads straight into the complaint step.
- Add Right to Service Act appeal letters (to the SDO) for certificates on JharSewa that pass their due date.

## Phase 3: WhatsApp + voice
**✅ Built:** `bot/` (see `bot/README.md`). It covers the menu → eligibility → documents → where to go → what to say → complaint letter flow, plus voice notes with read-back confirmation and tests. **Still to do:** a Meta account and hosting, voice *replies* (text-to-speech), reminders via templates, and Bhashini for tribal languages.

Most of your users already use WhatsApp, and many don't use email or apps.
- **WhatsApp Business Cloud API** (Meta), either directly or through an Indian BSP (Gupshup, AiSensy, Interakt). Menu-driven flow: group → scheme → eligibility → docs → letter as text + PDF.
- **Voice notes in, voice out:** users send a voice note, which is turned into text with **Bhashini** (Govt of India, free, supports Indian languages) or Whisper. The bot replies with text plus an audio reply (TTS).
- **Voice confirmation:** the bot reads back what it understood ("You are 62 years old, live in Kanke block, is that right?"), and the user says "haan / nahi". Only then is the answer saved. The prototype's "Confirm by voice" button already shows this pattern.
- Costs: WhatsApp charges per conversation (user-started service chats are cheap or free; business-started template messages cost more). Plan reminders around this.
- IVR / missed-call option (Exotel/Knowlarity) for people without smartphones.

## Phase 4: Field network
- Train **Sahayaks** (SHG didis under JSLPS, Pragya Kendra operators, college NSS volunteers) to use the app with families. Your reach grows through people, not app installs.

---

## Ways to make money (without charging the poor)
Ground rule: **never make a scheme application or a complaint depend on payment.** Middlemen taking money for free government schemes is exactly the problem this app fights, and it would ruin trust.

1. **Pay-what-you-want UPI** (already built). Use a **merchant/business UPI QR** (PhonePe/Paytm/BharatPe for Business, free), not a personal one, so the money is clean for accounting. Expect small amounts; it's goodwill more than revenue.
2. **CSR funding (the biggest realistic source).** Companies working in Jharkhand must spend 2% of profit on CSR: Tata Steel Foundation, CCL/BCCL (Coal India), SAIL Bokaro, HEC, banks. "X families linked to Y crore of benefits" is exactly the impact metric they report. Register as a Section 8 company/trust with 12A/80G and CSR-1 to receive it.
3. **Grants:** philanthropic foundations and accelerators that fund last-mile welfare access and digital public goods, plus Startup Jharkhand / state innovation grants.
4. **B2B / NGO plan:** a paid dashboard for NGOs, SHG federations, FPOs and CSR teams that track their beneficiaries' applications, plus white-label versions for other NGOs. ₹2–10k/month per organisation.
5. **Government contracts:** district administrations run outreach camps (like "Aapki Yojana Aapki Sarkar Aapke Dwar"). Offer the app and WhatsApp bot as a service for districts or departments.
6. **Bank/insurer partnerships (careful):** banks need DBT account opening and low-cost insurance enrolment (PMJJBY/PMSBY). Referral fees are possible, but keep them clearly separate and opt-in.
7. **Avoid:** ads (they hurt trust and earn almost nothing at this income level), selling user data (illegal under the DPDP Act 2023, and wrong).

## Legal / trust checklist
- Show clearly "not a government app" (already in the footer). Don't use state emblems or logos.
- DPDP Act 2023: collect the minimum data, get consent for anything stored on a server, and give a delete option.
- Don't store Aadhaar numbers. If you ever need one, store only the last 4 digits.
- Show the source link and "last verified" date on every scheme.

## Phase 5: Panchayat transparency ("मेरी पंचायत") — ✅ pilot built (Sewatand, Chalkusha, Hazaribagh)
- `collector/panchayat_collect.py` pulls a panchayat's 15th Finance Commission money (received / spent / unspent, tied and
  untied) and every approved work in its development plan (cost, place, status) from eGramSwaraj's public JSON. No login, no
  CAPTCHA. Add panchayats to `PANCHAYATS` (find codes with `--list-district 291`).
- WhatsApp: main-menu item 13 — money for two years side by side, ongoing works, search by village (Hindi or Roman
  spelling), work details, and a ready RTI application for any work.
- Public page `panchayat.html#<lgd>`, served by the bot at the Tailscale address, for Gram Sabhas and printing.
- Wording is always "according to the portal"; the bot never accuses anyone.
- **MGNREGA is not included:** its panchayat-level reports are behind a CAPTCHA or staff login, and data.gov.in only has
  district totals. Options: a volunteer downloads the monthly report by hand for the bot to read, or request official access.
