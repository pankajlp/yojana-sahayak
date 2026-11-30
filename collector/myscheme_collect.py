#!/usr/bin/env python3
"""Collect Jharkhand scheme data from myScheme.gov.in into the app's data format.

Usage (from the project folder):
    python3 collector/myscheme_collect.py              # fetch everything, write data/, write a change report
    python3 collector/myscheme_collect.py --use-cache  # rebuild outputs from collector/raw/ without network
    python3 collector/myscheme_collect.py --limit 5    # quick test on 5 schemes
    python3 collector/myscheme_collect.py --approve cpy sdsj   # mark schemes as human-reviewed
    python3 collector/myscheme_collect.py --approve-all        # mark every current scheme as reviewed

Outputs:
    data/myscheme.json     full normalised data (incl. FAQs) – for review tools / a future backend
    data/myscheme.js       what the app loads (window.MYSCHEME)
    collector/raw/         raw API responses, one folder per scheme
    collector/state.json   content hash per scheme from the last run (for change detection)
    collector/reviewed.json  slug -> hash that a human approved
    collector/reports/changes-YYYY-MM-DD.md

A scheme counts as "reviewed" only while its content hash matches the approved hash, so any change on
myScheme puts it back in the review queue automatically.

Uses the same JSON endpoints the myScheme website calls. For production use, request official
access through API Setu (apisetu.gov.in) and keep request rates low.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://www.myscheme.gov.in/api/apisetu"
SITE = "https://www.myscheme.gov.in/schemes/"
STATE = "Jharkhand"
LANGS = ("en", "hi")
DELAY = 0.5  # seconds between requests
UA = "YojanaSahayakCollector/0.1 (non-commercial welfare information app)"

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
RAW = ROOT / "raw"
REPORTS = ROOT / "reports"
STATE_FILE = ROOT / "state.json"
REVIEWED_FILE = ROOT / "reviewed.json"

# myScheme categories / tags -> app group ids (see data/schemes.js GROUPS)
CATEGORY_GROUPS = {
    "Women and Child": "women",
    "Agriculture,Rural & Environment": "farmers",
    "Education & Learning": "students",
    "Skills & Employment": "workers",
    "Business & Entrepreneurship": "business",
    "Housing & Shelter": "housing",
    "Health & Wellness": "health",
}
TAG_GROUPS = [
    (("women", "woman", "girl", "widow", "mother", "pregnan", "kishori", "maiyan"), "women"),
    (("old age", "senior", "elderly", "aged", "pension"), "elderly"),
    (("farmer", "agricultur", "kisan", "crop", "livestock", "fisher", "animal husbandry"), "farmers"),
    (("student", "scholarship", "education", "school", "college"), "students"),
    (("worker", "labour", "labor", "employment", "unemploy", "skill", "migrant"), "workers"),
    (("entrepreneur", "self-employ", "business", "loan", "msme"), "business"),
    (("house", "housing", "awas"), "housing"),
    (("ration", "food", "nfsa", "pds", "salt", "grain", "jsfss"), "food"),
    (("health", "medical", "disease", "hospital", "treatment"), "health"),
    (("disab", "divyang", "handicap", "pwd"), "disabled"),
    (("certificate", "caste", "domicile"), "papers"),
]


# ---------------------------------------------------------------- fetching

def ssl_context():
    """Verified TLS even on python.org builds of macOS Python, which ship without root certificates."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs() and os.path.exists("/etc/ssl/cert.pem"):
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


class Fetcher:
    def __init__(self, use_cache):
        self.use_cache = use_cache
        self.requests = 0
        self.ctx = None if use_cache else ssl_context()

    def get(self, url, cache_path):
        if self.use_cache:
            if cache_path.exists():
                return json.loads(cache_path.read_text())
            raise FileNotFoundError(f"not cached: {cache_path}")
        for attempt in range(4):
            if self.requests:
                time.sleep(DELAY * (attempt + 1))
            self.requests += 1
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=30, context=self.ctx) as r:
                    data = json.loads(r.read().decode("utf-8"))
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                if attempt == 3:
                    raise
                print(f"  retry {attempt + 1} for {url}: {e}", file=sys.stderr)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        return data


