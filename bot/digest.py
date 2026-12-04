"""The one morning Telegram update (Rafael, Oct 5; simplified Dec 3, sent after 10am NY): very short — sales, watchers,
unanswered buyer messages, and only what needs him. New listings and price changes are not announced separately."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

from bot.config import ROOT, load_config

STATS = ROOT / "data" / "stats.json"
DAYLOG = ROOT / "data" / "day_log.json"
SENT = ROOT / "data" / "last_digest_date.txt"
NY = ZoneInfo("America/New_York")


def log_changes(counts: dict) -> None:
    """Called by every sync run: accumulate size counts per change kind until the next morning update."""
    d = json.loads(DAYLOG.read_text()) if DAYLOG.exists() else {}
    for k, v in counts.items():
        d[k] = d.get(k, 0) + v
    DAYLOG.write_text(json.dumps(d))


def _sent_on_remote() -> str:
    """Date in the repo's latest copy of last_digest_date.txt. A queued run checks out an older commit, so the
    local file can be stale (Oct 7: the update went out twice)."""
    import subprocess
    try:
        subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=ROOT, timeout=60, check=True)
        return subprocess.run(["git", "show", "origin/main:data/last_digest_date.txt"], cwd=ROOT, timeout=30,
                              capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


def due() -> bool:
    now = datetime.now(NY)
    today = now.strftime("%Y-%m-%d")
    if now.hour < 10 or (SENT.exists() and SENT.read_text().strip() == today):
        return False
    return _sent_on_remote() != today


def _stats_cheap(token: str, ignore: set, cfg: dict) -> dict:
    """Watchers + sizes on sale from GetMyeBaySelling pages (200 listings per call) and data/snapshot.json (sizes).
    Returns {} when eBay's answer lacks WatchCount, so the caller falls back to the slow per-listing path."""
    from bot.ebay.trading import NS, _call
    from bot.report import short_name
    snap = {}
    try:
        for r in json.loads((ROOT / "data" / "snapshot.json").read_text()):
            snap[str(r["item_id"])] = r
    except Exception:
        pass
    out, page, seen_watch = {}, 1, False
    while True:
        root = _call("GetMyeBaySelling", "<ActiveList><Include>true</Include><Pagination>"
                     f"<EntriesPerPage>200</EntriesPerPage><PageNumber>{page}</PageNumber></Pagination></ActiveList>", token)
        for it in root.findall("e:ActiveList/e:ItemArray/e:Item", NS):
            t = lambda p: it.findtext(p, namespaces=NS)
            iid, title = t("e:ItemID"), t("e:Title") or ""
            if t("e:WatchCount") is not None:
                seen_watch = True
            if iid in ignore or any(w.lower() in title.lower() for w in cfg.get("ignore_title_words", [])):
                continue
            sizes = (snap.get(iid) or {}).get("sizes")
            live = (sum(1 for z in sizes if int(z.get("available") or 0) > 0) if sizes else
                    int((int(t("e:Quantity") or 0) - int(t("e:SellingStatus/e:QuantitySold") or 0)) > 0))
            out[iid] = {"name": short_name(title, 34), "views": 0, "watchers": int(t("e:WatchCount") or 0), "live": live}
        pages = int(root.findtext("e:ActiveList/e:PaginationResult/e:TotalNumberOfPages", "1", NS) or 1)
        if page >= pages:
            break
        page += 1
    return out if seen_watch else {}


def _stats(token: str) -> dict:
    """Views (HitCount), watchers and sizes on sale for every active listing."""
    from bot.ebay.trading import NS, _call, get_active_item_ids
    from bot.report import short_name
    cfg = load_config().get("sync", {})
    ignore = set(map(str, cfg.get("ignore_items", [])))
    cheap = _stats_cheap(token, ignore, cfg)       # Dec 3: 1-2 calls instead of one GetItem per listing (eBay daily quota)
    if cheap:
        return cheap
    out = {}
    for iid in get_active_item_ids(token):
        if iid in ignore:
            continue
        it = _call("GetItem", f"<ItemID>{iid}</ItemID><DetailLevel>ReturnAll</DetailLevel>"
                              "<IncludeWatchCount>true</IncludeWatchCount>", token).find("e:Item", NS)
        t = lambda p: it.findtext(p, namespaces=NS)
        title = t("e:Title") or ""
        if any(w.lower() in title.lower() for w in cfg.get("ignore_title_words", [])):
            continue
        vs = it.findall("e:Variations/e:Variation", NS)
        live = sum(1 for v in vs if int(v.findtext("e:Quantity", namespaces=NS) or 0)
                   - int(v.findtext("e:SellingStatus/e:QuantitySold", namespaces=NS) or 0) > 0) if vs else \
            int((int(t("e:Quantity") or 0) - int(t("e:SellingStatus/e:QuantitySold") or 0)) > 0)
        out[iid] = {"name": short_name(title, 34), "views": int(t("e:HitCount") or 0),
                    "watchers": int(t("e:WatchCount") or 0), "live": live}
    return out


