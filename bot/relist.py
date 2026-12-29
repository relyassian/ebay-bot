"""Relist listings eBay ended (Rafael, Dec 13: nothing may end until he cancels it).

Why they end: an older (non-GTC) listing ends when every size hits 0 stock. `ensure_out_of_stock_option` stops that for
good; this relists the ones already ended. Every size comes back at quantity 0 and the normal sync brings sizes live
only when a store has them in stock at a price that clears the floor, so a relist never puts an unbuyable pair up.
eBay gives a relisted item a NEW item number, so the old number is remapped in the bot's data files."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def remap_item_id(old: str, new: str) -> list[str]:
    done = []
    f = ROOT / "data" / "source_prices.csv"
    if f.exists():
        rows = list(csv.reader(f.open(newline="")))
        n = 0
        for r in rows[1:]:
            if r and r[0] == old:
                r[0] = new; n += 1
        if n:
            csv.writer(f.open("w", newline="")).writerows(rows); done.append(f"source_prices {n} rows")
    for name in ("price_log.json",):
        g = ROOT / "data" / name
        if g.exists():
            d = json.loads(g.read_text())
            if old in d:
                d[new] = d.pop(old); g.write_text(json.dumps(d, indent=1)); done.append(name)
    g = ROOT / "data" / "drafts_state.json"
    if g.exists():
        t = g.read_text()
        if old in t:
            g.write_text(t.replace(f'"{old}"', f'"{new}"')); done.append("drafts_state")
    return done


def run(live: bool) -> int:
    from bot.alerts import send as tg_send
    from bot.ebay.auth import access_token
    from bot.ebay.trading import ensure_out_of_stock_option, get_ended_unsold_ids, get_item, relist_item
    token = access_token()
    if live:
        print("Out-of-stock option ON (confirmed by reading it back)." if ensure_out_of_stock_option(token)
              else "WARNING: could not confirm the out-of-stock option.")
    ended = get_ended_unsold_ids(token)
    print(f"{len(ended)} ended unsold listings: {ended}")
    out = []
    for item_id in ended:
        try:  # read-only audit (Rafael, Dec 28): why did eBay end this listing?
            from bot.ebay.trading import _call, NS
            r = _call("GetItem", f"<ItemID>{item_id}</ItemID><DetailLevel>ReturnAll</DetailLevel>", token)
            g = lambda t: r.findtext(f"e:Item/{t}", "", NS)
            print(f"  AUDIT {item_id}: duration={g('e:ListingDuration')} status={g('e:SellingStatus/e:ListingStatus')} "
                  f"start={g('e:ListingDetails/e:StartTime')} end={g('e:ListingDetails/e:EndTime')} "
                  f"endreason={g('e:ListingDetails/e:EndingReason')} sold={g('e:SellingStatus/e:QuantitySold')} "
                  f"qty={g('e:Quantity')} relisted_to={g('e:ListingDetails/e:RelistedItemID')}")
        except Exception as ex:
            print(f"  AUDIT {item_id}: failed {ex}")
        listing = get_item(item_id, token)
        new, msgs = relist_item(listing, token, live)
        print(f"{item_id} {listing.title[:60]!r}: {'RELISTED as ' + new if live and new else new} {msgs}")
        if live and new and new != "verified":
            print("  remapped:", remap_item_id(item_id, new))
            out.append(f"{listing.title[:50]} -> {new}")
    if live and out:
        tg_send("Relisted ended listings (sizes come back as stores confirm stock):\n" + "\n".join(out))
    return 0
