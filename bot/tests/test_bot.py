"""Run from the project folder:  python3 -m unittest discover -s bot/tests -v"""
import datetime as dt
import gzip
import hashlib
import hmac
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import data  # noqa: E402
import engine as eng  # noqa: E402
import server  # noqa: E402
import voice  # noqa: E402
import whatsapp  # noqa: E402
import panchayat  # noqa: E402

DATA = data.load()
TODAY = dt.date(2026, 10, 15)


def bodies(msgs):
    return "\n".join(m["body"] for m in msgs)


class Chat:
    """Drive the engine like a user would."""
    def __init__(self, lang="hi"):
        self.e = eng.Engine(DATA, today=TODAY)
        self.s = {"wa": "919812345678", "lang": lang}

    def say(self, text, voice=False):
        self.last = self.e.handle(self.s, text, voice=voice)
        return bodies(self.last)

    def open_scheme(self, sid):
        self.say("0")
        self.e.show_scheme(self.s, sid)


class TestParsing(unittest.TestCase):
    def test_data_matches_web_app(self):
        self.assertEqual(len(DATA["schemes"]), 101)
        self.assertEqual(len(DATA["groups"]), 12)
        self.assertNotIn("ms-jmmsy", DATA["byId"])  # covered by the curated Maiyan entry

    def test_numbers(self):
        for s, n in [("3", 3), ("३", 3), ("तीन", 3), ("option 3", 3), ("नंबर तीन", 3), ("teen", 3), ("मुझे पेंशन के बारे में बताइए कृपया", None)]:
            self.assertEqual(eng.number(eng.normalize(s)), n, s)

    def test_spoken_numbers_forgive_one_letter(self):
        # real mishearings from Whisper large-v3-turbo on short Hindi number words
        cases = {"साथ": 7, "नमबर साथ": 7, "आग": 8, "नमबर आथ": 8, "तीम": 3, "नमबर पाच": 5, "पाच्छ": None,
                 "नमबर चे": 6, "चार": 4, "No. 9": 9, "दस,": 10, "मुझे पेंशन के बारे में बताइए": None, "नख": 9}
        for s, n in cases.items():
            self.assertEqual(eng.spoken_number(eng.normalize(s)), n, s)

    def test_voice_menu_uses_sound_alike_numbers_but_not_names(self):
        c = Chat()
        c.say("0")
        out = c.say("साथ", voice=True)  # heard for "सात" (7 = housing)
        self.assertIn("साथ → 7", out)
        self.assertEqual(c.s["state"], "list")
        c.open_scheme("pension")
        c.say("6")
        c.say("आग", voice=True)  # a name field: must stay exactly as heard
        self.assertEqual(c.s["pending"], "आग")

    def test_voice_rejects_hallucinated_transcripts(self):
        good = ["मेरा नाम सुनीता देवी है, मुझे पेंशन योजना के बारे में जानना है।", "No. 9", "हाँ?", "नमबर साथ", "₹2,500"]
        bad = ["侮旧", "चुँआब पादुषपपपपपपपपपपप", "हम हम हम हम हम हम हम हम हम हम", "हलत Sehr म Thy款 sneeze"]
        for t in good:
            self.assertTrue(voice.plausible(t), t)
        for t in bad:
            self.assertFalse(voice.plausible(t), t)

    def test_menu_words_as_whisper_writes_them(self):
        for said in ["है", "हेलो", "hello", "Namaste", "हाय"]:
            self.assertEqual(eng.wants_menu(eng.normalize(said), voice=True), "greet", said)
        for said in ["जिरो", "0", "मुख्या मेनू", "मुक है मेनू", "Main Menu", "Menu", "मुख्य मेनू"]:
            self.assertEqual(eng.wants_menu(eng.normalize(said), voice=True), "menu", said)
        for said in ["हाँ है", "है", "मुझे पेंशन योजना के बारे में मेनू में कुछ नहीं मिला"]:
            self.assertIsNone(eng.wants_menu(eng.normalize(said), voice=False), said)

    def test_spoken_menu_from_inside_a_scheme(self):
        c = Chat()
        c.open_scheme("pension")
        for said in ["है", "जिरो", "मुख्या मेनू"]:
            c.e.show_scheme(c.s, "pension")
            out = c.say(said, voice=True)
            self.assertEqual(c.s["state"], "main", said)
            self.assertIn("किस समूह", out)

    def test_yes_no(self):
        for s, v in [("हाँ।", True), ("हां जी", True), ("yes", True), ("नहीं जी", False), ("no", False), ("शायद", None)]:
            self.assertEqual(eng.yes_no(eng.normalize(s)), v, s)

    def test_dates(self):
        cases = {"01-08-2026": dt.date(2026, 8, 1), "1/8/26": dt.date(2026, 8, 1), "2026-08-01": dt.date(2026, 8, 1),
                 "1 अगस्त 2026": dt.date(2026, 8, 1), "1 अगस्त": dt.date(2026, 8, 1), "august 1": dt.date(2026, 8, 1),
                 "1 दिसंबर": dt.date(2025, 12, 1), "45 दिन पहले": TODAY - dt.timedelta(45), "45 days ago": TODAY - dt.timedelta(45),
                 "01-12-2026": None, "31-02-2026": None, "कल": None}
        for s, d in cases.items():
            self.assertEqual(eng.parse_date(s, TODAY), d, s)

    def test_chunking(self):
        long = "\n".join("पंक्ति " * 50 for _ in range(40))
        parts = eng.chunk([eng.txt(long)])
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p["body"]) <= eng.MAX_TEXT for p in parts))


