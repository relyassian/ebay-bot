"""Daily sync: compare every live size against the cheapest known source and fix it.

Inputs
- Live listings from eBay (Trading API).
- data/source_prices.csv — one row per item/size with the cheapest current NEW source.
  Written by the source adapters (M2+) or by the daily research task until adapters exist.
  Columns: item_id,size,cost,source,url,overseas,in_stock_sources,checked_at
  (size blank = item without sizes; cost blank = no source found)
- plans/approved/*.csv — changes Rafael approved (e.g. price raises). Applied once, then moved to plans/done/.

Decisions per size (all rules from CLAUDE.md / config.yaml)
- No profitable in-stock source → available 0                         (pre-approved, auto)
- Sold / zeroed size that is profitably sourceable again → available 1 (pre-approved, auto)
- Current price below the floor price for the cheapest source → available 0 now, and a raise is
  PROPOSED to Rafael (raises need approval)
- Price drops only come from approved plans or future pricing logic; never below the floor.
Source data older than `max_source_age_hours`, or no row at all, counts as unknown → a live size is hidden
and a hidden size is not relisted.
"""
from __future__ import annotations

import math

import csv
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from bot.config import ROOT, load_config
from bot.ebay.trading import Change, Listing
from bot.profit import (floor_price, is_taxable, item_min_net, landed_cost, net_profit, required_net,
                        store_shipping)

DATA = ROOT / "data" / "source_prices.csv"
ERRORS = ROOT / "data" / "sync_errors.txt"


@dataclass
class Source:
    cost: float | None
    source: str
    url: str
    overseas: bool
    in_stock_sources: int
    checked_at: datetime | None


def load_sources(path: Path = DATA) -> dict[tuple[str, str | None], Source]:
    out = {}
    if not path.exists():
        return out
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            if not r.get("item_id"):
                continue
            ts = r.get("checked_at") or ""
            out[(r["item_id"].strip(), (r.get("size") or "").strip() or None)] = Source(
                cost=float(r["cost"]) if (r.get("cost") or "").strip() else None,
                source=r.get("source", ""), url=r.get("url", ""),
                overseas=(r.get("overseas", "").strip().lower() in ("1", "true", "yes")),
                in_stock_sources=int(r.get("in_stock_sources") or 0),
                checked_at=datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None,
            )
    return out


def _sold_at() -> dict:
    """(item_id, size) -> time of the latest sale, from data/sales_log.csv."""
    import csv
    out = {}
    f = Path(__file__).resolve().parent.parent / "data" / "sales_log.csv"
    if not f.exists():
        return out
    for r in csv.DictReader(f.open()):
        try:
            t = datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            k = (r["item_id"], r["size"])
            if k not in out or t > out[k]:
                out[k] = t
        except Exception:
            continue
    return out


MISSES = ROOT / "data" / "stock_misses.json"


def load_misses() -> dict:
    import json
    try:
        return json.loads(MISSES.read_text())
    except Exception:
        return {}


def save_misses(m: dict) -> None:
    import json
    MISSES.write_text(json.dumps(m, indent=1, sort_keys=True))



def not_adding_value(listing, changes):
    """Changes that don't raise the listed value (price down or unchanged, stock down or unchanged).
    Used once eBay says the monthly listing limit is full: raises and relists would be refused anyway and each
    refusal spends one of the day's eBay calls."""
    keep = []
    for c in changes:
        v = next((x for x in listing.variations if x.size == c.size), None)
        cur_price = v.price if v else listing.price
        cur_avail = v.available if v else max((listing.quantity or 0) - (listing.sold or 0), 0)
        if c.new_price is not None and cur_price is not None and c.new_price > cur_price:
            continue
        if c.new_available is not None and c.new_available > cur_avail:
            continue
        keep.append(c)
    return keep


