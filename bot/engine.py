"""Conversation logic, independent of WhatsApp so it can be tested and simulated.

Engine.handle(session, text, voice) -> list of outgoing messages:
    {"type": "text", "body": str}
    {"type": "buttons", "body": str, "buttons": [{"id": str, "title": str}]}   (max 3 buttons, title <= 20 chars)
Button presses come back as their id, so they go through the same parsing as typed or spoken replies.
`session` is a plain JSON-serialisable dict the caller stores between messages.
"""
import datetime as dt
import re

import letter
from data import pick
from panchayat import PanchayatMixin
from texts import MONTHS, T

PAGE = 8
MAX_TEXT = 3800  # WhatsApp allows 4096 characters per text message

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
WORD_NUMS = {
    "zero": 0, "shunya": 0, "शून्य": 0, "जीरो": 0, "जिरो": 0, "ज़ीरो": 0, "one": 1, "ek": 1, "एक": 1, "two": 2, "do": 2, "दो": 2, "three": 3, "teen": 3, "तीन": 3,
    "four": 4, "char": 4, "chaar": 4, "चार": 4, "five": 5, "paanch": 5, "panch": 5, "पांच": 5, "पाँच": 5,
    "six": 6, "chhah": 6, "chhe": 6, "छह": 6, "छः": 6, "छे": 6, "seven": 7, "saat": 7, "सात": 7, "eight": 8, "aath": 8, "आठ": 8,
    "nine": 9, "nau": 9, "नौ": 9, "ten": 10, "das": 10, "दस": 10, "eleven": 11, "gyarah": 11, "ग्यारह": 11, "twelve": 12, "barah": 12, "बारह": 12,
}
YES = {"yes", "y", "haan", "han", "ha", "haa", "ok", "okay", "हाँ", "हां", "हा", "हाँजी", "हांजी", "जी", "सही", "ठीक", "बिल्कुल", "bilkul", "correct", "sahi"}
NO = {"no", "n", "nahi", "nahin", "nhi", "नहीं", "नही", "ना", "गलत", "ग़लत", "galat", "wrong"}
# Whole-message greetings / "start over" words, in the spellings speech-to-text produces too.
GREETINGS = {"hi", "hello", "hey", "namaste", "namaskar", "नमस्ते", "नमस्कार", "हाय", "हेलो", "हैलो", "हलो", "start", "शुरू"}
TO_MENU = {"0", "zero", "शून्य", "जीरो", "जिरो", "ज़ीरो", "home", "होम"}
MENU_WORDS = {"menu", "मेनू", "मेनु", "मेन्यू", "मैन्यू"}  # anywhere in a short message: "मुख्य मेनू", "main menu"


def wants_menu(norm, voice=False):
    """'greet' (show welcome too), 'menu', or None."""
    toks = tokens(norm)
    if norm in GREETINGS or (voice and norm == "है"):  # Whisper writes a spoken "Hi" as the Hindi word "है"
        return "greet"
    if norm in TO_MENU or (toks and len(toks) <= 4 and set(toks) & MENU_WORDS):
        return "menu"
    return None
DELETE = {"delete", "मिटाएँ", "मिटाएं", "मिटाओ", "मिटा दो"}
TO_EN = {"english", "इंग्लिश", "अंग्रेज़ी", "अंग्रेजी"}
TO_HI = {"hindi", "हिंदी", "हिन्दी"}
SKIP = {"skip", "छोड़ें", "छोड़े", "छोड़ो", "छोड़ दें", "पता नहीं", "नहीं पता", "-", "na", "n/a"}

PROFILE_FIELDS = ["name", "guardian", "gender", "village", "panchayat", "block", "district"]
CASE_FIELDS = ["appno", "date", "level"]
FREE_TEXT = {"name", "guardian", "village", "panchayat", "block", "district", "appno"}