class TestConversation(unittest.TestCase):
    def test_menu_group_and_scheme(self):
        c = Chat()
        self.assertIn("योजना सहायक", c.say("नमस्ते"))
        out = c.say("दो")  # spoken "two" -> elderly
        self.assertIn("बुज़ुर्ग", out)
        idx = c.s["list"].index("pension") + 1
        self.assertIn("सर्वजन पेंशन", c.say(str(idx)))
        self.assertEqual(c.s["state"], "scheme")

    def test_eligible_with_voice_confirmation(self):
        c = Chat()
        c.open_scheme("pension")
        out = c.say("2")
        self.assertEqual(c.last[-1]["type"], "buttons")
        for eligible in DATA["byId"]["pension"]["eligible_answers"]:
            out = c.say("yes" if eligible else "no")  # button ids
        self.assertIn("सरकारी नौकरी की पेंशन मिलती है? — *नहीं*", out)  # summary shows the real answers
        self.assertIn("क्या यह सब सही है", out)
        out = c.say("हाँ, सही है", voice=True)
        self.assertIn("पुष्टि हो गई", out)
        self.assertIn("आधार कार्ड", out)
        self.assertEqual(c.s["eligible"]["pension"]["via"], "voice")

    def test_not_eligible_suggests_others(self):
        c = Chat()
        c.open_scheme("maiyan")
        c.say("2")
        out = c.say("नहीं")
        self.assertIn("शायद इस योजना के पात्र नहीं", out)
        self.assertEqual(c.s["state"], "list")
        self.assertNotIn("maiyan", c.s["list"])

    def test_complaint_letter_with_voice_read_back(self):
        c = Chat()
        c.open_scheme("pension")
        c.say("6")
        out = c.say("सुनीता देवी", voice=True)
        self.assertIn("मैंने सुना: *सुनीता देवी*", out)
        self.assertNotIn("name", c.s["g"])  # not saved until confirmed
        c.say("नहीं, फिर से")
        self.assertEqual(c.s["state"], "field")
        c.say("सुनीता देवी", voice=True)
        c.say("हाँ")
        for answer in ["रामेश्वर महतो", "f", "बरियातू", "छोड़ें", "कांके", "रांची", "SSP/2026/1234"]:
            c.say(answer)
        out = c.say("1 अगस्त 2026", voice=True)
        self.assertIn("1 अगस्त 2026", out)
        c.say("हां")
        out = c.say("2")  # DC
        self.assertIn("75 दिन", out)
        self.assertIn("45 दिन ज़्यादा", out)
        self.assertIn("उपायुक्त (DC), ज़िला,\nज़िला रांची", out)
        self.assertIn("मोबाइल: 9812345678", out)
        self.assertIn("पंचायत ____", out)
        self.assertIn("भवदीया", out)
        self.assertEqual(c.s["profile"]["name"], "सुनीता देवी")
        # second complaint offers to reuse the saved profile
        out = c.say("6")
        self.assertIn("सुनीता देवी", out)
        c.say("हाँ")
        self.assertEqual(c.s["field"], "panchayat")  # skipped last time, so asked again
        c.say("हेसाग")
        self.assertEqual(c.s["field"], "appno")

    def test_imported_scheme_steps(self):
        c = Chat()
        c.open_scheme("ms-cpy")
        self.assertIn("जाँची नहीं गई", bodies(c.e.show_scheme(c.s, "ms-cpy")))
        out = c.say("4")
        self.assertIn("आवेदन कैसे करें", out)
        self.assertIn("shramadhan.jharkhand.gov.in", out)

    def test_search_and_language_switch(self):
        c = Chat()
        c.say("0")
        c.say("पेंशन")
        self.assertIn("pension", c.s["list"])
        out = c.say("English")
        self.assertIn("Which group are you in?", out)
        c.say("pension")
        self.assertIn("pension", c.s["list"])

    def test_stray_yes_on_scheme_menu(self):
        c = Chat()
        c.open_scheme("pension")
        self.assertIn("आगे:", c.say("हाँ"))

    def test_delete(self):
        c = Chat()
        c.s["profile"] = {"name": "x"}
        self.assertIn("मिटा दी गई", c.say("मिटाएँ"))
        self.assertNotIn("profile", c.s)


