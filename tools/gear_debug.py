"""JRA の出馬表・成績ページで、馬具（ブリンカー）の印がどこにあるかを確かめる（sky634-run の gear-debug で動かす）。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["KEIBA_GEAR_DEBUG"] = "1"
from keiba.scraper import jra
ym = sys.argv[1] if len(sys.argv) > 1 else "202612"
days = jra.day_lists_in_month(ym)
print("days", len(days))
n = 0
for day in days[-2:]:
    for nm, cname in jra.races_in_day(day)[:12]:
        html = jra.post("/JRADB/accessS.html", cname)
        for m in re.finditer(r"ブリンカー|blinker", html):
            print("RESULT", cname, html[max(0, m.start() - 400): m.start() + 200].replace("\n", " ")); n += 1
            break
        for kw in ("不利", "出遅", "躓", "挟", "斜行", "競走中", "審議", "落鉄", "制裁", "過怠", "注意"):
            i = html.find(kw)
            print("RKW", kw, html.count(kw), html[max(0, i - 200): i + 300].replace("\n", " ") if i >= 0 else "")
        race, rows = jra.parse_result(html, cname)
        print(cname, race.get("name"), "blinker:", sum(1 for r in rows if r.get("blinker")), "/", len(rows))
        if n >= 3: break
try:
    for day in jra.entry_days()[:1]:
        for nm, cname in jra.entry_races(day)[:3]:
            html = jra.post("/JRADB/accessD.html", cname)
            for m in re.finditer(r"ブリンカー|blinker", html):
                print("SHUTUBA", cname, html[max(0, m.start() - 400): m.start() + 200].replace("\n", " ")); break
            from bs4 import BeautifulSoup
            sp = BeautifulSoup(html, "lxml").select("td.past")
            for td in sp[:2]: print("PASTCELL", str(td)[:2500].replace("\n", " "))
            for kw in ("不利", "出遅", "躓", "挟", "ブレーキ", "斜行", "外傷", "落鉄", "致命", "コメント"):
                print("KW", kw, html.count(kw))
            c = jra.parse_shutuba(html, cname)
            print(cname, c.get("name"), "blinker:", sum(1 for e in c["entries"] if e.get("blinker")), "/", len(c["entries"]))
except Exception as e:
    print("shutuba err", e)