# Common words that appear in almost every scheme description; useless as search terms.
STOP = {"है", "हैं", "था", "थी", "के", "की", "का", "को", "में", "से", "पर", "और", "या", "नहीं", "लिए", "कोई", "क्या", "कैसे",
        "हम", "मैं", "मेरी", "मेरा", "मेरे", "मुझे", "हमें", "हमारा", "आप", "चाहिए", "वाली", "वाला", "बारे", "बताइए", "बताओ",
        "झारखंड", "योजना", "सरकार", "सरकारी", "jharkhand", "yojana", "scheme", "the", "for", "and", "what", "want", "need"}


def normalize(s):
    return " ".join((s or "").translate(DEV_DIGITS).lower().strip(" .।!?,").split())


def tokens(norm):
    return [t for t in re.split(r"[\s,.।!?]+", norm) if t]


def number(norm):
    """A menu number from '3', '३', 'तीन', 'option 3', 'नंबर तीन'. Only for short replies."""
    toks = tokens(norm)
    if not toks or len(toks) > 4:
        return None
    for t in toks:
        if t.isdigit() and len(t) <= 2:
            return int(t)
        if t in WORD_NUMS:
            return WORD_NUMS[t]
    return None


HINDI_NUMS = {w: n for w, n in WORD_NUMS.items() if re.search("[\u0900-\u097f]", w)}


def _plain(word):
    """Drop nasal marks and nukta, which speech-to-text gets wrong most often (पाच / पाँच)."""
    return re.sub("[\u0901\u0902\u0903\u093c]", "", word)


def _one_edit(a, b):
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def spoken_number(norm):
    """Menu number from a voice transcript, forgiving one-letter mishearings: साथ -> 7, आग -> 8, तीम -> 3, पाच -> 5."""
    n = number(norm)
    toks = tokens(norm)
    if n is not None or not toks or len(toks) > 4:
        return n
    for t in toks:
        pt = _plain(t)
        if len(pt) < 2:
            continue
        for word, value in HINDI_NUMS.items():
            if _one_edit(pt, _plain(word)):
                return value
    return None


# Words that clearly ask for one scheme-menu action; checked before asking the model.
ACTION_WORDS = {
    3: ("कागज", "काग़ज", "दस्तावेज", "डॉक्यूमेंट", "document", "papers"),
    2: ("पात्र", "योग्य", "eligible", "eligibility", "मिलेगा क्या", "मिल सकता"),
    6: ("शिकायत", "complaint", "grievance", "पत्र बना"),
    5: ("क्या बोल", "क्या कहूँ", "क्या कहें", "बात कैसे", "what to say"),
    4: ("कहाँ जा", "कहां जा", "किससे मिल", "कहाँ आवेदन", "कहां आवेदन", "where to", "office", "दफ्तर", "कार्यालय"),
    1: ("जानकारी", "details", "क्या मिलेगा", "कितना पैसा", "benefit"),
}


def action_from_words(norm):
    for action, words in ACTION_WORDS.items():
        if any(w in norm for w in words):
            return action
    return None


UNSURE = {"पता नहीं", "नहीं पता", "मालूम नहीं", "नहीं मालूम", "pata nahi", "don't know", "dont know", "not sure"}


def yes_no(norm):
    if norm in UNSURE:
        return None
    if norm in YES:
        return True
    if norm in NO:
        return False
    toks = set(tokens(norm))
    if toks & NO:
        return False
    if toks & YES:
        return True
    return None


def parse_date(raw, today):
    s = normalize(raw)
    m = re.search(r"(\d{1,4})\s*(दिन|days?|din)", s)
    if m:
        return today - dt.timedelta(days=int(m.group(1)))
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", s)
        if m:
            d, mo, y = map(int, m.groups())
        else:
            word = r"([a-zऀ-ॿ]+)"
            m = re.search(r"(\d{1,2})\s*" + word + r"\s*,?\s*(\d{4})?", s) or None
            n = re.search(word + r"\s+(\d{1,2})\s*,?\s*(\d{4})?", s) if not (m and m.group(2) in MONTHS) else None
            if m and m.group(2) in MONTHS:
                d, mo, y = int(m.group(1)), MONTHS[m.group(2)], int(m.group(3) or today.year)
            elif n and n.group(1) in MONTHS:
                d, mo, y = int(n.group(2)), MONTHS[n.group(1)], int(n.group(3) or today.year)
            else:
                return None
            try:
                if dt.date(y, mo, d) > today and not (m and m.group(3)) and not (n and n.group(3)):
                    y -= 1  # "1 August" in October means this year's August; in January it means last year's
            except ValueError:
                return None
    if y < 100:
        y += 2000
    try:
        date = dt.date(y, mo, d)
    except ValueError:
        return None
    return date if date <= today else None


