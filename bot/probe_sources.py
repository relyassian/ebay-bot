"""Discovery run (Dec 6): open a few real product pages per store in a headless browser from GitHub Actions and save
what the page and its network calls return, so per-size stock readers can be written from REAL responses.
Output: data/probe/<store>-<n>.json (status, title, visible size text, JSON calls that mention size/stock) and a summary."""
from __future__ import annotations

import csv
import json
import re

from bot.config import ROOT

OUT = ROOT / "data" / "probe"


def urls(per_store: int = 5, jomashop_all: bool = True) -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for r in csv.DictReader((ROOT / "data" / "source_prices.csv").open()):
        store = (r["source"] or "").split()[0] if r["source"] else ""
        u = r.get("url") or ""
        if store in ("Jomashop", "GOAT", "Cettire", "StockX", "Farfetch", "END") and u.startswith("http"):
            lst = seen.setdefault(store, [])
            cap = 400 if (store == "Jomashop" and jomashop_all) else per_store
            if u not in lst and len(lst) < cap:
                lst.append(u)
    return seen


def main() -> None:
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("Jomashop-*.json"):
        old.unlink()
    summary = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                                       "Chrome/124.0 Safari/537.36", viewport={"width": 1280, "height": 900})
        for store, lst in urls().items():
            for n, u in enumerate(lst):
                page = ctx.new_page()
                calls = []

                def on_resp(resp, calls=calls):
                    try:
                        ct = resp.headers.get("content-type", "")
                        if "json" in ct and resp.status == 200:
                            t = resp.text()
                            if re.search(r"size|stock|inventor|available", t, re.I) and (len(t) < 400000 or "productDetail" in resp.url):
                                calls.append({"url": resp.url[:300], "len": len(t), "body": t[:300000 if "productDetail" in resp.url else 20000]})
                    except Exception:
                        pass
                page.on("response", on_resp)
                row = {"store": store, "url": u}
                try:
                    r = page.goto(u, wait_until="domcontentloaded", timeout=45000)
                    page.wait_for_timeout(6000)
                    row["status"] = r.status if r else None
                    row["title"] = page.title()
                    row["text"] = page.inner_text("body")[:3000]
                    row["json_calls"] = ([c for c in calls if "productDetail" in c["url"]] + [c for c in calls if "productDetail" not in c["url"]])[:8]
                except Exception as e:
                    row["error"] = str(e)[:300]
                (OUT / f"{store}-{n}.json").write_text(json.dumps(row, indent=1))
                summary.append(f"{store}-{n}: status={row.get('status')} json_calls={len(calls)} err={row.get('error', '')[:80]} title={row.get('title', '')[:60]}")
                page.close()
        b.close()
    print("\n".join(summary))


if __name__ == "__main__":
    main()