class FakeIntent:
    """Stand-in for the Ollama model: answers from a fixed table, records what it was asked."""
    def __init__(self, choices=None, yes_no=None):
        self.choices, self.yn, self.asked = choices or {}, yes_no or {}, []

    def choose(self, text, options, context=""):
        self.asked.append((text, [k for k, _ in options]))
        key = self.choices.get(text)
        return (key if key in [k for k, _ in options] else None), ""

    def yes_no(self, text, question):
        return self.yn.get(text)


class TestUnderstanding(unittest.TestCase):
    def chat(self, **kw):
        c = Chat()
        c.e.intent = FakeIntent(**kw)
        return c

    def test_main_menu_sentence_opens_group_or_scheme(self):
        c = self.chat(choices={"मुझे बुढ़ापे की पेंशन चाहिए": "scheme_pension", "khet ke liye paisa": "group_farmers"})
        c.say("0")
        out = c.say("मुझे बुढ़ापे की पेंशन चाहिए", voice=True)
        self.assertIn("मैंने समझा: *मुख्यमंत्री सर्वजन पेंशन योजना*", out)
        self.assertEqual((c.s["state"], c.s["scheme"]), ("scheme", "pension"))
        c.say("0")
        c.say("khet ke liye paisa")
        self.assertEqual(c.s["state"], "list")
        self.assertIn("pm-kisan", c.s["list"])

    def test_scheme_menu_by_keyword_then_meaning(self):
        c = self.chat(choices={"साथ में क्या क्या लेकर जाना होगा": "action_3"})
        c.open_scheme("pension")
        out = c.say("कौन से कागज़ लगेंगे")  # keyword: no model call
        self.assertIn("आधार कार्ड", out)
        self.assertEqual(c.e.intent.asked, [])
        out = c.say("साथ में क्या क्या लेकर जाना होगा")  # needs the model
        self.assertIn("मैंने समझा: *ज़रूरी कागज़*", out)

    def test_statement_in_a_list_keeps_the_list(self):
        c = self.chat()  # model answers "none"
        c.say("0")
        c.say("2")
        out = c.say("हम झारखंड के ही हैं")
        self.assertEqual(c.s["state"], "list")
        self.assertIn("समझ नहीं आया", out)
        out = c.say("कौन कौन से कागज़ चाहिए")
        self.assertEqual(c.s["state"], "list")
        self.assertIn("पहले नीचे की सूची से योजना का नंबर चुनें", out)

    def test_free_answer_to_eligibility_question(self):
        c = self.chat(yes_no={"मेरी उम्र 67 साल है": True})
        c.open_scheme("pension")
        c.say("2")
        out = c.say("मेरी उम्र 67 साल है", voice=True)
        self.assertIn("मैंने समझा: *हाँ*", out)
        self.assertEqual(c.s["qi"], 1)

    def test_model_never_sees_names_and_failure_falls_back(self):
        c = self.chat()
        c.open_scheme("pension")
        c.say("6")
        c.say("सुनीता देवी")  # name field: plain text, no model call
        self.assertEqual(c.e.intent.asked, [])
        c.say("0")
        out = c.say("मौसम कैसा है")  # model says none -> normal search -> not understood
        self.assertIn("कोई योजना नहीं मिली", out)

    def test_negative_question_answered_in_a_sentence(self):
        # Q3 asks "do you get a govt job pension?"; answering "no" keeps the person eligible
        c = self.chat(yes_no={"नहीं, कोई सरकारी पेंशन नहीं मिलती": False})
        c.open_scheme("pension")
        c.say("2")
        c.say("हाँ")
        c.say("हाँ")
        out = c.say("नहीं, कोई सरकारी पेंशन नहीं मिलती", voice=True)
        self.assertIn("मैंने समझा: *नहीं*", out)
        self.assertEqual(c.s["state"], "elig_confirm")

    def test_dont_know_is_not_no(self):
        self.assertIsNone(eng.yes_no(eng.normalize("पता नहीं")))
        c = Chat()
        c.open_scheme("pension")
        c.say("2")
        out = c.say("पता नहीं")
        self.assertEqual(c.s["state"], "elig")
        self.assertIn("हाँ* या *नहीं", out)

    def test_search_ignores_common_words(self):
        c = Chat()
        c.say("0")
        out = c.say("हम झारखंड के ही हैं")
        self.assertIn("समझ नहीं आया", out)
        self.assertEqual(c.s["state"], "main")

    def test_complaint_recipient_by_meaning(self):
        c = self.chat(choices={"डीसी साहब को": "level_2"})
        c.open_scheme("pension")
        c.s.update(state="field", field="level", g={k: "x" for k in eng.PROFILE_FIELDS} | {"appno": "1", "date": None})
        c.s["g"]["gender"] = "f"
        out = c.say("डीसी साहब को")
        self.assertIn("उपायुक्त (DC)", out)


