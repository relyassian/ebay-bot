"""Jomashop per-size stock/price reader (Dec 6). Input: the `productDetail` GraphQL response saved by bot/probe_sources.py.
Cost rule (matches the existing source_prices.csv rows): in-stock size cost = variant plp_price.now_price (coupon price
where the category has one), free shipping. Only returns sizes it can read unambiguously."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone

from bot.config import ROOT

SIZE_RE = re.compile(r"^\s*Shoe Size:\s*([0-9]+(?:\.5)?)\s*$")
TAG = "Jomashop GitHub probe per-size read"


def parse(body: dict | str) -> dict[str, dict]:
    """-> {size_label: {"in_stock": bool, "price": float|None}} for one product page."""
    if isinstance(body, str):
        body = json.loads(body)
    items = (body.get("data", {}).get("productDetail", {}) or {}).get("items") or []
    out: dict[str, dict] = {}
    if len(items) != 1:
        return out
    for v in items[0].get("variants") or []:
        attrs = v.get("attributes") or []
        if len(attrs) != 1:
            continue
        m = SIZE_RE.match(attrs[0].get("label") or "")
        if not m:
            continue
        size = m.group(1)
        p = v.get("product") or {}
        stock = (p.get("stock_status") or "").strip()
        if stock not in ("IN_STOCK", "OUT_OF_STOCK"):
            continue
        mp = ((p.get("price_range") or {}).get("minimum_price") or {})
        price = (mp.get("plp_price") or {}).get("now_price")
        if stock == "IN_STOCK" and not isinstance(price, (int, float)):
            continue
        out[size] = {"in_stock": stock == "IN_STOCK", "price": float(price) if stock == "IN_STOCK" else None}
    return out


def _norm(size: str) -> str:
    size = str(size).strip()
    return size.rstrip("0").rstrip(".") if "." in size else size


def refresh_rows(rows: list[dict], url_key: str, sizes: dict[str, dict], now: str) -> int:
    """Update Jomashop rows of source_prices.csv for the item(s) whose Jomashop url contains url_key.
    Only rows whose source says Jomashop are touched (never another store's row). Returns number changed."""
    items = {r["item_id"] for r in rows if r.get("url") and url_key in r["url"] and "Jomashop" in (r.get("source") or "")}
    n = 0
    for r in rows:
        if r["item_id"] not in items or "Jomashop" not in (r.get("source") or ""):
            continue
        s = sizes.get(_norm(r["size"]))
        if not s:
            continue
        if s["in_stock"]:
            r["cost"] = f"{s['price']:.2f}"
            r["source"] = f"{TAG} {now[:10]} (stock + plp now_price; free shipping)"
            r["in_stock_sources"] = "1"
            r["url"] = r.get("url") or f"https://www.jomashop.com/{url_key}.html"
        else:
            r["cost"] = ""
            r["source"] = f"not in stock at Jomashop ({TAG} {now[:10]})"
            r["in_stock_sources"] = "0"
        r["checked_at"] = now
        n += 1
    return n


def main() -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = ROOT / "data" / "source_prices.csv"
    with path.open() as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    total = 0
    for p in sorted((ROOT / "data" / "probe").glob("Jomashop-*.json")):
        d = json.loads(p.read_text())
        for c in d.get("json_calls", []):
            if "productDetail" not in c.get("url", ""):
                continue
            try:
                body = json.loads(c["body"])
                key = body["data"]["productDetail"]["items"][0]["url_key"]
            except Exception:
                continue
            total += refresh_rows(rows, key, parse(body), now)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"jomashop: updated {total} rows")


if __name__ == "__main__":
    main()
