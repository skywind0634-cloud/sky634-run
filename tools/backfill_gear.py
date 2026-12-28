"""JRA の成績ページを読み直して、馬具（ブリンカー）と「競走中の出来事」（斜行・不利・過怠金など）を取る（2026-12-28 ユーザー
「馬具は、JRAの情報でとれるよね」「騎手…不利の有無…も踏まえ」）。7R以降（keiba.db の対象）だけ。月ごとに gear/<YYYYMM>.json に保存。
使い方: python tools/backfill_gear.py --since 2021-01 --until 2026-12 --budget-min 300 --out gear"""
import argparse, json, re, sys, time, os
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bs4 import BeautifulSoup
from keiba.scraper import jra
KW = ("斜行", "不利", "過怠", "制裁", "審議", "落馬", "競走中止", "出遅", "躓", "外傷", "落鉄", "妨害", "降着", "失格", "騎乗停止", "戒告", "注意義務")
def incidents(soup):
    out = []
    for el in soup.find_all(["div", "section", "table", "dl", "ul"]):
        t = el.get_text(" ", strip=True)
        if any(k in t for k in KW) and len(t) < 3000 and not any(any(k in c.get_text(" ", strip=True) for k in KW) for c in el.find_all(["div", "section", "table", "dl", "ul"])):
            out.append(t[:1500])
    return out
def months(a, b):
    y, m = int(a[:4]), int(a[5:7]); out = []
    while f"{y}{m:02d}" <= b.replace("-", ""):
        out.append(f"{y}{m:02d}"); y, m = (y + (m == 12), 1 if m == 12 else m + 1)
    return out
ap = argparse.ArgumentParser(); ap.add_argument("--since"); ap.add_argument("--until"); ap.add_argument("--budget-min", type=float, default=300); ap.add_argument("--out", default="gear")
a = ap.parse_args(); t0 = time.time(); Path(a.out).mkdir(exist_ok=True); left = 0
for ym in months(a.since, a.until):
    p = Path(a.out) / f"{ym}.json"
    if p.exists(): continue
    if time.time() - t0 > a.budget_min * 60: left += 1; continue
    data = {}
    for day in jra.day_lists_in_month(ym):
        for nm, cname in jra.races_in_day(day):
            rid = jra.race_id_from_cname(cname)
            if not rid or int(rid[-2:]) < 7: continue
            try:
                html = jra.post("/JRADB/accessS.html", cname)
                race, rows = jra.parse_result(html, cname)
            except Exception as e:
                print("err", cname, e); continue
            data[rid] = {"blinker": [r["number"] for r in rows if r.get("blinker")], "n": len(rows), "incidents": incidents(BeautifulSoup(html, "lxml"))}
    json.dump(data, open(p, "w"), ensure_ascii=False); print(ym, len(data), "races", flush=True)
print("left", left); Path("/tmp/gear_left").write_text(str(left))