SEWATAND = json.loads((Path(__file__).resolve().parents[2] / "data" / "panchayat" / "113424.json").read_text())


def fixture_panchayats():
    """Sewatand plus two made-up panchayats in another district, so tests don't depend on how much data is collected."""
    other = lambda lgd, name, block, district: {**SEWATAND, "lgd": lgd, "name": name, "block": block, "district": district}
    return {113424: SEWATAND, 900001: other(900001, "Domchanch Uttari", "Domchanch", "Koderma"),
            900002: other(900002, "Jainagar Purbi", "Jainagar", "Koderma")}


class TestPanchayat(unittest.TestCase):
    def setUp(self):
        self.c = Chat()
        self.c.e.d = {**DATA, "panchayats": fixture_panchayats()}
        self.c.e.public_url = "https://example.ts.net"
        self.c.say("नमस्ते")

    def open_sewatand(self):
        self.c.say("0")
        self.c.say("13")
        return self.c.say("सेवाटांड")  # name typed in Hindi at the first step

    def test_three_step_picker(self):
        self.c.say("0")
        out = self.c.say("13")
        self.assertIn("अपना ज़िला चुनें", out)
        self.assertIn("Hazaribagh (1 पंचायतें)", out)
        out = self.c.say("2")  # Koderma (sorted: Hazaribagh, Koderma)
        self.assertIn("Koderma — अपना प्रखंड", out)
        out = self.c.say("1")  # Domchanch
        self.assertIn("Domchanch Uttari", out)
        out = self.c.say("1")
        self.assertEqual((self.c.s["state"], self.c.s["pan"]), ("panchayat", 900001))
        # remembered next time; 7 lets the user switch
        self.c.say("0")
        self.assertIn("Domchanch Uttari पंचायत", self.c.say("13"))
        self.assertIn("अपना ज़िला चुनें", self.c.say("7"))

    def test_unknown_name_keeps_the_list(self):
        self.c.say("0")
        self.c.say("13")
        out = self.c.say("रांची")
        self.assertIn("नाम की पंचायत नहीं मिली", out)
        self.assertEqual(self.c.s["state"], "pick_panchayat")

    def test_spelling_tolerant_village_names(self):
        for a, b in [("डुमडुमा", "Dumduma"), ("डुमडुमा", "DUM-DUM"), ("सेवाटांड", "Sewatand"), ("केंदुआ", "kenduwa"), ("भीखनडीह", "bhikhnadih")]:
            self.assertEqual(panchayat.skeleton(a), panchayat.skeleton(b), (a, b))
        self.assertNotEqual(panchayat.skeleton("डुमडुमा"), panchayat.skeleton("Ragdiha"))

    def test_rupees_in_lakh(self):
        self.assertEqual(panchayat.inr(1684784), "₹16.85 लाख")
        self.assertEqual(panchayat.inr(53335), "₹53,335")
        self.assertEqual(panchayat.inr(1500), "₹1,500")

    def test_menu_item_and_overview_show_both_years(self):
        self.assertIn("13. 🏛️ मेरी पंचायत", self.c.say("0"))
        out = self.open_sewatand()
        self.assertEqual(self.c.s["state"], "panchayat")
        self.assertIn("Sewatand पंचायत", out)
        self.assertEqual(out.count("💰 20"), 2)  # never one year alone
        self.assertIn("पोर्टल eGramSwaraj के अनुसार", out)

    def test_village_search_and_work_detail(self):
        self.open_sewatand()
        self.c.say("4")
        out = self.c.say("डुमडुमा")
        self.assertEqual(self.c.s["state"], "works")
        self.assertIn("bajrangbali se durga mandap", out)
        out = self.c.say("1")
        self.assertIn("eGramSwaraj कार्य संख्या", out)

    def test_rti_application(self):
        self.open_sewatand()
        self.c.say("2")
        self.c.say("1")
        self.c.say("1")
        for a in ["सुनीता देवी", "रामेश्वर महतो", "f", "सेवाटांड", "छोड़ें", "चलकुशा", "हज़ारीबाग"]:
            out = self.c.say(a)
        self.assertIn("जन सूचना पदाधिकारी", out)
        self.assertIn("धारा 6(1)", out)
        self.assertIn("मापी पुस्तिका", out)
        self.assertIn("मोबाइल: 9812345678", out)
        self.assertEqual(self.c.s["state"], "panchayat")
        self.assertEqual(self.c.s["profile"]["panchayat_lgd"], 113424)
        self.assertNotIn("g_kind", self.c.s)
        # the complaint letter afterwards still asks its own questions
        self.c.open_scheme("pension")
        self.c.say("6")
        self.c.say("नहीं")
        self.assertEqual(self.c.s["field"], "name")

    def test_web_link(self):
        self.open_sewatand()
        self.assertIn("https://example.ts.net/panchayat.html#113424", self.c.say("6"))

    def test_static_files_never_expose_secrets(self):
        self.assertTrue(server.static_file("/panchayat.html"))
        self.assertTrue(server.static_file("/data/panchayat/113424.json"))
        for bad in ["/bot/.env", "/../bot/.env", "/%2e%2e/bot/.env", "/data/panchayat/../../bot/.env", "/bot/bot.db", "/collector/state.json"]:
            self.assertIsNone(server.static_file(bad), bad)


