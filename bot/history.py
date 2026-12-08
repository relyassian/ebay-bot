"""Scan history (Rafael, Dec 8): keep a record of every price/stock we read, even for items we never list,
so we can see where prices go. Append-only: one line per CHANGE in cost/stock for an item+size.
Run after any update of data/source_prices.csv (daily-sync does)."""
from __future__ import annotations
import csv, json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source_prices.csv"
HIST = ROOT / "data" / "scan_history.csv"
LAST = ROOT / "data" / "scan_last.json"
FIELDS = ["seen_at", "item_id", "size", "source", "cost", "in_stock_sources", "checked_at", "change"]


def record(src: Path = SRC, hist: Path = HIST, last: Path = LAST, now: str | None = None) -> int:
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev = json.loads(last.read_text()) if last.exists() else {}
    cur, rows = {}, []
    for r in csv.DictReader(src.open()):
        key = f"{r['item_id']}|{r['size']}"
        sig = [r.get("cost", ""), r.get("in_stock_sources", ""), (r.get("source", "") or "").split(" ")[0]]
        cur[key] = sig
        old = prev.get(key)
        if old == sig:
            continue
        change = "new" if old is None else "changed"
        try:
            if old and old[0] and r["cost"]:
                change = "up" if float(r["cost"]) > float(old[0]) else "down" if float(r["cost"]) < float(old[0]) else "stock"
        except ValueError:
            pass
        rows.append({"seen_at": now, "item_id": r["item_id"], "size": r["size"], "source": r.get("source", ""),
                     "cost": r.get("cost", ""), "in_stock_sources": r.get("in_stock_sources", ""),
                     "checked_at": r.get("checked_at", ""), "change": change})
    new_file = not hist.exists()
    with hist.open("a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new_file:
            w.writeheader()
        w.writerows(rows)
    last.write_text(json.dumps(cur))
    return len(rows)


if __name__ == "__main__":
    print(f"scan history: {record()} changes recorded")