def search_slugs(f):
    q = json.dumps([{"identifier": "beneficiaryState", "value": STATE}])
    items, start = [], 0
    while True:
        url = f"{BASE}/search/schemes?" + urllib.parse.urlencode(
            {"lang": "en", "q": q, "keyword": "", "sort": "", "from": start, "size": 100})
        hits = f.get(url, RAW / f"_search_{start}.json")["data"]["hits"]
        items += hits["items"]
        start += 100
        if start >= hits["page"]["total"]:
            return [i["fields"] for i in items]


def fetch_scheme(f, slug):
    out = {}
    for lang in LANGS:
        d = f.get(f"{BASE}/schemes?" + urllib.parse.urlencode({"slug": slug, "lang": lang}),
                  RAW / slug / f"detail.{lang}.json")["data"]
        sid = d["_id"]
        docs = f.get(f"{BASE}/schemes/{sid}/documents?lang={lang}", RAW / slug / f"documents.{lang}.json")
        faqs = f.get(f"{BASE}/schemes/{sid}/faqs?lang={lang}", RAW / slug / f"faqs.{lang}.json")
        out[lang] = {
            "detail": d.get(lang) or {},
            "docs": ((docs.get("data") or {}).get(lang) or {}).get("documents_required") or [],
            "faqs": ((faqs.get("data") or {}).get(lang) or {}).get("faqs") or [],
        }
    return out


# ---------------------------------------------------------------- rich text -> plain lines

def inline(node, links):
    """Flatten an inline node to text, collecting link URLs."""
    if "text" in node:
        return node["text"]
    if node.get("type") == "link" and node.get("link"):
        links.append(node["link"])
    out = ""
    for c in node.get("children", []):
        if c.get("type") in ("ol_list", "ul_list"):
            continue
        piece = inline(c, links)
        # Translated (hi) text often drops the spaces between styled pieces; restore them.
        if out and piece and not out[-1].isspace() and not piece[0].isspace() and piece[0] not in ".,;:)।":
            out += " "
        out += piece
    return out


def lines(nodes, links=None, depth=0):
    """Rich-text node list -> list of plain strings (one per paragraph / list item)."""
    links = [] if links is None else links
    out = []
    for n in nodes or []:
        t = n.get("type")
        if t in ("ol_list", "ul_list"):
            out += lines(n.get("children"), links, depth)
            continue
        if t == "table":
            out += table_lines(n, links)
            continue
        text = " ".join(inline(n, links).split())
        if text:
            out.append(("– " if depth else "") + text)
        for c in n.get("children", []):
            if c.get("type") in ("ol_list", "ul_list"):
                out += lines(c.get("children"), links, depth + 1)
    return out


def table_lines(table, links):
    """Each data row -> 'Header: value · Header: value', dropping serial-number columns."""
    rows = [[" ".join(inline(c, links).split()) for c in r.get("children", [])] for r in table.get("children", [])]
    if len(rows) < 2:
        return [" · ".join(c for c in r if c) for r in rows if any(r)]
    head, out = rows[0], []
    for r in rows[1:]:
        cells = [f"{h}: {v}" if h else v for h, v in zip(head, r)
                 if v and h.lower().replace(".", "").replace(" ", "") not in ("sno", "srno", "क्रमसं", "क्रमांक")]
        if cells:
            out.append(" · ".join(cells))
    return out


def label(v):
    return v.get("label") if isinstance(v, dict) else v


# ---------------------------------------------------------------- normalise

def groups_for(basic):
    found = [CATEGORY_GROUPS[c["label"]] for c in basic.get("schemeCategory") or [] if c["label"] in CATEGORY_GROUPS]
    hay = " ".join([basic.get("schemeName", "")] + (basic.get("tags") or [])
                   + [s["label"] for s in basic.get("schemeSubCategory") or []]).lower()
    for words, g in TAG_GROUPS:
        if any(w in hay for w in words):
            found.append(g)
    return list(dict.fromkeys(found)) or ["more"]


