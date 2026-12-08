"""No-traction report (Rafael, Dec 8): prices are NOT dropped after 7 days. Instead, after 14 days and again after
30 days live with no sale, list the listing (views, watchers) so Rafael can decide. Report only, never changes eBay.
Source: data/stats.json (daily views/watchers per listing) + data/sales_log.csv."""
from __future__ import annotations
import csv, json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def report(today: str | None = None, stats: dict | None = None, sold_items: set | None = None) -> dict:
    stats = stats if stats is not None else json.loads((ROOT / "data" / "stats.json").read_text())
    if sold_items is None:
        sold_items = set()
        p = ROOT / "data" / "sales_log.csv"
        if p.exists():
            sold_items = {r.get("item_id", "") for r in csv.DictReader(p.open())}
    days = sorted(stats)
    today = today or days[-1]
    last = stats[days[-1]]
    first_live: dict[str, str] = {}
    for d in days:
        for iid, v in stats[d].items():
            if v.get("live", 0) > 0 and iid not in first_live:
                first_live[iid] = d
    out = {"14d": [], "30d": []}
    for iid, v in last.items():
        if v.get("live", 0) <= 0 or iid in sold_items or iid not in first_live:
            continue
        age = (date.fromisoformat(today) - date.fromisoformat(first_live[iid])).days
        row = {"item_id": iid, "name": v["name"], "days_live": age, "views_7d": v.get("views_7d", 0), "watchers": v.get("watchers", 0)}
        if age >= 30:
            out["30d"].append(row)
        elif age >= 14:
            out["14d"].append(row)
    for k in out:
        out[k].sort(key=lambda r: (r["views_7d"], r["watchers"]))
    return out


if __name__ == "__main__":
    r = report()
    (ROOT / "data" / "traction_report.json").write_text(json.dumps(r, indent=1))
    print({k: len(v) for k, v in r.items()}, "(first-seen dates are limited by how far back data/stats.json goes)")
