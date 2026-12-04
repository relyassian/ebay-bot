"""What sells (Rafael, Dec 3: track every selling method and item type). Reads data/sales_log.csv and data/stats.json,
writes data/testing_report.md: sales and sold-vs-start price by brand, plus watchers/views by brand.
Run: python -m bot.testlog   (platform column lets later platforms share the same log)"""
from __future__ import annotations

import csv
import json
from collections import defaultdict

from bot.config import ROOT


def _brand(title: str) -> str:
    t = title.split()
    return " ".join(t[:2]) if t and t[0].lower() in ("dolce", "saint", "maison", "alexander", "louis") else (t[0] if t else "?")


def run() -> str:
    rows = list(csv.DictReader((ROOT / "data" / "sales_log.csv").open()))
    by = defaultdict(lambda: {"n": 0, "sold": 0.0, "start": 0.0})
    for r in rows:
        b = by[_brand(r["title"])]
        b["n"] += 1
        b["sold"] += float(r["sold_price"] or 0)
        b["start"] += float(r["start_price"] or 0)
    lines = ["# What sells", "", f"Sales logged: {len(rows)}", "", "| Brand | Sales | Revenue | Avg sold vs start |", "|---|---|---|---|"]
    for k, v in sorted(by.items(), key=lambda kv: -kv[1]["sold"]):
        d = (v["sold"] - v["start"]) / v["n"]
        lines.append(f"| {k} | {v['n']} | ${v['sold']:,.0f} | {d:+.0f} |")
    try:
        st = json.loads((ROOT / "data" / "stats.json").read_text())
        last = st[max(st)]
        w = defaultdict(lambda: [0, 0])
        for v in last.values():
            b = _brand(v["name"])
            w[b][0] += v.get("watchers", 0)
            w[b][1] += v.get("views_7d", 0)
        lines += ["", "## Interest by brand (latest day)", "", "| Brand | Watchers | Views 7d |", "|---|---|---|"]
        lines += [f"| {k} | {a} | {b} |" for k, (a, b) in sorted(w.items(), key=lambda kv: -kv[1][0])[:15]]
    except Exception:
        pass
    out = "\n".join(lines) + "\n"
    (ROOT / "data" / "testing_report.md").write_text(out)
    return out


if __name__ == "__main__":
    print(run())