def normalise(slug, search_fields, raw, fetched_at):
    en, hi = raw["en"]["detail"], raw["hi"]["detail"]
    b_en, b_hi = en.get("basicDetails") or {}, hi.get("basicDetails") or {}
    c_en, c_hi = en.get("schemeContent") or {}, hi.get("schemeContent") or {}
    links = []

    def both(get):
        return {"en": get(raw["en"]), "hi": get(raw["hi"])}

    def process(lang):
        modes = []
        for p in raw[lang]["detail"].get("applicationProcess") or []:
            modes.append({"mode": p.get("mode"), "steps": lines(p.get("process"), links)})
        return modes

    s = {
        "id": "ms-" + slug,
        "source": "myscheme",
        "slug": slug,
        "sourceUrl": SITE + slug,
        "fetchedAt": fetched_at,
        "level": label(b_en.get("level")),
        "central": label(b_en.get("level")) == "Central",
        "closeDate": b_en.get("schemeCloseDate"),
        "groups": groups_for(b_en),
        "categories": [c["label"] for c in b_en.get("schemeCategory") or []],
        "tags": b_en.get("tags") or [],
        "name": {"en": b_en.get("schemeName") or search_fields.get("schemeName"), "hi": b_hi.get("schemeName") or b_en.get("schemeName")},
        "dept": {"en": label(b_en.get("nodalDepartmentName")) or b_en.get("implementingAgency") or "",
                 "hi": label(b_hi.get("nodalDepartmentName")) or b_hi.get("implementingAgency") or ""},
        "benefit": {"en": c_en.get("briefDescription") or "", "hi": c_hi.get("briefDescription") or ""},
        "benefits": {"en": lines(c_en.get("benefits"), links), "hi": lines(c_hi.get("benefits"), links)},
        "eligibility": both(lambda r: lines((r["detail"].get("eligibilityCriteria") or {}).get("eligibilityDescription"), links)),
        "docList": both(lambda r: lines(r["docs"])),
        "process": {"en": process("en"), "hi": process("hi")},
        "references": [{"title": r.get("title"), "url": r.get("url")} for r in c_en.get("references") or []],
        "faqs": both(lambda r: [{"q": q.get("question"), "a": " ".join(lines(q.get("answer")))} for q in r["faqs"]]),
    }
    s["links"] = list(dict.fromkeys(u for u in links if u.startswith("http")))
    s["portal"] = next((u for u in s["links"] if ".gov.in" in u or ".nic.in" in u), (s["references"] or [{}])[0].get("url"))
    return s


