"""Screen the feed scans (data/store_scans/*.csv) for resale candidates (Rafael, Dec 8: every store, maximise profit).
For each in-stock item: the eBay price needed to net the floor, compared with the store's compare-at (retail) price.
The buy list (data/feed_candidates.csv) holds only items whose cost is verified (Rafael, Dec 28): priced in US dollars,
with US shipping from the store's published policy and no unknown duty (data/store_costs.yaml). Everything else goes to
data/feed_unverified.csv with the reason; euro/pound/etc. prices are converted with ECB rates there, for reference only.
Candidates still need eBay sold-price research (Terapeak) before listing."""
from __future__ import annotations
import csv, re
from pathlib import Path
import requests, yaml
from bot.config import load_config
from bot.listing import excluded_reason
from bot.profit import floor_price, landed_cost

ROOT = Path(__file__).resolve().parent.parent
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
SAR_PER_USD = 3.75     # Saudi riyal is pegged to the dollar; the ECB file does not list it
# NJ does not tax clothing or footwear. Anything not clearly one of those is costed with tax (errs on the safe side).
UNTAXED = re.compile(r"shoe|sneaker|boot|loafer|sandal|footwear|shirt|jacket|coat|trouser|pant|jean|knit|sweat|dress|skirt|short|hoodie|sweater|cloth|apparel", re.I)
TAXED = re.compile(r"bag|wallet|jewel|watch|accessor|sunglass|bracelet|necklace|ring\b", re.I)


def fx_rates(text: str | None = None) -> dict:
    """US dollars per 1 unit of each currency. Empty (no conversion) if the ECB file cannot be read."""
    try:
        text = text or requests.get(ECB, timeout=30).text
        eur = {c: float(r) for c, r in re.findall(r"currency='([A-Z]{3})' rate='([0-9.]+)'", text)}
        usd = eur["USD"]
        return {"USD": 1.0, "EUR": usd, "SAR": 1 / SAR_PER_USD, **{c: usd / r for c, r in eur.items() if c != "USD"}}
    except Exception:
        return {"USD": 1.0}


def shipping(store: dict, price: float) -> tuple[float | None, str]:
    """(US shipping in dollars, "") when the cost is verified, else (None, why not)."""
    if store.get("currency") != "USD":
        return None, f"priced in {store.get('currency', '?')}: converted price is not the US price. " + store.get("note", "")
    if store.get("duty") not in ("domestic", "included"):
        return None, store.get("note") or "no verified US shipping and duty terms"
    if store.get("only_above"):
        return (0.0, "") if price > store["only_above"] else (None, store.get("note", "shipping fee not published"))
    if "ship_usd" not in store:
        return None, "no published US shipping fee"
    free = store.get("free_at")
    return (0.0 if free and price > free else float(store["ship_usd"])), ""


def screen(min_headroom: float = 0.25, min_price: float = 80.0, cfg: dict | None = None,
           root: Path = ROOT, rates: dict | None = None) -> tuple[list[dict], list[dict]]:
    cfg = cfg or load_config()
    stores = yaml.safe_load((root / "data" / "store_costs.yaml").read_text())["stores"]
    rates = rates or fx_rates()
    ok, unverified = [], []
    for p in sorted((root / "data" / "store_scans").glob("*.csv")):
        store = p.stem
        info = stores.get(store, {})
        rate = rates.get(info.get("currency"))
        for r in csv.DictReader(p.open()):
            if not r["sizes_in_stock"] or not r["compare_at"] or not rate:
                continue
            price, retail = float(r["price"]) * rate, float(r["compare_at"]) * rate
            if price < min_price:
                continue
            if excluded_reason({"brand": r["vendor"], "title": r["title"]}, cfg):     # excluded brands and motifs never show
                continue
            ship, why = shipping(info, price)
            text = f"{r.get('type', '')} {r['title']}"
            taxable = bool(TAXED.search(text)) or not UNTAXED.search(text)
            landed = landed_cost(price, cfg, shipping=ship, taxable=taxable)
            need = floor_price(landed, cfg)
            head = (retail - need) / retail
            if head < min_headroom:
                continue
            row = {"store": store, "title": r["title"], "vendor": r["vendor"], "price": round(price, 2), "retail": round(retail, 2),
                   "need_ebay_price": round(need, 2), "headroom": round(head, 2), "sizes": r["sizes_in_stock"], "url": r["url"]}
            if ship is None:
                unverified.append({**row, "status": "unverified", "reason": why.strip()})
            else:
                ok.append({**row, "status": "verified", "ship": ship, "tax_counted": int(taxable)})
    key = lambda x: -x["headroom"]
    return sorted(ok, key=key), sorted(unverified, key=key)


def _write(p: Path, rows: list[dict], fields: list[str]) -> None:
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    ok, unverified = screen()
    base = ["store", "title", "vendor", "price", "retail", "need_ebay_price", "headroom", "sizes", "url", "status"]
    _write(ROOT / "data" / "feed_candidates.csv", ok, base + ["ship", "tax_counted"])
    _write(ROOT / "data" / "feed_unverified.csv", unverified, base + ["reason"])
    print(len(ok), "verified candidates,", len(unverified), "unverified")
