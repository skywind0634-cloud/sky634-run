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
        race, rows = jra.parse_result(html, cname)
        print(cname, race.get("name"), "blinker:", sum(1 for r in rows if r.get("blinker")), "/", len(rows))
        if n >= 3: break
try:
    for day in jra.entry_days()[:1]:
        for nm, cname in jra.entry_races(day)[:3]:
            html = jra.post("/JRADB/accessD.html", cname)
            for m in re.finditer(r"ブリンカー|blinker", html):
                print("SHUTUBA", cname, html[max(0, m.start() - 400): m.start() + 200].replace("\n", " ")); break
            c = jra.parse_shutuba(html, cname)
            print(cname, c.get("name"), "blinker:", sum(1 for e in c["entries"] if e.get("blinker")), "/", len(c["entries"]))
except Exception as e:
    print("shutuba err", e)