class FakeClient:
    live = True

    def __init__(self):
        self.sent = []

    def send(self, to, message):
        self.sent.append((to, message))

    def download_media(self, media_id):
        return b"fake-ogg", "audio/ogg"


class TestWebhookServer(unittest.TestCase):
    SECRET = "test-secret"

    def setUp(self):
        self.saved = (config.WA_APP_SECRET, config.WA_VERIFY_TOKEN, voice.enabled, voice.transcribe)
        config.WA_APP_SECRET, config.WA_VERIFY_TOKEN = self.SECRET, "verify-me"
        self.tmp = tempfile.TemporaryDirectory()
        self.client = FakeClient()
        self.bot = server.build_bot(db_path=str(Path(self.tmp.name) / "t.db"), client=self.client)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(self.bot))
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.bot.pool.shutdown(wait=True)
        self.bot.store.close()
        config.WA_APP_SECRET, config.WA_VERIFY_TOKEN, voice.enabled, voice.transcribe = self.saved
        self.tmp.cleanup()

    def post(self, payload, secret=SECRET):
        body = json.dumps(payload).encode()
        sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        req = urllib.request.Request(self.url + "/webhook", data=body, headers={"X-Hub-Signature-256": sig, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status
        except urllib.error.HTTPError as e:
            e.close()
            return e.code

    def wait(self):
        self.bot.pool.shutdown(wait=True)
        self.bot.pool = server.ThreadPoolExecutor(max_workers=8)

    @staticmethod
    def message(mid, **m):
        return {"object": "whatsapp_business_account", "entry": [{"changes": [{"field": "messages", "value": {
            "messaging_product": "whatsapp", "messages": [{"id": mid, "from": "919812345678", "timestamp": "1", **m}]}}]}]}

    def test_website_is_served_gzipped_with_safe_headers(self):
        req = urllib.request.Request(self.url + "/data/myscheme.js", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req) as r:
            self.assertEqual(r.headers["Content-Encoding"], "gzip")
            self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
            self.assertTrue(gzip.decompress(r.read()).startswith(b"// Generated by collector"))
        for page in ["/", "/panchayat.html", "/privacy.html"]:
            with urllib.request.urlopen(self.url + page) as r:
                self.assertIn(b"<html", r.read(), page)
                self.assertEqual(r.headers["Cache-Control"], "no-cache")
        with urllib.request.urlopen(self.url + "/styles.css") as r:
            stamp = r.headers["Last-Modified"]
        with self.assertRaises(urllib.error.HTTPError) as ctx:  # urllib treats 304 as an error
            urllib.request.urlopen(urllib.request.Request(self.url + "/styles.css", headers={"If-Modified-Since": stamp}))
        self.assertEqual(ctx.exception.code, 304)
        ctx.exception.close()
        req = urllib.request.Request(self.url + "/bot/.env", method="HEAD")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 404)
        ctx.exception.close()

    def test_verification_handshake(self):
        with urllib.request.urlopen(self.url + "/webhook?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=42") as r:
            self.assertEqual(r.read(), b"42")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.url + "/webhook?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=42")
        self.assertEqual(ctx.exception.code, 403)
        ctx.exception.close()

    def test_rejects_bad_signature(self):
        self.assertEqual(self.post(self.message("m0", type="text", text={"body": "hi"}), secret="wrong"), 403)
        self.wait()
        self.assertEqual(self.client.sent, [])

    def test_text_button_and_duplicate(self):
        self.assertEqual(self.post(self.message("m1", type="text", text={"body": "hi"})), 200)
        self.post(self.message("m1", type="text", text={"body": "hi"}))  # WhatsApp retry: same id
        self.wait()
        self.assertEqual(len(self.client.sent), 2)  # welcome + menu, once
        self.assertIn("योजना सहायक", self.client.sent[0][1]["body"])
        self.post(self.message("m2", type="interactive", interactive={"type": "button_reply", "button_reply": {"id": "menu", "title": "मेनू"}}))
        self.wait()
        self.assertIn("किस समूह", self.client.sent[-1][1]["body"])

    def test_voice_note(self):
        voice.enabled = lambda: True
        voice.transcribe = lambda audio, mime, lang: "तीन"
        self.post(self.message("m3", type="text", text={"body": "hi"}))
        self.wait()
        self.post(self.message("m4", type="audio", audio={"id": "media1", "mime_type": "audio/ogg; codecs=opus"}))
        self.wait()
        texts = [m["body"] for _, m in self.client.sent[2:]]
        self.assertIn("मैंने सुना: _तीन_", texts[0])
        self.assertIn("किसान", texts[1])  # group 3

    def test_voice_disabled_and_unsupported(self):
        voice.enabled = lambda: False
        self.post(self.message("m5", type="audio", audio={"id": "media1"}))
        self.post(self.message("m6", type="image", image={"id": "img1"}))
        self.wait()
        bodies_ = " ".join(m["body"] for _, m in self.client.sent)
        self.assertIn("आवाज़ वाले संदेश नहीं सुन पा रहा", bodies_)
        self.assertIn("लिखकर या आवाज़ में", bodies_)

    def test_retention_purge(self):
        import store, time
        st = self.bot.store
        st.save("old", {"profile": {"name": "x"}})
        st.db.execute("UPDATE sessions SET updated = ? WHERE wa_id = 'old'", (int(time.time()) - store.RETENTION - 10,))
        st.save("recent", {"lang": "en"})
        st.first_time("trigger-cleanup")
        self.assertEqual(st.get("old"), {})
        self.assertEqual(st.get("recent"), {"lang": "en"})

    def test_payload_shapes(self):
        p = whatsapp.to_payload("91", {"type": "buttons", "body": "q", "buttons": [{"id": "yes", "title": "हाँ"}]})
        self.assertEqual(p["interactive"]["action"]["buttons"][0], {"type": "reply", "reply": {"id": "yes", "title": "हाँ"}})
        self.assertEqual(whatsapp.to_payload("91", eng.txt("x"))["text"]["body"], "x")


if __name__ == "__main__":
    unittest.main()
