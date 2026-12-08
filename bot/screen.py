"""Screen the feed scans (data/store_scans/*.csv) for resale candidates (Rafael, Dec 8: every store, maximise profit).
For each in-stock item: the eBay price needed to net the floor, compared with the store's compare-at (retail) price.
Ranks by headroom = (retail - needed) / retail. Candidates still need eBay sold-price research (Terapeak) before listing."""
from __future__ import annotations
import csv
from pathlib import Path
from bot.config import load_config
from bot.profit import floor_price, landed_cost

ROOT = Path(__file__).resolve().parent.parent
DUTY_FREE = {"antonioli", "julian-fashion", "kith", "undefeated", "extrabutter", "bodega", "a-ma-maniere", "shoepalace", "sneakerpolitics"}


def screen(min_headroom: float = 0.25, min_price: float = 80.0, cfg: dict | None = None) -> list[dict]:
    cfg = cfg or load_config()
    out = []
    for p in sorted((ROOT / "data" / "store_scans").glob("*.csv")):
        store = p.stem
        for r in csv.DictReader(p.open()):
            if not r["sizes_in_stock"] or not r["compare_at"] or float(r["price"]) < min_price:
                continue
            price, retail = float(r["price"]), float(r["compare_at"])
            overseas = store not in DUTY_FREE        # EU boutiques that don't price duty in get +10% duty
            landed = landed_cost(price, cfg, overseas=overseas, taxable=False)
            need = floor_price(landed, cfg)
            head = (retail - need) / retail
            if head >= min_headroom:
                out.append({"store": store, "title": r["title"], "vendor": r["vendor"], "price": price, "retail": retail,
                            "need_ebay_price": round(need, 2), "headroom": round(head, 2), "sizes": r["sizes_in_stock"], "url": r["url"]})
    return sorted(out, key=lambda x: -x["headroom"])


if __name__ == "__main__":
    rows = screen()
    p = ROOT / "data" / "feed_candidates.csv"
    if rows:
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(rows), "candidates ->", p)
