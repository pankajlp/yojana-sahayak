#!/usr/bin/env python3
"""Collect gram panchayats' money and works from eGramSwaraj (public, no login) for "मेरी पंचायत".

Usage (from the project folder):
    python3 collector/panchayat_collect.py                  # every panchayat in DISTRICTS
    python3 collector/panchayat_collect.py --gp 113424      # just these panchayats (LGD codes), repeatable
    python3 collector/panchayat_collect.py --district 293   # just one district
    python3 collector/panchayat_collect.py --list-district 291   # print panchayat codes in a district

Writes data/panchayat/<lgd>.json per panchayat and data/panchayat/index.json.

Incremental: a work's approved cost, place and description do not change, so details are fetched once and kept in
collector/cache/activity_details.json. Later runs only fetch new works and refresh statuses and money. The first run for
a district takes hours (about one request per work); weekly runs take minutes. Each panchayat is saved as soon as it is
done, so an interrupted run continues where it stopped.

Sources (the JSON the eGramSwaraj report pages load):
    recExpVpNew.do        15th Finance Commission money per panchayat (one request per district and year)
    getPlanZpData.do / getPlanVpData.do / getActivityList.do / activitySectionData.do
                          the panchayat development plan: every approved work, its cost, place and status
Reports behind a CAPTCHA (e.g. "List of Activities", MGNREGA MIS) are not used.
"""
import argparse
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bot"))
from net import ssl_ctx  # noqa: E402

BASE = "https://egramswaraj.gov.in/"
UA = "YojanaSahayak/0.1 (public panchayat transparency, non-commercial)"
STATE = 20                 # Jharkhand (LGD)
XVFC = 3287                # 15th Finance Commission scheme code
ONGOING, COMPLETED = 176, 178
WORKERS = 2                # parallel requests; keep this small out of respect for a public government server
DELAY = 0.5                # pause after each request, per worker
ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "data" / "panchayat"
CACHE = ROOT / "cache" / "activity_details.json"

DISTRICTS = {291: "Hazaribagh", 293: "Koderma"}

_cache_lock = threading.Lock()


def get(path, **params):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=90, context=ssl_ctx()) as r:
                body = r.read()
            time.sleep(DELAY)
            return json.loads(body) if body.strip() else None
        except Exception as e:  # network hiccups and the odd 500 from the portal
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def fin_years(n=2):
    """Latest n financial years, newest first, e.g. ['2026-2027', '2025-2026']."""
    t = time.localtime()
    start = t.tm_year if t.tm_mon >= 4 else t.tm_year - 1
    return [f"{y}-{y + 1}" for y in range(start, start - n, -1)]


def finance(district, years):
    """{lgd: {year: {...}}} for every panchayat in the district (raises if the portal fails)."""
    out = {}
    for fy in years:
        for r in get("recExpVpNew.do", finYear=fy, schemeCode=XVFC, stateCode=STATE, districtCode=district) or []:
            ob, rec, spent = r.get("totOb") or 0, (r.get("totReceiptDirect") or 0) + (r.get("totReceiptAuto") or 0), r.get("totPaymentAmount") or 0
            out.setdefault(r["bpCode"], {})[fy] = {
                "scheme": r.get("schemeName"), "opening": ob, "received": rec, "spent": spent, "unspent": ob + rec - spent,
                "untied": {"received": (r.get("untiedReceiptDirect") or 0) + (r.get("untiedReceiptAuto") or 0),
                           "spent": r.get("untiedPaymentAmount") or 0, "unspent": r.get("untiedUb") or 0},
                "tied": {"received": (r.get("tiedReceiptDirect") or 0) + (r.get("tiedReceiptAuto") or 0),
                         "spent": r.get("tiedPaymentAmount") or 0, "unspent": r.get("tiedUb") or 0},
                "names": {"panchayat": r.get("bpName"), "block": r.get("zpName"), "blockCode": r.get("zpCode")},
            }
    return out


def plans(district, plan_years):
    """{lgd: [(plan_year, plan_cd, plan_type)]} for every panchayat in the district, via its blocks."""
    out = {}
    for py in plan_years:
        blocks = {r["parent_cd"] for r in get("getPlanZpData.do", stateCd=STATE, planYr=py, level=3) or [] if r.get("zp_cd") == district}
        for b in sorted(blocks):
            for p in get("getPlanVpData.do", planYr=py, stateCd=STATE, zpCd=district, bpCd=b, typCd=3, level=3) or []:
                if p.get("gp_cd") and p.get("plan_cd"):
                    out.setdefault(p["gp_cd"], []).append((py, p["plan_cd"], p.get("plantype")))
    return out


def load_cache():
    try:
        return json.loads(CACHE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_cache(cache):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with _cache_lock:
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cache, ensure_ascii=False))
        tmp.replace(CACHE)


def details(activity_id, cache):
    key = str(activity_id)
    if key in cache:
        return cache[key]
    d = get("activitySectionData.do", activityCd=activity_id) or {}
    funds = d.get("fundAllocation") or []
    info = {"cost": sum(f.get("amountTotal") or 0 for f in funds),
            "category": d.get("astCatNm") or d.get("activityType") or "", "type": d.get("activityType") or "",
            "funds": [f"{f.get('schemeCode')} – {f.get('componentCode')}" for f in funds],
            "location": " ".join((d.get("location") or "").split()), "description": " ".join((d.get("activityDesc") or "").split())}
    with _cache_lock:
        cache[key] = info
    return info