def decide(listing: Listing, sources: dict, cfg: dict, now: datetime | None = None, discount: float = 0.0,
           sold_at: dict | None = None, misses: dict | None = None):
    """Return (auto_changes, proposals, notes). Pure function: easy to test.
    notes: (kind, size, detail) with kind in hidden | relisted | waiting."""
    now = now or datetime.now(timezone.utc)
    max_age = cfg.get("sync", {}).get("max_source_age_hours", 36)
    min_sources = cfg["risk"]["min_sources_per_size"]
    auto, proposals, notes = [], [], []

    rows = ([(v.size, v.price, v.available, v.sold) for v in listing.variations] if listing.variations
            else [(None, listing.price, (listing.quantity or 0) - (listing.sold or 0), listing.sold or 0)])

    parked = listing.item_id in set(map(str, cfg.get("sync", {}).get("parked_items", [])))
    for size, price, available, sold in rows:
        if parked:      # Rafael, Dec 8: park slow listings (quantity 0, listing and watchers kept) to free room; remove from the list to bring back
            if available > 0:
                auto.append(Change(listing.item_id, size, new_available=0))
                notes.append(("hidden", size, "parked to free listing room"))
            continue
        src = sources.get((listing.item_id, size))
        fresh = bool(src and src.checked_at and (now - src.checked_at).total_seconds() <= max_age * 3600)
        key = f"{listing.item_id}|{size}"
        if fresh and src.cost is not None:
            if misses is not None:
                misses.pop(key, None)
        elif fresh and misses is not None and available > 0:
            # Rafael, Dec 3: many stores hold several pairs, so one "sold out" read is not enough to pull a size.
            # Hide only after `out_of_stock_grace_reads` DIFFERENT fresh reads in a row say sold out. Stale/missing data hides at once.
            rec = misses.get(key) or {"n": 0, "last": ""}
            stamp = src.checked_at.isoformat()
            if rec["last"] != stamp:
                rec = {"n": rec["n"] + 1, "last": stamp}
            misses[key] = rec
            if rec["n"] < int(cfg.get("sync", {}).get("out_of_stock_grace_reads", 2)):
                notes.append(("waiting", size, f"sold-out read {rec['n']}, watching before taking it off"))
                continue
        if not fresh or src.cost is None:
            # No current, in-stock source (none found, no data, or data too old) → never leave it on sale:
            # a sale there could only end in a cancellation. Hidden sizes stay hidden until fresh data says so.
            if available > 0:
                auto.append(Change(listing.item_id, size, new_available=0))
                notes.append(("hidden", size, "" if (fresh and src is not None) else "no current price data"))
            continue
        landed = landed_cost(src.cost, cfg, overseas=src.overseas, taxable=is_taxable(cfg, listing.item_id),
                             shipping=store_shipping(cfg, src.source))
        base = item_min_net(cfg, listing.item_id)
        mfn = cfg.get("pricing", {}).get("market_floor_net")
        if mfn:      # Rafael, Oct 21: the $75 floor applies here too, or this raise undoes every market drop
            base = min(base, float(mfn))
        need = floor_price(landed, cfg, base=base)
        # in an eBay sale (bot/markdown.py) the buyer pays price × (1 − discount): check profit at THAT price.
        # A raise takes the listing out of the sale (eBay rule), so `need` stays a full-price figure.
        paid = round(price * (1 - discount), 2)
        net_now = net_profit(paid, landed, cfg)
        enough_sources = (src.in_stock_sources >= min_sources or cfg.get("sync", {}).get("allow_single_source", False)
                          or (src.in_stock_sources >= 1
                              and listing.item_id in set(map(str, cfg.get("sync", {}).get("single_source_items", [])))))

        if net_now < required_net(paid, cfg, base):
            # Rafael (Oct 5): price changes don't need his OK. A raise of up to `auto_raise_pct` is applied
            # automatically (and the size stays/goes on sale); a bigger one wouldn't sell, so the size just
            # stays off sale until the store gets cheaper again.
            if need <= price * (1 + cfg.get("sync", {}).get("auto_raise_pct", 0.15)):
                auto.append(Change(listing.item_id, size, new_price=need,
                                   new_available=1 if enough_sources else 0))
                notes.append(("raised", size, need))
            elif available > 0:
                auto.append(Change(listing.item_id, size, new_available=0))
                notes.append(("hidden", size, f"loses money at ${price:.0f} (cheapest: {src.source} ${src.cost:.0f})"))
        elif available == 0 and enough_sources:
            # Dec 3 (Rafael): a sold size comes back as soon as a store has it again. But right after a sale the stored
            # row still shows the pair Rafael is about to buy (single unit): relisting on that stale read could sell
            # the same pair twice. Only relist on a source read taken AFTER the sale.
            relist_age = cfg.get("sync", {}).get("relist_max_age_hours", 36)   # Dec 8: staying live is unrestricted, but BRINGING a size back needs a recent read
            if not (src.checked_at and (now - src.checked_at).total_seconds() <= relist_age * 3600):
                notes.append(("waiting", size, "sold: waiting for a recent store check before relisting"))
                continue
            sale_t = (sold_at or {}).get((listing.item_id, size))
            if sale_t and src.checked_at and src.checked_at <= sale_t:
                notes.append(("waiting", size, "sold: waiting for a fresh store check taken after the sale"))
                continue
            auto.append(Change(listing.item_id, size, new_available=1))
            notes.append(("relisted", size, net_now))
        elif available == 0 and not enough_sources:
            notes.append(("waiting", size, f"only {src.in_stock_sources} source"))
    return auto, proposals, notes


