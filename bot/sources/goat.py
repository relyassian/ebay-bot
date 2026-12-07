"""Apply a GOAT in-browser read to data/source_prices.csv.

Input lines: "<idx> <native_size>@<price> ..." (new + good-condition boxes, lowest
price per native size). idx indexes the slug list. Native->US offset is inferred
per slug from sheet rows that already have a cost (GOAT native = US + offset).
Sheet cost = raw GOAT price. Sizes absent from GOAT are marked out of stock.
"""
import csv
from collections import defaultdict

OFFSETS = (-0.5, 0, 0.5, -1, 1, 33, -33)


def fmt(x):
    return "%g" % x


def parse_lines(text):
    out = {}
    for line in text.splitlines():
        p = line.split()
        if not p:
            continue
        out[int(p[0])] = {t.split("@")[0]: float(t.split("@")[1]) for t in p[1:]}
    return out


def infer_offset(rows, g, tol=1.5):
    best = None
    for off in OFFSETS:
        m = sum(1 for r in rows if r["cost"] and fmt(float(r["size"]) + off) in g
                and abs(g[fmt(float(r["size"]) + off)] - float(r["cost"])) < tol)
        if best is None or m > best[0]:
            best = (m, off)
    return best


def apply(rows, slugs, data, now):
    by = defaultdict(list)
    for r in rows:
        if r["source"].startswith("GOAT") and r["url"]:
            by[r["url"].split("/sneakers/")[-1]].append(r)
    stats = defaultdict(int)
    changes = []
    for i, s in enumerate(slugs):
        g = data.get(i)
        rs = by.get(s, [])
        if not g or not rs:
            stats["skipped_slug"] += 1
            continue
        m, off = infer_offset(rs, g)
        priced = sum(1 for r in rs if r["cost"])
        if priced and m < max(1, priced // 2):
            stats["skipped_nomatch"] += 1
            continue
        for r in rs:
            try:
                key = fmt(float(r["size"]) + off)
            except ValueError:
                continue
            old = r["cost"]
            if key in g:
                new = fmt(g[key])
                if old != new:
                    changes.append((r["item_id"], r["size"], old, new))
                r["cost"] = new
                r["source"] = "GOAT (Chrome read %s)" % now[:10]
                r["in_stock_sources"] = "1"
            else:
                if old:
                    changes.append((r["item_id"], r["size"], old, "OUT"))
                r["cost"] = ""
                r["source"] = "GOAT: no new ask for this size %s" % now[:10]
                r["in_stock_sources"] = "0"
            r["checked_at"] = now
            stats["rows"] += 1
    return stats, changes


def main(slugs_path, data_path, csv_path, now, write=False):
    import json
    slugs = json.load(open(slugs_path))
    data = parse_lines(open(data_path).read())
    with open(csv_path) as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    stats, changes = apply(rows, slugs, data, now)
    if write:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    return stats, changes