def works_for(gp_plans, cache, pool):
    """{'2025-26': [work, ...]} for one panchayat."""
    listed = []
    for py, plan_cd, plan_type in gp_plans:
        every = get("getActivityList.do", planCd=plan_cd, activityStts=0) or []
        ongoing = set(get("getActivityList.do", planCd=plan_cd, activityStts=ONGOING) or [])
        done = set(get("getActivityList.do", planCd=plan_cd, activityStts=COMPLETED) or [])
        for item in every:
            m = re.match(r"\s*(.*?)\s*\((\d+)\)\s*$", item)
            if m:
                status = "completed" if item in done else "ongoing" if item in ongoing else "not_started"
                listed.append((f"{py}-{str(py + 1)[2:]}", int(m.group(2)), m.group(1), plan_type, status))
    infos = list(pool.map(lambda w: details(w[1], cache), listed))
    out = {}
    for (year, aid, name, plan_type, status), info in zip(listed, infos):
        out.setdefault(year, []).append({"id": aid, "plan": plan_type, "name": name, "status": status, **info})
    return out


def write_index():
    index = []
    for f in sorted(OUT.glob("[0-9]*.json")):
        r = json.loads(f.read_text())
        works = [w for ws in r["works"].values() for w in ws]
        fy = max(r["money"], default=None)
        m = r["money"].get(fy, {})
        index.append({"lgd": r["lgd"], "name": r["name"], "block": r["block"], "district": r["district"], "fetchedAt": r["fetchedAt"],
                      # small summary so the website's list page can show totals without opening every file
                      "fy": fy, "received": m.get("received", 0), "spent": m.get("spent", 0), "unspent": m.get("unspent", 0),
                      "works": len(works), "ongoing": sum(w["status"] == "ongoing" for w in works),
                      "cost": round(sum(w.get("cost") or 0 for w in works))})
    index.sort(key=lambda x: (x["district"], x["block"], x["name"]))
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    return index


def collect_district(district, only, years, cache, pool):
    name = DISTRICTS.get(district, str(district))
    print(f"== {name} ({district}): money {years}", flush=True)
    money = finance(district, years)
    plan_years = [int(y[:4]) for y in years]
    print(f"   plans {plan_years}", flush=True)
    all_plans = plans(district, plan_years)
    gps = sorted(set(money) | set(all_plans))
    if only:
        gps = [g for g in gps if g in only]
    print(f"   {len(gps)} panchayats", flush=True)
    saved = 0
    for i, lgd in enumerate(gps, 1):
        m = money.get(lgd, {})
        names = next(iter(m.values()), {}).get("names", {})
        if not names:
            print(f"   [{i}/{len(gps)}] {lgd}: no money record, skipped", flush=True)
            continue
        start, before = time.time(), len(cache)
        w = works_for(all_plans.get(lgd, []), cache, pool)
        record = {
            "lgd": lgd, "name": names.get("panchayat"), "block": names.get("block"), "district": name,
            "districtCode": district, "blockCode": names.get("blockCode"), "state": "Jharkhand",
            "fetchedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "sources": {"money": BASE + "RecExpReportNew.do", "works": BASE + "planWiseActivitiesDetails.do"},
            "money": {fy: {k: v for k, v in mm.items() if k != "names"} for fy, mm in m.items()},
            "works": w,
        }
        (OUT / f"{lgd}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1))
        save_cache(cache)
        saved += 1
        print(f"   [{i}/{len(gps)}] {record['block']} / {record['name']}: {sum(len(x) for x in w.values())} works "
              f"({len(cache) - before} new) in {time.time() - start:.0f}s", flush=True)
    return saved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gp", type=int, action="append", help="only these panchayats (LGD codes)")
    ap.add_argument("--district", type=int, action="append", help="only these districts (codes in DISTRICTS)")
    ap.add_argument("--list-district", type=int, metavar="CODE", help="print panchayat codes in a district and exit")
    ap.add_argument("--index-only", action="store_true", help="only rebuild index.json from the saved files")
    args = ap.parse_args()
    if args.index_only:
        print(f"index: {len(write_index())} panchayat(s)")
        return
    years = fin_years(2)
    if args.list_district:
        for lgd, by in sorted(finance(args.list_district, years[:1]).items(), key=lambda x: (x[1][years[0]]["names"]["block"], x[1][years[0]]["names"]["panchayat"])):
            print(f"{lgd}\t{by[years[0]]['names']['block']}\t{by[years[0]]['names']['panchayat']}")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    cache = load_cache()
    only = set(args.gp or [])
    failed = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for district in args.district or DISTRICTS:
            try:
                collect_district(district, only, years, cache, pool)
            except Exception as e:  # portal down: keep last week's files for this district
                print(f"   FAILED district {district}: {e!r} (previous files kept)", file=sys.stderr, flush=True)
                failed.append(district)
    save_cache(cache)
    print(f"index: {len(write_index())} panchayat(s); detail cache: {len(cache)} works", flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
