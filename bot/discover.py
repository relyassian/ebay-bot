"""Find more stores with a readable public Shopify feed (Rafael, Dec 8: more and more stores).
Tests /products.json on each domain in data/discover_domains.txt (1 request each, polite), writes data/discovered_feeds.csv.
A store that answers 403/429/HTML is recorded as 'no' and never retried with tricks."""
from __future__ import annotations
import csv, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; price-reader/1.0)"


def check(domain: str, get=None) -> dict:
    get = get or (lambda u: requests.get(u, headers={"User-Agent": UA}, timeout=20))
    try:
        r = get(f"https://{domain}/products.json?limit=3")
        if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
            ps = r.json().get("products", [])
            if ps:
                vendors = sorted({p.get("vendor", "") for p in ps})[:3]
                return {"domain": domain, "ok": "yes", "status": 200, "sample": f"{ps[0]['title'][:40]} | {','.join(vendors)}"}
        return {"domain": domain, "ok": "no", "status": r.status_code, "sample": ""}
    except Exception as e:
        return {"domain": domain, "ok": "no", "status": "err", "sample": str(e)[:40]}


def main() -> None:
    doms = [d.strip() for d in (ROOT / "data" / "discover_domains.txt").read_text().split() if d.strip() and not d.startswith("#")]
    rows = []
    for d in doms:
        rows.append(check(d)); time.sleep(1.5)
        print(rows[-1]["domain"], rows[-1]["ok"], rows[-1]["status"], rows[-1]["sample"])
    with (ROOT / "data" / "discovered_feeds.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["domain", "ok", "status", "sample"]); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