def decays(listing: Listing, sources: dict, cfg: dict, log: dict, auto: list, now: datetime | None = None,
           discount: float = 0.0):
    """Pre-approved 3% price drops for sizes that are on sale, still profitable, and unsold at the same price
    for `pricing.decay_after_days`. Sizes already being changed this run are left alone."""
    from bot.pricing import decay_price, due, track
    now = now or datetime.now(timezone.utc)
    max_age = cfg.get("sync", {}).get("max_source_age_hours", 36)
    touched = {c.size for c in auto}
    out = []
    rows = ([(v.size, v.price, v.available) for v in listing.variations] if listing.variations
            else [(None, listing.price, (listing.quantity or 0) - (listing.sold or 0))])
    for size, price, available in rows:
        row = track(log, listing.item_id, size, price, now)
        if discount or available <= 0 or size in touched or not due(row, now, cfg):   # sale replaces drops
            continue
        src = sources.get((listing.item_id, size))
        if not (src and src.cost is not None and src.checked_at
                and (now - src.checked_at).total_seconds() <= max_age * 3600):
            continue
        new = decay_price(price, src.cost, src.overseas, cfg, taxable=is_taxable(cfg, listing.item_id),
                          shipping=store_shipping(cfg, src.source), base=item_min_net(cfg, listing.item_id))
        if new is not None:
            out.append(Change(listing.item_id, size, new_price=new))
    return out


def market_drops(listing: Listing, sources: dict, cfg: dict, auto: list, discount: float = 0.0,
                 now: datetime | None = None) -> list:
    """Rafael (Oct 7): "match market wherever you can". Lower each live size to just under the typical price other
    sellers ask for the same new shoe (data/market.json median, from the daily price check), but never below
    1.5x the required profit. When even that floor is above the market, go to the floor (as close as we can)."""
    from bot.market import market_for
    from bot.profit import floor_price
    now = now or datetime.now(timezone.utc)
    undercut = float(cfg.get("pricing", {}).get("undercut_cheapest", 0) or 0)
    # Rafael, Dec 3: price about $20 under the cheapest comparable new listing (incl. its shipping); $26 net stays the floor
    m = market_for(listing.item_id, min_n=1 if undercut else int(cfg.get("pricing", {}).get("market_min_n", 3)))
    if not m:
        return []
    from bot.profit import charm_near
    ch = m.get("cheapest")
    if isinstance(ch, dict):          # market.json stores the cheapest comp as a dict {price, ...}
        ch = ch.get("price")
    try:
        ch = float(ch) if ch is not None else None
    except (TypeError, ValueError):
        ch = None
    ref = ch if undercut and ch else m["median"]
    ref = ref - undercut if undercut and ch else ref
    target_mkt = charm_near(ref - 0.01, below=ref - 0.01)   # just under the reference, ending 4.99/9.99
    mult = cfg.get("pricing", {}).get("decay_floor_mult", 1.0)
    # Rafael (Oct 8) test: on a few listings, matching the market may go down to the $100 minimum (1x), not 1.5x
    if str(listing.item_id) in set(map(str, cfg.get("pricing", {}).get("floor100_items", []))):
        mult = 1.0
    base = item_min_net(cfg, listing.item_id)
    mf = cfg.get("pricing", {}).get("market_floor_net")
    if mf:       # Rafael, Oct 20: "willing to bring it down to $80" to get sales: market matching may go to $80 net
        base, mult = min(base, float(mf)), 1.0
    max_age = cfg.get("sync", {}).get("max_source_age_hours", 36)
    touched = {c.size for c in auto}
    rows = ([(v.size, v.price, v.available) for v in listing.variations] if listing.variations
            else [(None, listing.price, (listing.quantity or 0) - (listing.sold or 0))])
    out = []
    for size, price, available in rows:
        if available <= 0 or size in touched or price * (1 - discount) <= target_mkt:
            continue
        src = sources.get((listing.item_id, size))
        if not (src and src.cost is not None and src.checked_at
                and (now - src.checked_at).total_seconds() <= max_age * 3600):
            continue
        landed = landed_cost(src.cost, cfg, overseas=src.overseas, taxable=is_taxable(cfg, listing.item_id),
                             shipping=store_shipping(cfg, src.source))
        floor = floor_price(landed, cfg, base=base, mult=mult)
        new = max(target_mkt, floor)
        if new < price - 0.5:
            out.append(Change(listing.item_id, size, new_price=new))
    return out


