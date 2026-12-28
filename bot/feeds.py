"""Read public Shopify product feeds and keep a record of every price and size (Rafael, Dec 8).
Writes data/store_scans/<store>.csv (latest state), the store's last scan time to data/scan_times.csv, and appends changes to data/feed_history/<day>.csv
(one file per UTC day, so no file reaches GitHub's 100 MB limit; data/feed_history.csv is the frozen history up to the switch).
Polite: 2 s between requests, honest user agent, stops a store on 403/429. Never bypasses protection."""
from __future__ import annotations
import csv, time
from datetime import datetime, timezone
from pathlib import Path
import requests, yaml

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["handle", "vendor", "title", "type", "price", "compare_at", "discount", "sizes_in_stock", "sizes_total", "url"]     # no timestamp: it rewrote every line on every scan
UA = "Mozilla/5.0 (compatible; price-reader/1.0)"


def _size_key(p: dict) -> str:
    """Which variant option holds the size (Julian lists colour first)."""
    for i, o in enumerate(p.get("options") or [], 1):
        if "size" in str(o.get("name", "")).lower():
            return f"option{i}"
    return "option1"


def parse(products: list[dict], base: str, now: str) -> list[dict]:
    out = []
    for p in products:
        vs = p.get("variants") or []
        if not vs or "Vendor::BGW" in str(p.get("tags", "")):     # Italist: skip BrandsGateway items (CLAUDE.md)
            continue
        prices = [float(v["price"]) for v in vs if v.get("price")]
        cmps = [float(v["compare_at_price"]) for v in vs if v.get("compare_at_price")]
        price = min(prices) if prices else 0.0
        cmp_ = max(cmps) if cmps else 0.0
        out.append({"handle": p["handle"], "vendor": p.get("vendor", ""), "title": p.get("title", ""), "type": p.get("product_type", ""),
                    "price": f"{price:.2f}", "compare_at": f"{cmp_:.2f}" if cmp_ else "",
                    "discount": f"{1 - price / cmp_:.2f}" if cmp_ > price else "",
                    "sizes_in_stock": "|".join(str(v.get(_size_key(p))) for v in vs if v.get("available")),
                    "sizes_total": len(vs), "url": f"{base}/products/{p['handle']}", "checked_at": now})
    return out


def scan_store(s: dict, fetch=None, sleep=2.0, max_pages=60) -> list[dict]:
    fetch = fetch or (lambda u: requests.get(u, headers={"User-Agent": UA}, timeout=30))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows, seen = [], set()
    for col in s["collections"]:
        for page in range(1, max_pages + 1):
            path = f"/collections/{col}/products.json" if col else "/products.json"
            r = fetch(f"{s['base']}{path}?limit=250&page={page}")
            if r.status_code in (403, 429) or "json" not in r.headers.get("content-type", ""):
                print(f"{s['name']}: HTTP {r.status_code}, skipping (not bypassed)")
                return rows
            prods = r.json().get("products", [])
            if not prods:
                break
            for row in parse(prods, s["base"], now):
                if row["handle"] not in seen:
                    seen.add(row["handle"]); rows.append(row)
            time.sleep(sleep)
    return rows


def save(name: str, rows: list[dict], root: Path = ROOT) -> int:
    d = root / "data" / "store_scans"; d.mkdir(parents=True, exist_ok=True)
    p = d / f"{name}.csv"
    old = {r["handle"]: r for r in csv.DictReader(p.open())} if p.exists() else {}
    day = (rows[0]["checked_at"] if rows else datetime.now(timezone.utc).strftime("%Y-%m-%d"))[:10]
    hist = root / "data" / "feed_history" / f"{day}.csv"
    hist.parent.mkdir(parents=True, exist_ok=True)
    new_hist = not hist.exists(); n = 0
    with hist.open("a", newline="") as hf:
        w = csv.writer(hf)
        if new_hist:
            w.writerow(["checked_at", "store", "handle", "change", "old_price", "new_price", "sizes_in_stock"])
        for r in rows:
            o = old.get(r["handle"])
            if o is None:
                ch = "new"
            elif o["price"] != r["price"]:
                ch = "up" if float(r["price"]) > float(o["price"]) else "down"
            elif o["sizes_in_stock"] != r["sizes_in_stock"]:
                ch = "stock"
            else:
                continue
            w.writerow([r["checked_at"], name, r["handle"], ch, o["price"] if o else "", r["price"], r["sizes_in_stock"]]); n += 1
        for h, o in old.items():
            if h not in {r["handle"] for r in rows}:
                w.writerow([rows[0]["checked_at"] if rows else "", name, h, "gone", o["price"], "", ""]); n += 1
    with p.open("w", newline="") as f:
        w2 = csv.DictWriter(f, FIELDS, extrasaction="ignore"); w2.writeheader(); w2.writerows(rows)
    if rows:
        _record_time(name, rows[0]["checked_at"], root)
    return n


def _record_time(name: str, when: str, root: Path = ROOT) -> None:
    """One line per store: when it was last scanned."""
    p = root / "data" / "scan_times.csv"
    times = {r["store"]: r["checked_at"] for r in csv.DictReader(p.open())} if p.exists() else {}
    times[name] = when
    with p.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["store", "checked_at"]); w.writerows(sorted(times.items()))


def main() -> None:
    cfg = yaml.safe_load((ROOT / "data" / "feeds.yaml").read_text())
    for s in cfg["stores"]:
        try:
            rows = scan_store(s)
            print(f"{s['name']}: {len(rows)} products, {save(s['name'], rows) if rows else 0} changes")
        except Exception as e:      # one broken store must not stop the others
            print(f"{s['name']}: error {e}")


if __name__ == "__main__":
    main()
