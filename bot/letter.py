"""Complaint letter text. Same wording as the web app's letter() in app.js — keep them in step."""
import datetime as dt

from data import pick

HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def fmt_date(d, lang):
    if lang == "hi":
        return f"{d.day} {HI_MONTHS[d.month - 1]} {d.year}"
    return d.strftime("%-d %B %Y")


def address(level_id, d, lang):
    v = lambda k: d.get(k) or "____"
    if level_id == "block":
        return f"प्रखंड {v('block')}, ज़िला {v('district')}" if lang == "hi" else f"{v('block')} Block, {v('district')} District"
    if level_id == "district":
        return f"ज़िला {v('district')}" if lang == "hi" else f"{v('district')} District"
    if level_id == "central":
        return "भारत सरकार" if lang == "hi" else "Government of India"
    return "झारखंड सरकार, रांची" if lang == "hi" else "Government of Jharkhand, Ranchi"


def build(scheme, ladder_level, d, lang, today=None):
    """d: dict with name, guardian, gender ('f'/'m'), village, panchayat, block, district, mobile, appno, date (date or None)."""
    today = today or dt.date.today()
    days = (today - d["date"]).days if d.get("date") else None
    applied = fmt_date(d["date"], lang) if d.get("date") else "____"
    f = d.get("gender") != "m"
    v = lambda k: d.get(k) or "____"
    name, level = pick(scheme["name"], lang), pick(ladder_level, lang)
    dd = days if days is not None else "__"

    if lang == "hi":
        subject = f"{name} के आवेदन (संख्या {v('appno')}) पर {dd} दिनों से कार्रवाई नहीं होने के संबंध में"
        took = f", जबकि इस काम के लिए लगभग {scheme['days']} दिन का समय होता है" if scheme.get("days") else ""
        body = f"""सेवा में,
{level},
{address(ladder_level["id"], d, lang)}

विषय: {subject}।

महोदय / महोदया,
मैं {v('name')}, {"पति / पिता" if f else "पिता"} {v('guardian')}, ग्राम {v('village')}, पंचायत {v('panchayat')}, प्रखंड {v('block')}, ज़िला {v('district')} {"की निवासी" if f else "का निवासी"} हूँ।
मैंने दिनांक {applied} को {name} के लिए आवेदन किया था (आवेदन संख्या: {v('appno')})। आज {dd} दिन बीत गए हैं{took}। अब तक न कोई कार्रवाई हुई है और न ही मुझे कोई सूचना मिली है।
मैं इस योजना की सभी शर्तें पूरी {"करती" if f else "करता"} हूँ और सभी ज़रूरी कागज़ जमा कर {"चुकी" if f else "चुका"} हूँ।
अतः आपसे निवेदन है कि मेरे आवेदन पर जल्द कार्रवाई की जाए। यदि कोई कमी है, तो कृपया मुझे लिखित में बताया जाए।

धन्यवाद।
{"भवदीया" if f else "भवदीय"},
{v('name')}
मोबाइल: {v('mobile')}
दिनांक: {fmt_date(today, lang)}
संलग्न: आवेदन की रसीद की प्रति"""
        return subject, body, days

    subject = f"No action for {dd} days on my {name} application (No. {v('appno')})"
    took = f", while this service normally takes about {scheme['days']} days" if scheme.get("days") else ""
    body = f"""To,
The {level},
{address(ladder_level["id"], d, lang)}

Subject: {subject}

Respected Sir / Madam,
I, {v('name')}, {"daughter / wife" if f else "son"} of {v('guardian')}, resident of {v('village')} village, {v('panchayat')} panchayat, {v('block')} block, {v('district')} district, applied for {name} on {applied} (Application No. {v('appno')}).
It has now been {dd} days{took}. I have not received any decision or information so far.
I meet all the conditions of the scheme and have submitted all required documents.
I request you to kindly take action on my application at the earliest. If anything is missing, please inform me in writing.

Thank you.
Yours faithfully,
{v('name')}
Mobile: {v('mobile')}
Date: {fmt_date(today, lang)}
Enclosed: Copy of application receipt"""
    return subject, body, days
