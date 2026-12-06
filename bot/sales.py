"""Sale alerts: for every new order, tell Rafael exactly what to buy, where, and the address to paste."""
from __future__ import annotations

from bot.config import ROOT, load_config
from bot.report import short_name
from bot.sync import load_sources

SEEN = ROOT / "data" / "seen_orders.txt"


def _cash_line() -> str:
    """Money out on recent buys (last 21 days, eBay holds payouts) against the $5,000 cap."""
    import csv
    from datetime import date, timedelta
    f = ROOT / "data" / "purchases.csv"
    if not f.exists():
        return ""
    cutoff = (date.today() - timedelta(days=21)).isoformat()
    tot = 0.0
    for r in csv.DictReader(f.open()):
        try:
            if r["date"] >= cutoff:
                tot += float(r["cost"])
        except (ValueError, KeyError):
            pass
    return f"💵 Spent on buys in the last 21 days: ${tot:,.0f} of the $5,000 cap"


def run() -> list[str]:
    from bot.ebay.auth import access_token
    from bot.ebay.trading import get_recent_sales

    seen = set(SEEN.read_text().split()) if SEEN.exists() else set()
    sources = load_sources()
    alerts, new_keys = [], []
    from bot.ebay.trading import get_item
    token = access_token()
    for s in get_recent_sales(token):
        key = f"{s.order_id}:{s.item_id}:{s.size}"
        if key in seen:
            continue
        src = sources.get((s.item_id, s.size))
        name = short_name(s.title, 60)
        cfg_all = load_config()
        cfg_sync = cfg_all.get("sync", {})
        own = (s.item_id in set(map(str, cfg_sync.get("ignore_items", [])))
               or any(w.lower() in s.title.lower() for w in cfg_sync.get("ignore_title_words", [])))
        from html import escape as e
        from datetime import datetime, timedelta
        profit_txt = ""
        if own:
            buy = "BUY: this is your own item, just pack it up."
        elif src and src.cost is not None:
            from bot.promos import lines_for
            store = src.source.split("(")[0].split()[0] if src.source else "the store"
            from bot.profit import landed_cost, net_profit, with_category_fee, is_taxable
            from bot.ads import cfg_for
            cfgc = cfg_for(cfg_all, s.item_id)           # this listing's own ad rate (0 if its ad was removed) + category fee
            _ov, _tx = bool(getattr(src, "overseas", False)), is_taxable(cfgc, s.item_id)
            landed = landed_cost(src.cost, cfgc, overseas=_ov, taxable=_tx)
            _net = net_profit(s.price, landed, cfgc)
            profit_txt = f"Profit: about ${_net:,.0f} (cost ${src.cost:,.0f} + shipping/tax)"
            _floor = float(cfgc.get("profit", {}).get("floor", 50))
            # Dec 6 (Rafael: never lose money again): the most the store may cost and still keep the floor profit
            lo, hi = 0.0, float(s.price)
            for _ in range(40):
                mid = (lo + hi) / 2
                if net_profit(s.price, landed_cost(mid, cfgc, overseas=_ov, taxable=_tx), cfgc) >= _floor:
                    lo = mid
                else:
                    hi = mid
            profit_txt += f"\nDon't pay more than ${lo:,.2f} at the store (keeps at least ${_floor:,.0f} profit)."
            if _net < _floor:
                profit_txt = ("⚠️ LOW PROFIT: " + profit_txt + f"\nThis sale is already under ${_floor:,.0f}. Look for a cheaper store or a code before buying.")
            codes = [l for l in lines_for(store) if l.startswith("🏷")]
            more = [l for l in lines_for(store) if not l.startswith("🏷")]
            buy = (f"BUY US {s.size or '-'} at {store}, about ${src.cost:,.2f}:\n{src.url}\n"
                   + ("\n".join(codes) if codes else "No code on file") + "\n" + "\n".join(more))
        else:
            buy = f"BUY US {s.size or '-'}: ⚠️ no store on file. Check the stores now."
        f = cfg_all.get("fulfillment", {})
        ag = any("evtn" in l.lower() for l in (s.ship_to or []))
        # Dec 6 (Rafael): authenticated items too, store -> eBay authenticator directly, but ONLY from stores whose checkout is
        # known to keep the eVTN intact on address line 2 (sources.yaml eVTN_ok: true). GOAT truncated it, so it stays on the NJ route.
        _ag_direct = False
        if ag and f.get("direct_ship_ag") and s.ship_to and src is not None:
            import yaml
            _sy = yaml.safe_load((ROOT / "sources.yaml").read_text()) or {}
            _store = (src.source or "").split("(")[0].split()[0].lower() if src.source else ""
            _ag_direct = _sy.get(_store, {}).get("eVTN_ok") is True
        if _ag_direct:
            ship = ("SHIP THE STORE ORDER STRAIGHT TO EBAY'S AUTHENTICATOR (copy EXACTLY, keep the eVTN on line 2):\n"
                    + "\n".join(s.ship_to)
                    + "\nAsk for a plain box, no invoice or prices. If checkout changes or cuts the eVTN line, cancel that checkout and use the NJ address instead.")
        elif f.get("direct_ship_non_ag") and not ag and s.ship_to:
            # Rafael, Dec 4: ship straight to the buyer whenever possible (anything not going through Authenticity Guarantee).
            ship = ("SHIP THE STORE ORDER STRAIGHT TO THE BUYER (copy exactly):\n" + "\n".join(s.ship_to)
                    + "\nAsk the store for a plain box with no invoice or prices. Add the tracking number to eBay when the store sends it.")
        else:
            ship = ("SHIP THE STORE ORDER TO (copy exactly):\n" + "\n".join(f.get("buy_ship_to", []))
                    + "\nThen repack plainly (no store paperwork) and send it with eBay's free label in this order.")
        try:
            by = (datetime.fromisoformat(s.created.replace("Z", "+00:00"))
                  + timedelta(days=int(f.get("ship_by_days", 7)))).strftime("%a %b %-d")
        except Exception:
            by = "see the eBay sale email"
        extras = []
        if src and getattr(src, "in_stock_sources", 1) is not None and int(getattr(src, "in_stock_sources", 2) or 0) <= 1 and not own:
            extras.append("⚡ Buy fast: only one store has this size in stock.")
        if s.buyer_note:
            extras.append("📝 Buyer note: " + s.buyer_note[:200])
        extras.append(_cash_line())
        # Rafael (Dec 3): ONE bold message right away: item, sale price, profit, address, links, code, ship-by
        text = (f"<b>💰 SOLD! {e(name)} · US {e(str(s.size or '-'))}</b>\n"
                f"<b>Sold for ${s.price:,.2f}</b>" + (f" · <b>{e(profit_txt)}</b>" if profit_txt else "") + "\n"
                f"Order {e(s.order_id)} · ship to eBay by about {e(by)}\n\n"
                f"<b>{e(buy)}</b>\n\n{e(ship)}"
                f"\n\n" + "\n".join(e(x) for x in extras if x) +
                f"\n\nSale page: https://www.ebay.com/itm/{s.item_id}")
        alerts.append({"text": text, "html": True})
        new_keys.append(key)
        try:
            from bot.pricing import log_sale
            log_sale(s.item_id, s.size, s.title, s.price, s.order_id)
        except Exception as e:
            print("sales log error:", e)
    if new_keys:
        SEEN.parent.mkdir(exist_ok=True)
        with SEEN.open("a") as f:
            f.write("\n".join(new_keys) + "\n")
    return [a for a in alerts if a]
