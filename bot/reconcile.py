"""Real profit per bought order (Rafael, Dec 6: "make sure that doesn't happen again").

Joins data/purchases.csv (what we paid) with data/order_fees.json (eBay's real payout after the marketplace fee)
and the ad fee, then writes data/profit_actuals.csv and flags any order under the profit floor.
Ad fee: the exact figure from data/ad_fees_actual.json when known ({"<ebay order>": fee}); otherwise an estimate
of the campaign rate x (item price + buyer shipping) x profit.ad_base_factor, marked "estimated".
Payout = eBay's totalDueSeller (already net of the marketplace fee, incl. any international fee).
Store shipping/tax/duty are NOT in purchases.csv cost; they are added from config defaults and marked as such.
"""
from __future__ import annotations

import csv
import json

from bot.config import ROOT, load_config

OUT = ROOT / "data" / "profit_actuals.csv"


def _load(name: str, default):
    p = ROOT / "data" / name
    return json.loads(p.read_text()) if p.exists() else default


def run() -> list[dict]:
    cfg = load_config()
    floor = float(cfg["profit"]["floor"])
    ship = float(cfg["profit"].get("store_shipping_default", 0) or 0)
    ads = _load("ads_state.json", {})
    exact = _load("ad_fees_actual.json", {})
    orders = {o["order"]: o for o in _load("order_fees.json", {"orders": []})["orders"]}
    rows = []
    purchases = ROOT / "data" / "purchases.csv"
    if not purchases.exists():
        return rows
    for p in csv.DictReader(purchases.open()):
        o = orders.get(p["ebay_order"])
        if not o or not o.get("fulfillment"):
            continue
        pay = o["fulfillment"].get("paymentSummary", {}).get("totalDueSeller", {}).get("value")
        ps = o["fulfillment"].get("pricingSummary", {})
        if pay is None:
            continue
        price = float(ps.get("priceSubtotal", {}).get("value", 0))
        base = price + float(ps.get("deliveryCost", {}).get("value", 0) or 0)
        rate = float(ads.get("item_rates", {}).get(p["item_id"], ads.get("rate", 0)))
        if p["ebay_order"] in exact:
            ad, kind = float(exact[p["ebay_order"]]), "actual"
        else:
            ad, kind = rate * base * float(cfg["profit"].get("ad_base_factor", 1.0)), "estimated"
        cost = float(p["cost"])
        net = float(pay) - ad - cost - ship
        rows.append({"ebay_order": p["ebay_order"], "item_id": p["item_id"], "size": p["size"], "sold": price,
                     "payout": float(pay), "ad_fee": round(ad, 2), "ad_fee_kind": kind, "store_cost": cost,
                     "store_shipping_assumed": ship, "net": round(net, 2), "under_floor": net < floor})
    if rows:
        with OUT.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return rows


if __name__ == "__main__":
    for r in run():
        print(r)
