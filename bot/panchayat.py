"""'मेरी पंचायत': a gram panchayat's money and works from eGramSwaraj, plus RTI applications.

Mixed into Engine (engine.py). Data comes from data/panchayat/<lgd>.json (collector/panchayat_collect.py).
Everything is phrased as "पोर्टल के अनुसार" (according to the portal): the bot shows official data and helps people
check it on the ground and ask questions; it never accuses anyone.
"""
import datetime as dt
import re

from texts import T

LIST_PAGE = 8

# Devanagari -> rough Latin, so a village typed in Hindi ("डुमडुमा") matches the portal's Roman spelling ("Dumduma").
_DEV = dict(zip(list("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"),
                ["k", "kh", "g", "gh", "n", "ch", "chh", "j", "jh", "n", "t", "th", "d", "dh", "n", "t", "th", "d", "dh",
                 "n", "p", "ph", "b", "bh", "m", "y", "r", "l", "v", "sh", "sh", "s", "h"]))
_DEV.update(dict(zip("अआइईउऊएऐओऔ", ["a", "a", "i", "i", "u", "u", "e", "ai", "o", "au"])))
_DEV.update({"ं": "n", "ँ": "n"})  # सेवाटांड -> "Sewatand"


def skeleton(word):
    """Consonant outline of a word in either script: डुमडुमा / Dumduma -> 'dmdm'. Spelling-tolerant matching."""
    w = "".join(_DEV.get(c, c) for c in word.lower().replace("\u093c", ""))  # ड़ -> ड, ज़ -> ज
    w = re.sub(r"[^a-z]", "", w).replace("ph", "f").replace("z", "j").replace("w", "").replace("v", "")  # kenduwa = केंदुआ
    w = re.sub(r"(.)h", r"\1", w)          # aspirates: dh -> d, bh -> b
    w = re.sub(r"[aeiouy]", "", w)
    return re.sub(r"(.)\1+", r"\1", w)      # doubled letters


def inr(n):
    """₹ in words people use: ₹16.85 लाख, ₹53,335."""
    n = round(n or 0)
    if abs(n) >= 100000:
        return f"₹{n / 100000:.2f} लाख"
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join(re.findall(r"\d{1,2}", head[::-1]))[::-1] if len(head) > 2 else head
        s = f"{head},{tail}"
    return ("-" if n < 0 else "") + "₹" + s


STATUS = {"hi": {"ongoing": "🔨 चल रहा", "completed": "✅ पूरा", "not_started": "⏳ पोर्टल पर अपडेट नहीं"},
          "en": {"ongoing": "🔨 ongoing", "completed": "✅ completed", "not_started": "⏳ not updated on the portal"}}


