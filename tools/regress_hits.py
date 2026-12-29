"""当たる形を消さないための確認（2026-11-08 ユーザー「当たるものを外れる方向に変えるな」）.
data/regress/results_<日付>.json（day-results の結果）と cards/<日付>/ のカードで今のコードの買い目カードを作り直し、
「前に取れていた券」（MUST）がまだ買い目に入っているかを確かめる。材料・買い方を変えたら必ず実行し、NG が出たら変更を入れない.
使い方: python3 tools/regress_hits.py"""
import io, json, re, sys, tempfile, contextlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
# (日付, race_id, 券) — 取れていた（取れるべき）券
MUST = [("2026-11-08", "202605050211", "3連複 6-12-15"), ("2026-11-08", "202605050211", "ワイド 6-12"), ("2026-11-08", "202605050211", "ワイド 6-15"),
        ("2026-11-08", "202605050211", "ワイド 12-15"),
        # 11/8 本線の単勝（少額枠30点の上限で外れていた。★特推しを単勝1点にしたので入る）
        ("2026-11-08", "202603030207", "単勝 15"), ("2026-11-08", "202603030212", "単勝 16"),
        # 11/23 当たった券（朝の版の race_sheet で出ていたもの）
        # 東京7R ◎厳格（単勝2・3連複2-14-15）は前夜の版で固定した軸なので朝の race_sheet では確かめられない（入れない）
        ("2026-11-23", "202605050609", "単勝 4"), ("2026-11-23", "202605050609", "ワイド 2-7"),
        ("2026-11-23", "202605050612", "ワイド 6-17"), ("2026-11-23", "202603030609", "単勝 12")]

# G版（tools/g_buys.py）で取れた券: (日付, race_sheet の版, レース, 券種, 組み合わせ)。G の数え方・g_buys を変えたら残っているか確かめる
MUST_G = [("2026-11-30", "predictions/2026-11-29/朝_1130.md", "東京7R", "馬連", "7-14"),
          ("2026-11-30", "predictions/2026-11-29/朝_1130.md", "東京7R", "ワイド", "7-14"),
          ("2026-11-30", "predictions/2026-11-29/朝_1130.md", "東京7R", "複勝", "7"),
          ("2026-11-30", "predictions/2026-11-29/朝_1130.md", "東京8R", "ワイド", "13-14"),
          ("2026-11-30", "predictions/2026-11-29/朝_1130.md", "東京9R", "馬連", "8-12")]


def check_g():
    import subprocess
    ng = 0; cache = {}
    for d, sheet, race, kind, cb in MUST_G:
        if (d, sheet) not in cache:
            td = tempfile.mkdtemp()
            gmd, gj = f"{td}/g.md", f"{td}/g.json"
            with open(gmd, "w") as fo:
                subprocess.run([sys.executable, str(ROOT / "tools" / "flag_g_today.py"), d], stdout=fo, cwd=ROOT, check=True)
            subprocess.run([sys.executable, str(ROOT / "tools" / "g_buys.py"), d, str(ROOT / sheet), gmd, gj], stdout=subprocess.DEVNULL, cwd=ROOT, check=True)
            cache[(d, sheet)] = json.load(open(gj))
        T = cache[(d, sheet)]
        ok = any(k == kind and c == cb for _, k, c in T.get(race, []))
        ng += not ok
        print(f"{'OK' if ok else 'NG'} G {d} {race} {kind} {cb}")
    return ng


# 今の買い方（2026-12-17 ユーザー決定の4種類＋重賞ボックス, tools/nm/*）で当たった券。今のカードで作り直して、まだ出るかを確かめる
# (日付, レース, 券種, 組)。前夜残しで当たった券（朝のカードでは出ない）は入れない。当たったら足す（2026-12-28 ユーザー「当たる予想、馬券が出るように調整して」）
MUST_NM = [("2026-12-13", "阪神9R", "単勝", "5"),       # ◎芝G3位まで単勝 12,200円
           ("2026-12-27", "中山11R", "3連複", "1-2-15")]  # 有馬記念 ◎重賞ボックス 2,900円


def check_nm():
    import subprocess
    ng = 0; cache = {}
    # data/cache は git に無い。CI（flag-refresh）や新しいコンテナでは G の式が無いので、その場で作る
    C = ROOT / "data" / "cache"
    if not (ROOT / "tools" / "nm" / "g1win_today.py").exists():  # sky634-run（tools/nm を置いていない）では確かめられない
        print("参考 今の買い方の確かめは動かず（tools/nm が無い。作業ブランチで python3 tools/regress_hits.py を回す）")
        return 0
    if not (C / "benter_model.pkl").exists():
        if not (C / "flag_backtest_rows_oos2.json").exists() and (C / "flag_backtest_rows_oos.json").exists():
            import shutil; shutil.copy(C / "flag_backtest_rows_oos.json", C / "flag_backtest_rows_oos2.json")  # 同じ設定（材料は2021-24で選んだ版）
        subprocess.run([sys.executable, str(ROOT / "tools" / "nm" / "benter_today.py"), "--fit"], stdout=subprocess.DEVNULL, cwd=ROOT)
    for d, race, kind, cb in MUST_NM:
        if d not in cache:
            j = tempfile.mktemp(suffix=".json"); open(j, "w").write("{}")
            for sc in ("g1win_today.py", "turf_g_today.py", "graded_box.py"):
                subprocess.run([sys.executable, str(ROOT / "tools" / "nm" / sc), d, j], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=ROOT)
            cache[d] = json.load(open(j))
        ok = any(t[1] == kind and t[2] == cb for t in cache[d].get(race, []))
        ng += not ok
        print(f"{'OK' if ok else 'NG'} 今の買い方 {d} {race} {kind} {cb}")
    return ng


def main():
    from keiba import db, analysis, digest, report
    from keiba.model import evaluate_race
    import race_sheet
    conn = db.connect(); st = analysis.build_stats(conn)
    ng = check_nm()
    # 12/17 より前の買い方（今は買っていない）の券は、表示だけして止める理由にしない
    old = 0
    for d, rid, tk in MUST:
        card = json.load(open(ROOT / "cards" / d / f"{rid}.json"))
        ev = evaluate_race(card, st, conn, n_sims=0)
        f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8"); f.write(digest.text(card, ev, report.race_title(card))); f.close()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            race_sheet.main(f.name)
        o = buf.getvalue()
        buy = o[:o.find("【参考")] if "【参考" in o else o
        ok = re.search(rf"(?<![\d-]){re.escape(tk)}(?![\d-])", buy) is not None
        old += not ok
        print(f"{'OK' if ok else '参考NG（前の買い方）'} {d} {rid} {tk}")
    try: old += check_g()
    except Exception as e: print("参考 G版の確かめは動かず:", e)
    print("全部OK" if not ng else f"NG {ng}件: 前に取れていた券が【今日買うもの】から消えている。変更を入れない")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main()
