"""Listing backup (Rafael, Dec 3): everything needed to recreate every listing on a new account in one shot.
Reads data/snapshot.json (written by the snapshot workflow) and writes
  data/exports/listings_backup.json  full records (title, description, photos, specifics, sizes+prices, policies)
  data/exports/listings_backup.csv   one row per size, spreadsheet-friendly (bulk-upload starting point)
Run: python -m bot.export"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone

from bot.config import ROOT

SNAP = ROOT / "data" / "snapshot.json"
OUT = ROOT / "data" / "exports"


def _sizes(r: dict) -> list[dict]:
    s = r.get("sizes") or []
    return s if isinstance(s, list) and s else [{}]


def run() -> int:
    items = json.loads(SNAP.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (OUT / "listings_backup.json").write_text(json.dumps({"exported": stamp, "count": len(items), "items": items}, indent=1))
    cols = ["item_id", "title", "category", "condition", "size", "size_price", "size_available", "photos", "specifics", "description"]
    with (OUT / "listings_backup.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in items:
            for sz in _sizes(r):
                sd = sz if isinstance(sz, dict) else {"size": sz}
                w.writerow([r.get("item_id"), r.get("title"), r.get("category_name") or r.get("category"), r.get("condition"),
                            " / ".join(str(v) for k, v in sd.items() if k not in ("price", "available", "quantity")), sd.get("price", r.get("price")), sd.get("available", sd.get("quantity", "")),
                            " | ".join(r.get("photos") or []), json.dumps(r.get("specifics") or {}, sort_keys=True),
                            (r.get("description") or "").replace("\n", " ")])
    print(f"exported {len(items)} listings to {OUT}")
    return len(items)


if __name__ == "__main__":
    run()
