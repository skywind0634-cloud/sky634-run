"""今週の対象レースの発売中オッズ（単勝・複勝・馬連・ワイド・3連複）を JRA から取得し、cards/<日付>/odds/<race_id>.json に保存する（2026-10-18）.
keiba/pipeline.load_cards が読み込み、digest の◆期待値3連複・ワイドに使う。
使い方: python tools/fetch_live_odds.py <YYYY-MM-DD> [...]"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from keiba.config import CARDS_DIR  # noqa: E402
from keiba.scraper import jra  # noqa: E402

import datetime as _dt
# 2026-12-28 ユーザー「オッズの記録…やって」: 取るたびに上書きせず、単勝・複勝を時刻付きで cards/<日付>/odds_hist/<race_id>.jsonl に足していく。
# --win-only: 単勝・複勝だけ取る（発走前に何度も取る軽い版）。単勝・複勝だけのときは odds/<race_id>.json は上書きしない。
win_only = "--win-only" in sys.argv
dates = [a for a in sys.argv[1:] if not a.startswith("--")]
want = {}
for d in dates:
    for p in (CARDS_DIR / d).glob("*.json"):
        want[p.stem] = d
got = jra.live_odds(set(dates), set(want), win_only=win_only)
ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for rid, rec in got.items():
    if not win_only:
        out = CARDS_DIR / want[rid] / "odds" / f"{rid}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    h = CARDS_DIR / want[rid] / "odds_hist" / f"{rid}.jsonl"
    h.parent.mkdir(parents=True, exist_ok=True)
    with open(h, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": ts, "tanpuku": rec.get("tanpuku", {})}, ensure_ascii=False, separators=(",", ":")) + "\n")
print(f"odds saved {len(got)}/{len(want)}")
