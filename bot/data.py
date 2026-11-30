"""Load scheme data from the web app's files so the bot and the app always show the same schemes.

- data/schemes.js   hand-written schemes (a JS file; parsed here without needing Node)
- data/myscheme.json  imported by collector/myscheme_collect.py
"""
import datetime as dt
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def js_to_json(src):
    """Turn the JS object literals in schemes.js into JSON: drop comments, quote bare keys, drop trailing commas."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif src.startswith("//", i):
            i = src.find("\n", i) if "\n" in src[i:] else n
        elif src.startswith("/*", i):
            i = src.find("*/", i) + 2
        elif c.isalpha() or c in "_$":
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$"):
                j += 1
            word, k = src[i:j], j
            while k < n and src[k] in " \t":
                k += 1
            out.append(f'"{word}"' if k < n and src[k] == ":" else word)
            i = j
        elif c == ",":
            k = i + 1
            while k < n and src[k].isspace():
                k += 1
            if k < n and src[k] in "}]":
                i += 1
                continue
            out.append(c)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def load_js_globals(path):
    text = js_to_json(Path(path).read_text())
    dec, found = json.JSONDecoder(), {}
    for m in re.finditer(r"window\.(\w+)\s*=\s*", text):
        found[m.group(1)], _ = dec.raw_decode(text, m.end())
    return found


def _both(en, hi):
    return {"en": en or [], "hi": hi or en or []}


def load(project=PROJECT):
    g = load_js_globals(Path(project) / "data" / "schemes.js")
    docs = g["DOCS"]
    curated_reviewed = bool(g.get("LAST_REVIEWED"))
    schemes = []
    for s in g["SCHEMES"]:
        schemes.append({
            **{k: s.get(k) for k in ("id", "groups", "name", "dept", "benefit", "where", "official", "portal", "helpline", "days", "central", "myscheme")},
            "source": "curated",
            "benefits": _both([], []),
            "questions": _both([q["en"] for q in s["questions"]], [q["hi"] for q in s["questions"]]),
            # eligible_if "no": the question asks about something that rules the person out
            "eligible_answers": [q.get("eligible_if", "yes") == "yes" for q in s["questions"]],
            "docs": _both([docs[k]["en"] for k in s["docs"]], [docs[k]["hi"] for k in s["docs"]]),
            "process": _both([], []),
            "links": [],
            "sourceUrl": f"https://www.myscheme.gov.in/schemes/{s['myscheme']}" if s.get("myscheme") else s.get("portal"),
            "reviewed": curated_reviewed,
        })

    covered = {s["myscheme"] for s in schemes if s.get("myscheme")}
    ms_path = Path(project) / "data" / "myscheme.json"
    imported = json.loads(ms_path.read_text())["schemes"] if ms_path.exists() else []
    today = dt.date.today().isoformat()
    for s in imported:
        if s["slug"] in covered or (s.get("closeDate") and str(s["closeDate"])[:10] < today):
            continue
        schemes.append({
            "id": s["id"], "groups": s["groups"], "name": s["name"], "dept": s["dept"], "benefit": s["benefit"],
            "where": None, "official": None, "portal": s.get("portal"), "helpline": None, "days": None,
            "central": s.get("central"), "myscheme": s["slug"], "source": "myscheme",
            "benefits": s["benefits"], "questions": s["eligibility"], "docs": s["docList"], "process": s["process"],
            "links": s.get("links", []), "sourceUrl": s["sourceUrl"], "reviewed": s.get("reviewed", False),
            "fetchedAt": s.get("fetchedAt"),
        })
    panchayats = {}
    for f in sorted((Path(project) / "data" / "panchayat").glob("[0-9]*.json")):
        r = json.loads(f.read_text())
        panchayats[r["lgd"]] = r
    return {"groups": g["GROUPS"], "ladder": g["LADDER"], "schemes": schemes, "byId": {s["id"]: s for s in schemes},
            "panchayats": panchayats}


def pick(obj, lang):
    """Language field with English fallback. Works for {en,hi} strings and lists."""
    if not obj:
        return obj
    v = obj.get(lang)
    return v if v else obj.get("en")