def grid_raises(listing: Listing, auto: list) -> list:
    """Rafael (Nov 29): every price ends in 9.99, rounded UP to the next ten ($482.99 -> $489.99). Raises live sizes that
    are off that grid; skips sizes already changed this run and anything that would land above the eBay median."""
    from bot.market import market_for
    from bot.profit import charm_up
    m = market_for(listing.item_id, min_n=3)
    touched = {c.size for c in auto}
    rows = ([(v.size, v.price, v.available) for v in listing.variations] if listing.variations
            else [(None, listing.price, (listing.quantity or 0) - (listing.sold or 0))])
    out = []
    for size, price, available in rows:
        if available <= 0 or size in touched or not price:
            continue
        new = charm_up(price)
        if new <= price + 0.005 or abs(new - price) < 0.005:
            continue
        if m and m.get("median") and new > m["median"]:
            continue
        out.append(Change(listing.item_id, size, new_price=round(new, 2)))
    return out


def load_approved_plans(ext: str = "csv") -> list[Path]:
    d = ROOT / "plans" / "approved"
    return sorted(d.glob(f"*.{ext}")) if d.exists() else []


def apply_raw_plan(path: Path, token: str, live: bool) -> list[str]:
    """JSON plan: [{item_id, item_xml, ...}] → ReviseFixedPriceItem each (titles, descriptions, specifics, offers).
    If eBay refuses a title change (e.g. listing has sales), retry once without the title."""
    import json
    import re
    from bot.ebay.trading import _call
    from bot.report import short_name
    out = []
    for row in json.loads(path.read_text()):
        name = short_name(row.get("new_title") or row.get("old_title") or row["item_id"])
        if not live:
            out.append(f"(test mode) would update {name}")
            continue
        try:
            _call("ReviseFixedPriceItem", row["item_xml"], token)
            out.append(f"{name}: updated")
        except Exception as e:
            if "<Title>" in row["item_xml"] and "itle" in str(e):
                try:
                    _call("ReviseFixedPriceItem", re.sub(r"<Title>.*?</Title>", "", row["item_xml"]), token)
                    out.append(f"{name}: updated (eBay kept the old title)")
                    continue
                except Exception as e2:
                    e = e2
            out.append(f"⚠️ {name}: eBay refused ({str(e)[:160]})")
    return out


def archive_plan(p: Path) -> None:
    done = ROOT / "plans" / "done"
    done.mkdir(parents=True, exist_ok=True)
    shutil.move(str(p), done / p.name)