def txt(body):
    return {"type": "text", "body": body}


def btns(body, pairs):
    return {"type": "buttons", "body": body[:1000], "buttons": [{"id": i, "title": t[:20]} for i, t in pairs]}


def chunk(messages):
    """Split long text messages at line breaks so each fits WhatsApp's limit."""
    out = []
    for m in messages:
        if m["type"] != "text" or len(m["body"]) <= MAX_TEXT:
            out.append(m)
            continue
        part = ""
        for line in m["body"].split("\n"):
            while len(line) > MAX_TEXT:
                out.append(txt(line[:MAX_TEXT]))
                line = line[MAX_TEXT:]
            if len(part) + len(line) + 1 > MAX_TEXT:
                out.append(txt(part))
                part = ""
            part += ("\n" if part else "") + line
        if part:
            out.append(txt(part))
    return out


class Engine(PanchayatMixin):
    def __init__(self, data, today=None, intent=None, public_url=""):
        self.d = data
        self.public_url = public_url.rstrip("/")
        self._today = today
        self.intent = intent  # optional local language model for messages plain parsing can't handle (intent.py)

    @property
    def today(self):
        return self._today or dt.date.today()

    # ------------------------------------------------------------ entry point
    def handle(self, sess, text, voice=False):
        sess.setdefault("lang", "hi")
        raw = (text or "").strip()
        norm = normalize(raw)
        out = []
        state = sess.get("state")
        if voice and raw and state not in ("field", "confirm_field"):
            heard = raw
            menu = state in ("main", "list", "scheme") or (state == "field" and sess.get("field") == "level")
            guess = spoken_number(norm) if menu and yes_no(norm) is None else None
            if guess is not None and number(norm) is None:
                heard, raw, norm = f"{raw} → {guess}", str(guess), str(guess)
            out.append(txt(self.t(sess, "heard_prefix", v=heard)))

        if norm in TO_EN or norm in TO_HI:
            sess["lang"] = "en" if norm in TO_EN else "hi"
            out += self.main(sess)
        elif norm in DELETE:
            lang = sess["lang"]
            sess.clear()
            sess["lang"] = lang
            out.append(txt(self.t(sess, "deleted")))
        elif wants_menu(norm, voice) or not sess.get("state"):
            out += self.main(sess, welcome=not sess.get("state") or wants_menu(norm, voice) == "greet")
        else:
            out += getattr(self, "on_" + sess["state"])(sess, raw, norm, voice)
        return chunk(out)

    # ------------------------------------------------------------ helpers
    def t(self, sess, key, **kw):
        s = T[sess["lang"]][key]
        return s.format(**kw) if kw else s

    def L(self, sess, obj):
        return pick(obj, sess["lang"])

    def scheme(self, sess):
        return self.d["byId"][sess["scheme"]]

    def ordered(self, schemes):
        return sorted(schemes, key=lambda s: (s["source"] != "curated", pick(s["name"], "en").lower()))

    # ------------------------------------------------------------ menus and lists
    def main(self, sess, welcome=False):
        sess["state"] = "main"
        items = "\n".join(f"{i}. {g['icon']} {self.L(sess, g)}" for i, g in enumerate(self.d["groups"], 1))
        if self.d.get("panchayats"):
            items += f"\n{len(self.d['groups']) + 1}. {self.t(sess, 'p_menu_item')}"
        out = [txt(self.t(sess, "welcome"))] if welcome else []
        return out + [txt(self.t(sess, "menu", items=items))]

    def on_main(self, sess, raw, norm, voice):
        n = number(norm)
        groups = self.d["groups"]
        if n == len(groups) + 1 and self.d.get("panchayats"):
            return self.start_panchayat(sess)
        if n and 1 <= n <= len(groups):
            g = groups[n - 1]
            ids = [s["id"] for s in self.ordered(s for s in self.d["schemes"] if g["id"] in s["groups"])]
            return self.show_list(sess, ids, f"{g['icon']} {self.L(sess, g)}")
        return self.understand_main(sess, raw)

    # ------------------------------------------------------------ meaning (local model)
    def understood(self, sess, label):
        return txt(self.t(sess, "understood", v=label))

    def ask_model(self, raw, options, context):
        """options: list of (key, label). Returns (key or None, search words). Never raises."""
        if not self.intent or len(raw.strip()) < 2:
            return None, ""
        return self.intent.choose(raw, options, context)

    def open_group(self, sess, g, intro=None):
        ids = [s["id"] for s in self.ordered(s for s in self.d["schemes"] if g["id"] in s["groups"])]
        return self.show_list(sess, ids, f"{g['icon']} {self.L(sess, g)}", intro=intro)

    def understand_main(self, sess, raw):
        groups = {f"group_{g['id']}": g for g in self.d["groups"]}
        schemes = {f"scheme_{s['id']}": s for s in self.d["schemes"] if s["source"] == "curated"}
        options = [(k, f"{g['hi']} / {g['en']}") for k, g in groups.items()] + \
                  [(k, f"{s['name']['hi']} / {s['name']['en']} — {s['benefit']['en'][:70]}") for k, s in schemes.items()]
        if self.d.get("panchayats"):
            options.append(("panchayat", "पंचायत का पैसा, बजट, विकास के काम, सड़क-नाली का हिसाब / panchayat funds, budget and works"))
        key, words = self.ask_model(raw, options, "The bot showed its main menu of groups and main schemes.")
        if key == "panchayat":
            return [self.understood(sess, self.t(sess, "p_menu_item"))] + self.start_panchayat(sess)
        if key in groups:
            g = groups[key]
            return [self.understood(sess, f"{g['icon']} {self.L(sess, g)}")] + self.open_group(sess, g)
        if key in schemes:
            return [self.understood(sess, self.L(sess, schemes[key]["name"]))] + self.show_scheme(sess, schemes[key]["id"])
        if words:
            found = self.search(sess, words)
            if sess.get("state") == "list":
                return found
        return self.search(sess, raw)

    def show_list(self, sess, ids, title, page=0, intro=None):
        sess.update(state="list", list=ids, list_title=title, page=page)
        chunk_ids = ids[page * PAGE:(page + 1) * PAGE]
        lines = [f"{i}. {self.L(sess, self.d['byId'][sid]['name'])}" for i, sid in enumerate(chunk_ids, 1)]
        if len(ids) > (page + 1) * PAGE or page:
            lines.append(self.t(sess, "more"))
        lines.append(self.t(sess, "to_menu"))
        head = (intro + "\n\n" if intro else "") + self.t(sess, "list_head", title=title)
        if len(ids) > PAGE:
            head += f" ({page * PAGE + 1}–{min(len(ids), (page + 1) * PAGE)} / {len(ids)})"
        return [txt(head + "\n\n" + "\n".join(lines))]

    def on_list(self, sess, raw, norm, voice):
        n, ids, page = number(norm), sess["list"], sess.get("page", 0)
        if n == 9 and len(ids) > PAGE:
            nxt = page + 1 if len(ids) > (page + 1) * PAGE else 0
            return self.show_list(sess, ids, sess["list_title"], nxt)
        if n and 1 <= n <= PAGE and page * PAGE + n - 1 < len(ids):
            return self.show_scheme(sess, ids[page * PAGE + n - 1])
        shown = ids[page * PAGE:(page + 1) * PAGE]
        options = [(f"item_{i}", f"{self.d['byId'][sid]['name']['hi']} / {self.d['byId'][sid]['name']['en']}")
                   for i, sid in enumerate(shown, 1)]
        if len(ids) > PAGE:
            options.append(("more", "और योजनाएँ / more schemes / next page"))
        options.append(("other_topic", "asks for a different need, group or scheme that is not in this list"))
        key, _ = self.ask_model(raw, options, f"The bot showed a numbered list of schemes: {sess['list_title']}.")
        if key == "more":
            return self.on_list(sess, "9", "9", voice)
        if key and key.startswith("item_"):
            sid = shown[int(key[5:]) - 1]
            return [self.understood(sess, self.L(sess, self.d["byId"][sid]["name"]))] + self.show_scheme(sess, sid)
        if action_from_words(norm):
            return [txt(self.t(sess, "pick_first"))] + self.show_list(sess, ids, sess["list_title"], page)
        return self.understand_main(sess, raw)

    def search(self, sess, raw):
        q = normalize(raw)
        words = [w for w in tokens(q) if len(w) >= 3 and w not in STOP]
        if not words:
            return [txt(self.t(sess, "not_understood"))]
        scored = []
        for s in self.d["schemes"]:
            name = " ".join(s["name"].values()).lower()
            rest = " ".join([s["benefit"].get("en", ""), s["benefit"].get("hi", "")]).lower()
            score = sum(3 if w in name else 1 if w in rest else 0 for w in words)
            if score:
                scored.append((-score, s["source"] != "curated", s["id"]))
        if not scored:
            return [txt(self.t(sess, "no_results", q=raw) + "\n\n" + self.t(sess, "not_understood"))]
        ids = [sid for *_, sid in sorted(scored)]
        return self.show_list(sess, ids, self.t(sess, "search_head", q=raw).strip("*"))

    # ------------------------------------------------------------ scheme
    def show_scheme(self, sess, sid):
        sess.update(state="scheme", scheme=sid)
        s = self.scheme(sess)
        parts = [f"*{self.L(sess, s['name'])}*", self.L(sess, s["benefit"])]
        if not s["reviewed"]:
            parts.append(self.t(sess, "unverified"))
        parts.append(self.t(sess, "scheme_menu"))
        return [txt("\n\n".join(p for p in parts if p))]

    def on_scheme(self, sess, raw, norm, voice):
        n = number(norm)
        actions = {1: self.about, 2: self.start_elig, 3: self.docs, 4: self.where, 5: self.say, 6: self.start_grief}
        if n in actions:
            return actions[n](sess)
        if yes_no(norm) is not None:
            return [txt(self.t(sess, "next_hint"))]
        a = action_from_words(norm)
        if a:
            return actions[a](sess)
        labels = T["hi"]["actions"]
        options = [(f"action_{i}", f"{labels[i - 1]} / {T['en']['actions'][i - 1]}") for i in actions] + \
                  [("other_scheme", "asks about a different scheme or topic / कोई दूसरी योजना")]
        key, _ = self.ask_model(raw, options, f"The user is looking at the scheme \"{self.scheme(sess)['name']['en']}\" and its menu.")
        if key and key.startswith("action_"):
            i = int(key[7:])
            return [self.understood(sess, self.t(sess, "actions")[i - 1])] + actions[i](sess)
        if key == "other_scheme" or not self.intent:
            return self.understand_main(sess, raw)
        return [txt(self.t(sess, "not_understood")), txt(self.t(sess, "next_hint"))]

    def about(self, sess):
        s = self.scheme(sess)
        lines = [f"*{self.L(sess, s['name'])}*", "", self.t(sess, "benefit"), self.L(sess, s["benefit"])]
        lines += [f"• {b}" for b in (self.L(sess, s["benefits"]) or [])[:20]]
        lines += ["", f"{self.t(sess, 'dept')}: {self.L(sess, s['dept'])}"]
        if s.get("sourceUrl"):
            lines.append(self.t(sess, "source", url=s["sourceUrl"]))
        return [txt("\n".join(lines)), txt(self.t(sess, "next_hint"))]

    def docs(self, sess, intro=None):
        s = self.scheme(sess)
        body = (intro + "\n\n" if intro else "") + self.t(sess, "docs_head") + "\n" + "\n".join(f"☐ {d}" for d in self.L(sess, s["docs"]))
        return [txt(body), txt(self.t(sess, "next_hint"))]

    def where(self, sess):
        s = self.scheme(sess)
        if s["source"] == "curated":
            lines = [self.t(sess, "where"), self.L(sess, s["where"]), "", self.t(sess, "whom"), self.L(sess, s["official"]), ""]
            if s.get("portal"):
                lines.append(f"{self.t(sess, 'portal')}: {s['portal']}")
            if s.get("helpline"):
                lines.append(f"{self.t(sess, 'helpline')}: {s['helpline']}")
            lines += ["", self.t(sess, "days", n=s["days"])]
        else:
            lines = [self.t(sess, "how_apply")]
            for mode in self.L(sess, s["process"]) or []:
                m = mode.get("mode") or ""
                label = self.t(sess, "offline") if "offline" in m.lower() else self.t(sess, "online") if "online" in m.lower() else m
                lines += ["", f"_{label}_"] + [f"{i}. {step}" for i, step in enumerate(mode["steps"], 1)]
            lines += ["", self.t(sess, "whom"), self.t(sess, "official_generic", dept=self.L(sess, s["dept"])), "", self.t(sess, "no_days")]
            links = list(dict.fromkeys(u for u in [s.get("portal"), *s.get("links", [])] if u))[:3]
            if links:
                lines += [""] + [f"🌐 {u}" for u in links]
        return [txt("\n".join(lines)), txt(self.t(sess, "after")), txt(self.t(sess, "next_hint"))]

    def say(self, sess):
        s, p = self.scheme(sess), sess.get("profile", {})
        script = self.t(sess, "say_script", name=p.get("name") or "____", village=p.get("village") or "____",
                        panchayat=p.get("panchayat") or "____", scheme=self.L(sess, s["name"]),
                        docs=", ".join(self.L(sess, s["docs"])[:6]))
        return [txt(self.t(sess, "say_head")), txt(script), txt(self.t(sess, "refused")), txt(self.t(sess, "next_hint"))]

    # ------------------------------------------------------------ eligibility
    def start_elig(self, sess):
        s = self.scheme(sess)
        sess.update(state="elig", qi=0, answers=[])
        intro = self.t(sess, "elig_intro")
        if s["source"] != "curated":
            intro = self.t(sess, "elig_intro_imported") + "\n" + intro
        return [txt(intro)] + self.ask_q(sess)

    @staticmethod
    def eligible_answer(s, i):
        answers = s.get("eligible_answers") or []
        return answers[i] if i < len(answers) else True  # imported conditions are all "this applies to me" = yes

    def ask_q(self, sess):
        qs = self.L(sess, self.scheme(sess)["questions"])
        i = sess["qi"]
        return [btns(self.t(sess, "question", i=i + 1, n=len(qs), q=qs[i]),
                     [("yes", self.t(sess, "yes")), ("no", self.t(sess, "no")), ("menu", self.t(sess, "menu_btn"))])]

    def model_yes_no(self, sess, raw, question):
        ans = self.intent.yes_no(raw, question) if self.intent and len(raw.strip()) >= 2 else None
        return ans

    def answer(self, sess, raw, norm, question):
        """Yes/no answer. A bare हाँ/नहीं counts as is; a sentence ("नहीं, कोई पेंशन नहीं मिलती") is read against the
        question by the model, because a "नहीं" inside it can mean "yes, that's true" for a negative question."""
        if not self.intent or len(tokens(norm)) <= 2:
            ans = yes_no(norm)
            if ans is not None or not self.intent:
                return ans, False
        ans = self.model_yes_no(sess, raw, question)
        return ans, ans is not None

    def on_elig(self, sess, raw, norm, voice):
        ans, by_model = self.answer(sess, raw, norm, self.L(sess, self.scheme(sess)["questions"])[sess["qi"]])
        if by_model:
            word = "yes" if ans else "no"
            return [self.understood(sess, self.t(sess, word))] + self.on_elig(sess, word, word, voice)
        if ans is None:
            return [txt(self.t(sess, "yn_hint"))] + self.ask_q(sess)
        s = self.scheme(sess)
        sess.setdefault("answers", [])[sess["qi"]:] = [ans]
        if ans != self.eligible_answer(s, sess["qi"]):
            others = self.ordered(o for o in self.d["schemes"] if o["id"] != s["id"] and set(o["groups"]) & set(s["groups"]))
            out = [txt(self.t(sess, "not_eligible"))]
            if others:
                return out + self.show_list(sess, [o["id"] for o in others], self.t(sess, "try_others").rstrip(":"))
            sess["state"] = "scheme"
            return out + [txt(self.t(sess, "next_hint"))]
        sess["qi"] += 1
        qs = self.L(sess, s["questions"])
        if sess["qi"] < len(qs):
            return self.ask_q(sess)
        sess["state"] = "elig_confirm"
        items = "\n".join(f"• {q[:140]} — *{self.t(sess, 'yes' if a else 'no')}*" for q, a in zip(qs[:12], sess["answers"]))
        return [btns(self.t(sess, "elig_summary", items=items),
                     [("yes", self.t(sess, "yes_correct")), ("no", self.t(sess, "no_redo"))])]

    def on_elig_confirm(self, sess, raw, norm, voice):
        ans, _ = self.answer(sess, raw, norm, "Are all these answers correct?")
        if ans is None:
            return [txt(self.t(sess, "yn_hint"))]
        if not ans:
            return self.start_elig(sess)
        sess.setdefault("eligible", {})[sess["scheme"]] = {"on": self.today.isoformat(), "via": "voice" if voice else "button"}
        sess["state"] = "scheme"
        return self.docs(sess, intro=self.t(sess, "elig_ok"))

    # ------------------------------------------------------------ complaint letter
    def levels(self, sess):
        central = self.scheme(sess).get("central")
        return [l for l in self.d["ladder"] if l["id"] != "central" or central]

    def start_grief(self, sess):
        sess["g"] = {}
        sess.pop("g_kind", None)
        out = [txt(self.t(sess, "grief_intro"))]
        prof = {k: v for k, v in sess.get("profile", {}).items() if v and k in PROFILE_FIELDS}
        if prof:
            sess["state"] = "reuse"
            info = "\n".join(f"• {self.field_label(sess, k)} {self.show_value(sess, k, v)}" for k, v in prof.items())
            return out + [btns(self.t(sess, "reuse", info=info), [("yes", self.t(sess, "yes")), ("no", self.t(sess, "no"))])]
        return out + self.ask_next(sess)

    def field_label(self, sess, k):
        return self.t(sess, "f_" + k).split("?")[0].split("(")[0].strip(" —") + ":"

    def show_value(self, sess, k, v):
        if k == "gender":
            return self.t(sess, "female" if v == "f" else "male")
        if k == "date" and v:
            return letter.fmt_date(dt.date.fromisoformat(v), sess["lang"])
        return v

    def on_reuse(self, sess, raw, norm, voice):
        ans, _ = self.answer(sess, raw, norm, "Should we reuse the details from last time?")
        if ans is None:
            return [txt(self.t(sess, "yn_hint"))]
        if ans:
            sess["g"].update({k: v for k, v in sess.get("profile", {}).items() if v and k in PROFILE_FIELDS})
        return self.ask_next(sess)

    def ask_next(self, sess):
        g, rti = sess["g"], sess.get("g_kind") == "rti"
        for f in PROFILE_FIELDS + ([] if rti else CASE_FIELDS):
            if f not in g:
                sess.update(state="field", field=f)
                return [self.prompt(sess, f)]
        return self.finish_rti(sess) if rti else self.finish_grief(sess)

    def prompt(self, sess, f):
        if f == "gender":
            return btns(self.t(sess, "f_gender"), [("f", self.t(sess, "female")), ("m", self.t(sess, "male"))])
        if f == "level":
            items = "\n".join(f"{i}. {self.L(sess, l)}" for i, l in enumerate(self.levels(sess), 1))
            return txt(self.t(sess, "f_level", items=items))
        return txt(self.t(sess, "f_" + f))

    def on_field(self, sess, raw, norm, voice):
        f, g = sess["field"], sess["g"]
        if norm in SKIP and f != "level":
            g[f] = None
            return self.ask_next(sess)
        if f == "gender":
            val = {"f": "f", "female": "f", "woman": "f", "महिला": "f", "स्त्री": "f", "1": "f",
                   "m": "m", "male": "m", "man": "m", "पुरुष": "m", "आदमी": "m", "2": "m"}.get(norm)
            if not val:
                return [self.prompt(sess, f)]
            g[f] = val
            return self.ask_next(sess)
        if f == "level":
            n, levels = number(norm), self.levels(sess)
            if not n or not 1 <= n <= len(levels):
                key, _ = self.ask_model(raw, [(f"level_{i}", f"{l['hi']} / {l['en']}") for i, l in enumerate(levels, 1)],
                                        "The bot asked whom the complaint letter should be addressed to.")
                n = int(key[6:]) if key else None
            if not n or not 1 <= n <= len(levels):
                return [txt(self.t(sess, "bad_choice")), self.prompt(sess, f)]
            g[f] = levels[n - 1]["id"]
            return self.ask_next(sess)
        if f == "date":
            d = parse_date(raw, self.today)
            if not d:
                return [txt(self.t(sess, "bad_date"))]
            value, shown = d.isoformat(), letter.fmt_date(d, sess["lang"])
        else:
            value = shown = " ".join(raw.split())
            if not value:
                return [self.prompt(sess, f)]
        if voice:  # read back what we heard and wait for a spoken / tapped "yes"
            sess.update(state="confirm_field", pending=value)
            return [btns(self.t(sess, "heard", v=shown), [("yes", self.t(sess, "yes_correct")), ("no", self.t(sess, "no_redo"))])]
        g[f] = value
        return self.ask_next(sess)

    def on_confirm_field(self, sess, raw, norm, voice):
        ans = yes_no(norm)
        if ans:
            sess["g"][sess["field"]] = sess.pop("pending")
            return self.ask_next(sess)
        sess["state"] = "field"
        sess.pop("pending", None)
        if ans is False:
            return [self.prompt(sess, sess["field"])]
        return self.on_field(sess, raw, norm, voice)  # they gave a new answer instead of yes/no

    def finish_grief(self, sess):
        s, g = self.scheme(sess), sess["g"]
        sess["profile"] = {**sess.get("profile", {}), **{k: g.get(k) for k in PROFILE_FIELDS}}
        levels = self.levels(sess)
        lvl = next((l for l in levels if l["id"] == g.get("level")), levels[0])
        wa = re.sub(r"\D", "", sess.get("wa", ""))
        d = {**g, "date": dt.date.fromisoformat(g["date"]) if g.get("date") else None, "mobile": wa[-10:] if wa else None}
        subject, body, days = letter.build(s, lvl, d, sess["lang"], today=self.today)

        out = []
        if days is not None and s.get("days"):
            key = "late" if days > s["days"] else "not_late"
            out.append(txt(self.t(sess, key, d=days, n=s["days"], x=abs(days - s["days"]))))
        elif days is not None:
            out.append(txt(self.t(sess, "since", d=days)))
        nxt = levels.index(lvl) + 1
        next_step = self.L(sess, levels[nxt]) + " — " + self.L(sess, levels[nxt]["tip"]) if nxt < len(levels) else self.t(sess, "ladder_end")
        out += [txt(self.t(sess, "letter_ready")), txt(self.t(sess, "subject", s=subject)), txt(body),
                txt(self.t(sess, "how_send", next=next_step)), txt(self.t(sess, "privacy"))]
        sess["state"] = "scheme"
        sess.pop("g", None)
        sess.pop("field", None)
        return out
