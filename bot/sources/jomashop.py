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


def parse_compact(text: str, keys: list[str]) -> dict[str, dict[str, float]]:
    """Browser-read format: 'idx size@price size@price/NVARIANTS ; idx ...' -> {url_key: {size: price}} (in-stock only).
    Width-labelled sizes (e.g. 8_EEE) are dropped and the key is flagged by a '?width' entry."""
    out: dict[str, dict[str, float]] = {}
    for chunk in re.split(r"\s;\s|\n", text.strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        head, _, rest = chunk.partition(" ")
        body = rest.rsplit("/", 1)[0] if "/" in rest else rest
        d: dict[str, float] = {}
        for tok in body.split():
            s, _, p = tok.partition("@")
            if "_" in s:
                d["?width"] = 0.0
            elif p:
                d[s] = float(p)
        out[keys[int(head)]] = d
    return out


def apply_instock(rows: list[dict], url_key: str, instock: dict[str, float], now: str) -> int:
    """STOCK-ONLY update from a browser read. The browser read's plp now_price is not reliable as a cost (the coupon is
    sometimes already in it, sometimes not), so prices are NEVER changed here: a priced row stays priced at its old cost
    while the size is in stock, and becomes 'not in stock' when the size is gone. Rows with no cost stay as they are
    until a full read (final_price + has_coupon) prices them. Items with width variants are skipped."""
    if "?width" in instock:
        return 0
    items = {r["item_id"] for r in rows if r.get("url") and url_key in r["url"] and "Jomashop" in (r.get("source") or "")}
    n = 0
    for r in rows:
        if r["item_id"] not in items or "Jomashop" not in (r.get("source") or ""):
            continue
        if not (r.get("cost") or "").strip():
            continue
        if _norm(r["size"]) in instock:
            r["checked_at"] = now  # still in stock at the same cost
        else:
            r["cost"], r["in_stock_sources"] = "", "0"
            r["source"] = f"not in stock at Jomashop (Chrome browser read {now[:10]})"
            r["checked_at"] = now
            n += 1
    return n


def apply_compact_file(path_in: str) -> None:
    keys = json.loads((ROOT / "data" / "jomashop_keys.json").read_text())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    res = parse_compact(open(path_in).read(), keys)
    path = ROOT / "data" / "source_prices.csv"
    with path.open() as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    changed = sum(apply_instock(rows, k, v, now) for k, v in res.items())
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"jomashop (browser): {len(res)} products read, {changed} rows changed")