def run(live: bool) -> list:
    from bot.cli import read_plan
    from bot.ebay.auth import access_token
    from bot.ebay.trading import build_revise_xml, get_active_item_ids, get_item, revise
    from bot.listing import PAUSE_FLAG
    from bot.raises import save_proposals
    from bot.report import short_name, sync_report

    cfg = load_config()
    live = live and not cfg.get("dry_run", True)
    if PAUSE_FLAG.exists():
        return ["⏸ Bot is paused, so no listing changes were made. Send RESUME to turn it back on."]
    token = access_token()
    if live:   # Dec 13: re-assert every run that zero-stock listings stay up instead of ending
        try:
            from bot.ebay.trading import ensure_out_of_stock_option
            print("Out-of-stock option ON (confirmed)." if ensure_out_of_stock_option(token)
                  else "WARNING: out-of-stock option not confirmed.")
        except Exception as e:
            print("Out-of-stock option check failed:", str(e)[:200])
    sources = load_sources()
    ignore = set(map(str, cfg.get("sync", {}).get("ignore_items", [])))
    from bot.pricing import load_log, save_log
    applied, groups, props, checked, errors = [], {}, [], 0, []
    cap_hit = False
    price_log = load_log()
    misses = load_misses()
    from bot import experiments as exp
    exp_state = exp.load()

    # 1) approved plans first (e.g. price raises Rafael said yes to)
    for plan in load_approved_plans():
        for item_id, changes in read_plan(plan).items():
            listing = get_item(item_id, token)
            build_revise_xml(listing, changes)          # validates every size exists, even in dry run
            if live:
                revise(listing, changes, token, cfg["listing"]["quantity_per_size"])
            applied.append(f"{short_name(listing.title)}: {len(changes)} size(s) updated")
        if live:
            archive_plan(plan)
    for plan in load_approved_plans("json"):
        applied += apply_raw_plan(plan, token, live)
        if live:
            archive_plan(plan)

    # 2) sync every active listing
    # Dec 3: eBay's daily call quota can't cover every listing on every run, so go through them oldest-checked first
    # and stop cleanly the moment eBay says the quota is spent; the next run picks up where this one stopped.
    import json as _json
    cur_f = ROOT / "data" / "sync_cursor.json"
    try:
        cursor = _json.loads(cur_f.read_text())
    except Exception:
        cursor = {}
    ids = sorted(get_active_item_ids(token), key=lambda i: cursor.get(i, ""))
    for item_id in ids:
        if item_id in ignore:
            continue
        try:
            listing = get_item(item_id, token)
        except Exception as e:
            if "exceeded usage limit" in str(e):
                errors.append(f"eBay call quota spent after {checked} listings; the rest go first next run")
                break
            errors.append(f"{item_id}: couldn't read it from eBay ({str(e)[:200]})")
            continue
        cursor[item_id] = datetime.now(timezone.utc).isoformat()
        words = [w.lower() for w in cfg.get("sync", {}).get("ignore_title_words", [])]
        if any(w in listing.title.lower() for w in words):
            continue
        try:
            checked += 1
            try:
                from bot.shipto import apply as _shipto
                note = _shipto(cfg, item_id, token, live)
                if note:
                    print("shipto", note)
            except Exception as e:      # eBay may want an international service on this listing: log it, keep syncing
                errors.append(f"{item_id}: couldn't open it to other countries ({str(e)[:200]})")
            if cfg.get("listing", {}).get("fuller_titles"):
                from bot.titles import enhance
                new_title = enhance(listing.title, listing.specifics)
                if new_title:
                    print(f"title {item_id}: {listing.title!r} -> {new_title!r}")
                    if live:
                        try:
                            from bot.ebay.trading import revise_title
                            revise_title(item_id, new_title, token)
                            groups.setdefault("titles", []).append((short_name(new_title), [None], 1, "", None, listing.url))
                        except Exception as e:      # eBay may refuse title edits on some listings: not worth a warning
                            print(f"title not updated for {item_id}: {str(e)[:200]}")
            from bot.markdown import discount_for
            disc = discount_for(item_id)
            from bot.ads import cfg_for
            icfg = cfg_for(cfg, listing.item_id)          # this listing's own ad rate (Oct 7)
            auto, proposals, notes = decide(listing, sources, icfg, discount=disc, sold_at=_sold_at(), misses=misses)
            drops = (decays(listing, sources, icfg, price_log, auto, discount=disc)
                     if cfg.get("pricing", {}).get("decay", True) else [])
            if cfg.get("pricing", {}).get("match_market", False):
                mk = market_drops(listing, sources, icfg, auto, discount=disc)
                drops = [c for c in drops if c.size not in {m.size for m in mk}] + mk
            held = exp.active(cfg, item_id)             # price-test listing: held at its test price (Dec 1)
            if held:
                drops = []
            auto += drops
            notes += [("lowered", c.size, c.new_price) for c in drops]
            if held:
                if str(item_id) in exp.down_items(cfg):
                    def _step(size, price, _l=listing, _i=icfg):
                        from bot.pricing import decay_price
                        src = sources.get((_l.item_id, size))
                        if not (src and src.cost is not None):
                            return None
                        return decay_price(price, src.cost, src.overseas, _i, taxable=is_taxable(cfg, _l.item_id),
                                           shipping=store_shipping(cfg, src.source), base=item_min_net(cfg, _l.item_id))
                    xr = exp.drops(cfg, listing, auto, exp_state, _step)
                else:
                    xr = exp.raises(cfg, listing, auto, exp_state)
                auto += xr
                notes += [("raised" if str(item_id) in exp.up_items(cfg) else "lowered", c.size, c.new_price) for c in xr]
            if not disc and not held:         # listings in an eBay sale keep their price until the sale ends
                auto += grid_raises(listing, auto)
            if auto and cap_hit:
                auto = not_adding_value(listing, auto)
            if auto and live:
                try:
                    revise(listing, auto, token, cfg["listing"]["quantity_per_size"])
                except Exception as e:      # one listing failing must not stop the others
                    if "exceed the amount you can list" in str(e):
                        cap_hit = True      # the monthly limit is full: stop sending changes that add value
                    errors.append(f"{short_name(listing.title)} ({item_id}): eBay refused the change ({str(e)[:300]})")
                    continue
            if live:
                from bot.pricing import track
                for c in drops:
                    row = track(price_log, item_id, c.size, c.new_price, datetime.now(timezone.utc))
                    row["drops"] = row.get("drops", 0) + 1
            name, total = short_name(listing.title), max(len(listing.variations), 1)
            for kind in ("relisted", "hidden", "waiting", "lowered", "raised"):
                rows = [n for n in notes if n[0] == kind]
                if not rows:
                    continue
                extra = ""
                if kind in ("lowered", "raised"):
                    extra = "now from $" + f"{min(r[2] for r in rows):,.2f}"
                if kind == "relisted":
                    nets = [r[2] for r in rows]
                    extra = (f"you'd make ${min(nets):.0f}" if min(nets) == max(nets)
                             else f"you'd make ${min(nets):.0f}–${max(nets):.0f}")
                groups.setdefault(kind, []).append((name, [r[1] for r in rows], total, extra, listing.photo, listing.url))
            for p in proposals:
                props.append({"item_id": item_id, "size": p[1], "old": p[2], "new": p[3], "name": name,
                              "store": p[5], "cost": p[6], "photo": listing.photo, "url": listing.url})
        except Exception as e:      # Dec 4: one listing's bug must never stop the whole run
            errors.append(f"{item_id}: skipped after an internal error ({type(e).__name__}: {str(e)[:200]})")
            print(f"sync error on {item_id}:", repr(e))
            continue

    if live:
        cur_f.write_text(_json.dumps(cursor))
        save_log(price_log)
        save_misses(misses)
        exp.save(exp_state, cfg)
    raises = save_proposals(props)
    msgs = sync_report(live, applied, groups, raises, checked)
    if live:
        from bot.digest import log_changes
        log_changes({k: sum(len(r[1]) for r in v) for k, v in groups.items()})
        if errors:
            from bot.notices import add
            for e in errors:
                if "System error" in e or "try again later" in e:
                    continue        # eBay hiccup: the next run (within hours) retries it; not worth Rafael's time
                add("problem", e[:200])
    ERRORS.write_text("\n".join(errors) + ("\n" if errors else ""))
    if errors:
        print("SYNC ERRORS:\n" + "\n".join(errors))
        msgs[0] += "\n\n⚠️ Couldn't update " + str(len(errors)) + " listing(s); I'm looking into it:\n" + "\n".join(
            "• " + e[:160] for e in errors)
    newest = max((x.checked_at for x in sources.values() if x.checked_at), default=None)
    age_h = (datetime.now(timezone.utc) - newest).total_seconds() / 3600 if newest else None
    if age_h is None or age_h > 20:
        msgs[0] += ("\n\n⚠️ Store prices haven't been refreshed yet today. Either the morning research is still running "
                    "(you'll get an updated report when it finishes) or it couldn't reach your Mac. Listings stay as "
                    "they were, a backup run tries again at 10am, and nothing is relisted until stock is confirmed.")
    return msgs