def _views(ids: list[str]) -> tuple[dict, dict] | None:
    """Listing page views per listing from eBay's Analytics API: (yesterday, last 7 days).
    None when the token lacks the analytics scope (Rafael must re-approve once via connect-ebay)."""
    import requests
    from datetime import timedelta
    from bot.ebay.auth import access_token
    try:
        tok = access_token(analytics=True)
    except Exception as e:
        print("views unavailable:", e)
        return None
    end = datetime.now(NY).date() - timedelta(days=1)
    out = []
    for start in (end, end - timedelta(days=6)):
        got = {}
        for i in range(0, len(ids), 200):
            f = (f"marketplace_ids:{{EBAY_US}},date_range:[{start:%Y%m%d}..{end:%Y%m%d}],"
                 f"listing_ids:{{{'|'.join(ids[i:i + 200])}}}")
            r = requests.get("https://api.ebay.com/sell/analytics/v1/traffic_report",
                             params={"dimension": "LISTING", "metric": "LISTING_VIEWS_TOTAL", "filter": f},
                             headers={"Authorization": f"Bearer {tok}"}, timeout=60)
            if r.status_code != 200:
                print("views error:", r.status_code, r.text[:300])
                return None
            for rec in r.json().get("records", []):
                got[rec["dimensionValues"][0]["value"]] = int(float(rec["metricValues"][0].get("value") or 0))
        out.append(got)
    return out[0], out[1]


def _health() -> str:
    """One line: is the machine healthy? (Rafael, Dec 3: self-healing, one health line in the daily message.)"""
    problems = []
    f = ROOT / "data" / "last_daily_run.txt"
    try:
        age = (datetime.now(NY).date() - datetime.fromisoformat(f.read_text().strip()).date()).days
        if age >= 2:
            problems.append(f"daily sync last ran {age} days ago")
    except Exception:
        problems.append("daily sync status unknown")
    src = ROOT / "data" / "source_prices.csv"
    if src.exists():
        age_h = (datetime.now().timestamp() - src.stat().st_mtime) / 3600
        if age_h > 36:
            problems.append(f"store prices are {age_h / 24:.0f} days old")
    err = ROOT / "data" / "sync_errors.txt"
    quota = 0
    other = 0
    if err.exists():
        for ln in err.read_text().splitlines():
            if "exceeded usage limit" in ln:
                quota += 1
            elif ln.strip():
                other += 1
    if quota:
        problems.append(f"eBay call limit hit on {quota} listings (retries on its own)")
    if other:
        problems.append(f"{other} listings had errors")
    return "✅ All systems normal" if not problems else "🛠 Health: " + "; ".join(problems)


def build(token: str) -> str:
    from bot.notices import pop_all
    now = datetime.now(NY)
    today = now.strftime("%Y-%m-%d")
    hist = json.loads(STATS.read_text()) if STATS.exists() else {}
    older = [k for k in hist if k < today]
    prev = hist[max(older)] if older else {}
    cur = _stats(token)
    hist[today] = cur

    on_sale = [i for i, v in cur.items() if v["live"]]
    watchers = sum(v["watchers"] for v in cur.values())
    dw = watchers - sum(v.get("watchers", 0) for v in prev.values()) if prev else None
    sign = lambda x: "" if x is None else f" ({'+' if x >= 0 else ''}{x})"
    views = _views(list(cur))
    if views:                                   # keep per-listing views (yesterday / last 7 days) for later decisions
        for i, v in cur.items():
            v["views"], v["views_7d"] = views[0].get(i, 0), views[1].get(i, 0)
    STATS.write_text(json.dumps({k: hist[k] for k in sorted(hist)[-14:]}))
    lines = [f"<b>☀️ Daily update · {now:%a %b %-d}</b>"]
    # sales since the last update
    sold = []
    f = ROOT / "data" / "sales_log.csv"
    last = SENT.read_text().strip() if SENT.exists() else ""
    if f.exists():
        sold = [r for r in csv.DictReader(f.open()) if r["date"][:10] >= last]
    lines.append(f"<b>💰 Sales: {len(sold)} since yesterday</b>" + "".join(
        f"\n• {escape(r['title'][:40])} US {r['size']} · ${float(r['sold_price']):,.0f}" for r in sold)
        if sold else "Sales: none yet")
    lines.append(f"Watchers: {watchers}{sign(dw)}")
    # unanswered buyer messages (refreshed hourly by the message desk)
    mo = ROOT / "data" / "messages_open.json"
    try:
        un = json.loads(mo.read_text()).get("unanswered", []) if mo.exists() else []
    except Exception:
        un = []
    lines.append(f"Messages waiting for a reply: {len(un)}" + "".join(
        f"\n• {escape(str(m.get('sender', '')))}: {escape(str(m.get('body', ''))[:70])}" for m in un[:5]))
    lines.append(_health())
    DAYLOG.write_text("{}")
    needs = pop_all()
    act = [n for n in needs if n["kind"] in ("approve", "problem")]
    if act:
        lines.append("")
        lines.append("<b>⚠️ Needs you:</b>")
        lines += [f"⚠️ {escape(n['text'])}" for n in act[:4]]
        if len(act) > 4:
            lines.append(f"…and {len(act) - 4} more")
    else:
        lines.append("Nothing for you to do.")
    SENT.write_text(today + "\n")
    return "\n".join(lines)