def content_hash(s):
    stable = {k: v for k, v in s.items() if k not in ("fetchedAt", "reviewed")}
    return hashlib.sha256(json.dumps(stable, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- change report

def diff_fields(old, new):
    return [k for k in new if k not in ("fetchedAt", "reviewed") and old.get(k) != new.get(k)]


def write_report(schemes, prev_state, prev_data, today):
    now = {s["slug"]: s for s in schemes}
    new = [s for s in schemes if s["slug"] not in prev_state]
    changed = [s for s in schemes if s["slug"] in prev_state and prev_state[s["slug"]] != s["hash"]]
    removed = [slug for slug in prev_state if slug not in now]
    pending = [s for s in schemes if not s["reviewed"]]

    out = [f"# myScheme changes – {today}", "",
           f"Schemes: {len(schemes)} · new {len(new)} · changed {len(changed)} · removed {len(removed)} · awaiting review {len(pending)}", ""]
    if new:
        out += ["## New", ""] + [f"- [{s['name']['en']}]({s['sourceUrl']}) `{s['slug']}`" for s in new] + [""]
    if changed:
        out += ["## Changed", ""]
        for s in changed:
            fields = diff_fields(prev_data.get(s["slug"], {}), s) if prev_data else []
            out.append(f"- [{s['name']['en']}]({s['sourceUrl']}) `{s['slug']}`" + (f" – fields: {', '.join(fields)}" if fields else ""))
        out.append("")
    if removed:
        out += ["## Removed from myScheme (check if the scheme ended)", ""] + [f"- `{slug}`" for slug in removed] + [""]
    out += ["## How to approve", "",
            "Open each scheme's source link, compare it with the app, then run:", "",
            "    python3 collector/myscheme_collect.py --use-cache --approve <slug> [<slug> ...]", ""]
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"changes-{today}.md"
    path.write_text("\n".join(out))
    return path, len(new), len(changed), len(removed)


# ---------------------------------------------------------------- main

def load_json(p, default):
    try:
        return json.loads(p.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--use-cache", action="store_true", help="read collector/raw/ instead of the network")
    ap.add_argument("--limit", type=int, help="only process the first N schemes (testing)")
    ap.add_argument("--approve", nargs="+", metavar="SLUG", help="mark these schemes' current content as reviewed")
    ap.add_argument("--approve-all", action="store_true")
    args = ap.parse_args()

    f = Fetcher(args.use_cache)
    today = dt.date.today().isoformat()
    fetched_at = dt.datetime.now().isoformat(timespec="seconds")

    found = search_slugs(f)
    if args.limit:
        found = found[: args.limit]
    print(f"{len(found)} {STATE} schemes listed on myScheme")

    schemes, failed = [], []
    for i, fields in enumerate(found, 1):
        slug = fields["slug"]
        print(f"[{i}/{len(found)}] {slug}", flush=True)
        try:
            raw = fetch_scheme(f, slug)
            prev_fetch = load_json(RAW / slug / "_meta.json", {}).get("fetchedAt") if args.use_cache else None
            schemes.append(normalise(slug, fields, raw, prev_fetch or fetched_at))
            if not args.use_cache:
                (RAW / slug / "_meta.json").write_text(json.dumps({"fetchedAt": fetched_at}))
        except Exception as e:  # keep going; report at the end
            failed.append((slug, repr(e)))
            print(f"  FAILED {slug}: {e}", file=sys.stderr)

    prev_count = len(load_json(STATE_FILE, {}))
    if not args.limit and (len(failed) > max(3, len(found) // 10) or (prev_count and len(schemes) < prev_count * 0.8)):
        print(f"ABORTED: {len(failed)} failures, {len(schemes)} schemes vs {prev_count} last time. "
              "Keeping the previous data files.", file=sys.stderr)
        sys.exit(2)

    reviewed = load_json(REVIEWED_FILE, {})
    for s in schemes:
        s["hash"] = content_hash(s)
    to_approve = {s["slug"] for s in schemes} if args.approve_all else set(args.approve or [])
    unknown = to_approve - {s["slug"] for s in schemes}
    if unknown:
        print(f"Unknown slugs (not approved): {', '.join(sorted(unknown))}", file=sys.stderr)
    for s in schemes:
        if s["slug"] in to_approve:
            reviewed[s["slug"]] = s["hash"]
        s["reviewed"] = reviewed.get(s["slug"]) == s["hash"]
    REVIEWED_FILE.write_text(json.dumps(reviewed, indent=1, sort_keys=True))

    prev_state = load_json(STATE_FILE, {})
    prev_data = {s["slug"]: s for s in load_json(PROJECT / "data" / "myscheme.json", {}).get("schemes", [])}
    report, n_new, n_changed, n_removed = write_report(schemes, prev_state, prev_data, today)

    if not args.limit:  # a partial run must not make the other schemes look "removed" next time
        STATE_FILE.write_text(json.dumps({s["slug"]: s["hash"] for s in schemes}, indent=1, sort_keys=True))

    schemes.sort(key=lambda s: s["name"]["en"].lower())
    meta = {"source": "https://www.myscheme.gov.in", "state": STATE, "generatedAt": fetched_at, "count": len(schemes)}
    (PROJECT / "data").mkdir(exist_ok=True)
    (PROJECT / "data" / "myscheme.json").write_text(json.dumps({**meta, "schemes": schemes}, ensure_ascii=False, indent=1))
    app_rows = [{k: v for k, v in s.items() if k not in ("faqs", "tags", "categories", "hash")} for s in schemes]
    (PROJECT / "data" / "myscheme.js").write_text(
        "// Generated by collector/myscheme_collect.py – do not edit by hand.\n"
        f"window.MYSCHEME_META = {json.dumps(meta)};\n"
        f"window.MYSCHEME = {json.dumps(app_rows, ensure_ascii=False)};\n")

    print(f"\nDone: {len(schemes)} schemes · new {n_new} · changed {n_changed} · removed {n_removed} · "
          f"reviewed {sum(s['reviewed'] for s in schemes)} · failed {len(failed)} · requests {f.requests}")
    print(f"Report: {report.relative_to(PROJECT)}")
    if failed:
        for slug, err in failed:
            print(f"  failed: {slug} {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