class PanchayatMixin:
    # ------------------------------------------------------------ choosing the panchayat
    # Three short numbered steps (district -> block -> panchayat); typing or saying a name works at any step.
    def start_panchayat(self, sess, change=False):
        pans = self.d.get("panchayats", {})
        mine = (sess.get("profile") or {}).get("panchayat_lgd")
        if mine in pans and not change:
            return self.show_panchayat(sess, mine)
        if not pans:
            return [self._txt(self.t(sess, "p_none"))]
        if len(pans) == 1:
            return self.show_panchayat(sess, next(iter(pans)))
        districts = sorted({p["district"] for p in pans.values()})
        if len(districts) == 1:
            return self.pick_level(sess, "block", district=districts[0])
        return self.pick_level(sess, "district")

    def pick_level(self, sess, kind, district=None, block=None, items=None, query=None):
        pans = self.d["panchayats"]
        if kind == "district":
            items = sorted({p["district"] for p in pans.values()})
            labels = [f"{d} ({sum(1 for p in pans.values() if p['district'] == d)} पंचायतें)" for d in items]
        elif kind == "block":
            items = sorted({p["block"] for p in pans.values() if p["district"] == district})
            labels = items
        else:  # gp
            items = items or sorted((k for k, p in pans.items() if p["district"] == district and p["block"] == block),
                                    key=lambda k: pans[k]["name"])
            labels = [f"{pans[k]['name']}" + ("" if block else f" ({pans[k]['block']}, {pans[k]['district']})") for k in items]
        sess.update(state="pick_panchayat", pick={"kind": kind, "items": items, "district": district, "block": block})
        head = self.t(sess, "p_pick_search", q=query) if query else self.t(sess, f"p_pick_{kind}", district=district or "", block=block or "")
        lines = [f"{i}. {lbl}" for i, lbl in enumerate(labels, 1)]
        return [self._txt(head + "\n\n" + "\n".join(lines) + "\n\n" + self.t(sess, "p_pick_tip") + "\n" + self.t(sess, "to_menu"))]

    def find_panchayats(self, raw):
        key = skeleton(raw)
        if len(key) < 2:
            return []
        pans = self.d["panchayats"]
        exact = [k for k, p in pans.items() if skeleton(p["name"]) == key]
        return exact or [k for k, p in pans.items() if key in skeleton(p["name"])]

    def on_pick_panchayat(self, sess, raw, norm, voice):
        from engine import number
        pick, n = sess.get("pick", {}), number(norm)
        items = pick.get("items", [])
        if n and 1 <= n <= len(items):
            chosen = items[n - 1]
            if pick["kind"] == "district":
                return self.pick_level(sess, "block", district=chosen)
            if pick["kind"] == "block":
                return self.pick_level(sess, "gp", district=pick["district"], block=chosen)
            return self.show_panchayat(sess, chosen)
        hits = self.find_panchayats(raw)
        if len(hits) == 1:
            return self.show_panchayat(sess, hits[0])
        if 1 < len(hits) <= 30:
            return self.pick_level(sess, "gp", items=sorted(hits, key=lambda k: self.d["panchayats"][k]["name"]), query=raw)
        return [self._txt(self.t(sess, "p_pick_none", q=raw))] + self.pick_level(sess, pick.get("kind", "district"),
                                                                                 pick.get("district"), pick.get("block"),
                                                                                 items if pick.get("kind") == "gp" else None)

    # ------------------------------------------------------------ overview and menu
    def _txt(self, body):
        return {"type": "text", "body": body}

    def pan(self, sess):
        return self.d["panchayats"][sess["pan"]]

    def show_panchayat(self, sess, lgd):
        sess.update(state="panchayat", pan=lgd)
        sess.setdefault("profile", {})["panchayat_lgd"] = lgd
        p = self.pan(sess)
        years = sorted(p["money"], reverse=True)
        lines = [self.t(sess, "p_title", name=p["name"], block=p["block"], district=p["district"]), ""]
        for fy in years[:2]:
            m = p["money"][fy]
            lines.append(self.t(sess, "p_money_line", fy=fy.replace("-20", "-"), got=inr(m["opening"] + m["received"]), spent=inr(m["spent"]), left=inr(m["unspent"])))
        latest = max(p["works"], key=lambda y: (len(p["works"][y]) > 0, y)) if p["works"] else None
        if latest:
            w = p["works"][latest]
            n = {s: sum(1 for x in w if x["status"] == s) for s in ("ongoing", "completed", "not_started")}
            lines += ["", self.t(sess, "p_works_line", fy=latest, total=len(w), cost=inr(sum(x["cost"] for x in w)), **n)]
        lines += ["", self.t(sess, "p_portal_note", date=p["fetchedAt"][:10]), "", self.t(sess, "p_menu")]
        return [self._txt("\n".join(lines))]

    def on_panchayat(self, sess, raw, norm, voice):
        from engine import number
        n = number(norm)
        actions = {1: self.p_money, 2: self.p_ongoing, 3: self.p_categories, 4: self.p_ask_village, 5: self.p_rti_pick, 6: self.p_link,
                   7: lambda sess: self.start_panchayat(sess, change=True)}
        if n in actions:
            return actions[n](sess)
        words = {1: ("पैसा", "पैसे", "हिसाब", "बजट", "fund", "money", "budget", "kitna"), 2: ("चल रहे", "चालू", "ongoing"),
                 4: ("गाँव", "गांव", "village", "मेरे गा"), 5: ("rti", "आरटीआई", "सूचना का अधिकार"), 6: ("लिंक", "link", "पूरा हिसाब"),
                 7: ("दूसरी पंचायत", "पंचायत बदल", "other panchayat", "change panchayat")}
        for a, ws in words.items():
            if any(w in norm for w in ws):
                return actions[a](sess)
        options = [(f"action_{i}", lbl) for i, lbl in enumerate(T["hi"]["p_actions"], 1)] + [("other_topic", "asks about something else / कोई योजना")]
        key, _ = self.ask_model(raw, options, f"The user is looking at the accounts of {self.pan(sess)['name']} gram panchayat.")
        if key and key.startswith("action_"):
            i = int(key[7:])
            return [self.understood(sess, self.t(sess, "p_actions")[i - 1])] + actions[i](sess)
        if key == "other_topic" or not self.intent:
            return self.understand_main(sess, raw)
        return [self._txt(self.t(sess, "not_understood")), self._txt(self.t(sess, "p_menu"))]

    # ------------------------------------------------------------ money
    def p_money(self, sess):
        p = self.pan(sess)
        parts = [self.t(sess, "p_money_head", name=p["name"])]
        for fy in sorted(p["money"], reverse=True):
            m = p["money"][fy]
            total = m["opening"] + m["received"]
            pct = round(100 * m["spent"] / total) if total else 0
            parts.append(self.t(sess, "p_money_year", fy=fy, opening=inr(m["opening"]), received=inr(m["received"]), spent=inr(m["spent"]),
                                pct=pct, left=inr(m["unspent"]), tied_left=inr(m["tied"]["unspent"]), untied_left=inr(m["untied"]["unspent"])))
        parts += [self.t(sess, "p_money_explain"), self.t(sess, "p_source", url=p["sources"]["money"])]
        return [self._txt("\n\n".join(parts)), self._txt(self.t(sess, "p_next"))]

    # ------------------------------------------------------------ works
    def _all_works(self, sess):
        p = self.pan(sess)
        return [dict(w, year=y) for y in sorted(p["works"], reverse=True) for w in p["works"][y]]

    def _work_line(self, sess, i, w):
        place = w["description"][:70] or w["location"]
        return f"{i}. {STATUS[sess['lang']][w['status']]} · {inr(w['cost'])} · {w['name']}\n   _{place}_ ({w['year']})"

    def show_works(self, sess, items, title, page=0):
        sess.update(state="works", wlist=[(w["year"], w["id"]) for w in items], wtitle=title, wpage=page)
        chunk = items[page * LIST_PAGE:(page + 1) * LIST_PAGE]
        if not items:
            return [self._txt(self.t(sess, "p_no_works")), self._txt(self.t(sess, "p_next"))]
        lines = [f"*{title}* ({page * LIST_PAGE + 1}–{page * LIST_PAGE + len(chunk)} / {len(items)})", ""]
        lines += [self._work_line(sess, i, w) for i, w in enumerate(chunk, 1)]
        lines += ["", self.t(sess, "p_work_pick")]
        if len(items) > (page + 1) * LIST_PAGE or page:
            lines.append(self.t(sess, "p_more"))
        return [self._txt("\n".join(lines))]

    def _work(self, sess, key):
        year, wid = key
        return next(dict(w, year=year) for w in self.pan(sess)["works"][year] if w["id"] == wid)

    def on_works(self, sess, raw, norm, voice):
        from engine import number
        n, keys, page = number(norm), sess["wlist"], sess.get("wpage", 0)
        items = [self._work(sess, k) for k in keys]
        if n == 9 and len(keys) > LIST_PAGE:
            nxt = page + 1 if len(keys) > (page + 1) * LIST_PAGE else 0
            return self.show_works(sess, items, sess["wtitle"], nxt)
        if n and 1 <= n <= LIST_PAGE and page * LIST_PAGE + n - 1 < len(keys):
            return self.show_work(sess, keys[page * LIST_PAGE + n - 1])
        if n == 7 or "पंचायत" in norm:
            return self.show_panchayat(sess, sess["pan"])
        return self.on_panchayat(sess, raw, norm, voice)

    def show_work(self, sess, key):
        w = self._work(sess, key)
        sess.update(state="work", work=list(key))
        body = self.t(sess, "p_work_detail", name=w["name"], status=STATUS[sess["lang"]][w["status"]], cost=inr(w["cost"]),
                      year=w["year"], plan=w["plan"] or "", desc=w["description"] or "-", place=w["location"] or "-",
                      funds=", ".join(w["funds"]) or "-", id=w["id"])
        return [self._txt(body), self._txt(self.t(sess, "p_work_menu"))]

    def on_work(self, sess, raw, norm, voice):
        from engine import number
        n = number(norm)
        if n == 1 or any(w in norm for w in ("rti", "आरटीआई", "सूचना")):
            return self.start_rti(sess, tuple(sess["work"]))
        if n == 2:
            return self.show_works(sess, [self._work(sess, k) for k in sess["wlist"]], sess["wtitle"], sess.get("wpage", 0))
        if n == 3:
            return self.show_panchayat(sess, sess["pan"])
        return self.on_panchayat(sess, raw, norm, voice)

    def p_ongoing(self, sess):
        items = [w for w in self._all_works(sess) if w["status"] == "ongoing"]
        return self.show_works(sess, items, self.t(sess, "p_ongoing_title", name=self.pan(sess)["name"]))

    def p_categories(self, sess):
        p = self.pan(sess)
        out = [self.t(sess, "p_cat_head", name=p["name"])]
        for y in sorted(p["works"], reverse=True):
            ws = p["works"][y]
            if not ws:
                continue
            cats = {}
            for w in ws:
                c = cats.setdefault(w["category"] or "अन्य", [0, 0, 0])
                c[0] += 1
                c[1] += w["cost"]
                c[2] += w["status"] == "not_started"
            rows = sorted(cats.items(), key=lambda x: -x[1][1])[:10]
            out.append(f"*{y}*: {len(ws)} " + self.t(sess, "p_works_word") + f", {inr(sum(w['cost'] for w in ws))}\n" +
                       "\n".join(f"• {c}: {n} · {inr(a)}" + (f" · {ns} ⏳" if ns else "") for c, (n, a, ns) in rows))
        out.append(self.t(sess, "p_cat_tip"))
        return [self._txt("\n\n".join(out)), self._txt(self.t(sess, "p_next"))]

    def p_ask_village(self, sess):
        sess["state"] = "village_search"
        return [self._txt(self.t(sess, "p_village_ask"))]

    def on_village_search(self, sess, raw, norm, voice):
        words = [skeleton(w) for w in re.split(r"[\s,]+", raw) if len(skeleton(w)) >= 3]
        if not words:
            return [self._txt(self.t(sess, "p_village_ask"))]
        items = []
        for w in self._all_works(sess):
            text = {skeleton(x) for x in re.split(r"[\s,()/.-]+", f"{w['description']} {w['location']}") if x}
            if any(k in text for k in words):
                items.append(w)
        if not items:
            sess["state"] = "panchayat"
            return [self._txt(self.t(sess, "p_village_none", q=raw)), self._txt(self.t(sess, "p_menu"))]
        return self.show_works(sess, items, self.t(sess, "p_village_title", q=raw))

    def p_link(self, sess):
        if not getattr(self, "public_url", ""):
            return [self._txt(self.t(sess, "p_no_link")), self._txt(self.t(sess, "p_next"))]
        return [self._txt(self.t(sess, "p_link", url=f"{self.public_url}/panchayat.html#{sess['pan']}")), self._txt(self.t(sess, "p_next"))]

    # ------------------------------------------------------------ RTI application
    def p_rti_pick(self, sess):
        items = [w for w in self._all_works(sess) if w["status"] == "ongoing"] or self._all_works(sess)
        return [self._txt(self.t(sess, "p_rti_intro"))] + self.show_works(sess, items, self.t(sess, "p_rti_pick_title"))

    def start_rti(self, sess, key):
        sess.update(g={}, g_kind="rti", rti_work=list(key))
        out = [self._txt(self.t(sess, "p_rti_start"))]
        from engine import PROFILE_FIELDS
        prof = {k: v for k, v in (sess.get("profile") or {}).items() if v and k in PROFILE_FIELDS}
        if prof:
            from engine import btns
            sess["state"] = "reuse"
            info = "\n".join(f"• {self.field_label(sess, k)} {self.show_value(sess, k, v)}" for k, v in prof.items())
            return out + [btns(self.t(sess, "reuse", info=info), [("yes", self.t(sess, "yes")), ("no", self.t(sess, "no"))])]
        return out + self.ask_next(sess)

    def finish_rti(self, sess):
        from engine import PROFILE_FIELDS
        g, p = sess["g"], self.pan(sess)
        w = self._work(sess, tuple(sess["rti_work"]))
        sess["profile"] = {**(sess.get("profile") or {}), **{k: g.get(k) for k in PROFILE_FIELDS}}
        f = g.get("gender") != "m"
        v = lambda k: g.get(k) or "____"
        wa = re.sub(r"\D", "", sess.get("wa", ""))
        today = (self._today or dt.date.today()).strftime("%d-%m-%Y")
        letter = self.t(sess, "rti_letter", name=v("name"), rel=("पति / पिता" if f else "पिता") if sess["lang"] == "hi" else ("daughter / wife of" if f else "son of"),
                        guardian=v("guardian"), village=v("village"), district=v("district"), panchayat=p["name"], block=p["block"],
                        pdistrict=p["district"], work=w["name"], wid=w["id"], desc=w["description"] or w["location"], cost=inr(w["cost"]),
                        year=w["year"], mobile=wa[-10:] or "____", date=today,
                        sign=("भवदीया" if f else "भवदीय") if sess["lang"] == "hi" else "Yours faithfully")
        sess.update(state="panchayat")
        for k in ("g", "field", "g_kind", "rti_work"):
            sess.pop(k, None)
        return [self._txt(self.t(sess, "rti_ready")), self._txt(letter), self._txt(self.t(sess, "rti_how")), self._txt(self.t(sess, "p_next"))]
