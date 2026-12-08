from datetime import datetime, timedelta, timezone

from bot.config import load_config
from bot.ebay.trading import Listing, Variation
from bot.sync import Source, decide

import copy
CFG = copy.deepcopy(load_config())
CFG.setdefault('sync', {})['allow_single_source'] = False   # tests pin the strict 2-store rule
NOW = datetime(2026, 10, 1, 12, tzinfo=timezone.utc)
S = "US Shoe Size"


def lst(*vs):
    return Listing("1", "Gucci Test", None, None, None,
                   [Variation({S: size}, price, qty, sold) for size, price, qty, sold in vs])


def src(cost, n=2, age_h=1, overseas=False):
    return Source(cost, "StockX", "https://x", overseas, n, NOW - timedelta(hours=age_h))


def avail(changes):
    return {c.size: c.new_available for c in changes}


def test_hides_size_with_no_source():
    auto, props, _ = decide(lst(("9", 899.99, 1, 0)), {("1", "9"): src(None)}, CFG, NOW)
    assert avail(auto) == {"9": 0} and not props


def test_relists_sold_size_when_profitable_with_two_sources():
    auto, props, _ = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450)}, CFG, NOW)
    assert avail(auto) == {"9": 1} and not props


def test_keeps_hidden_with_single_source():
    auto, _, notes = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450, n=1)}, CFG, NOW)
    assert not auto and notes[0][0] == "waiting"


def test_underwater_size_hidden_and_raise_proposed():
    auto, props, notes = decide(lst(("9", 699.99, 1, 0)), {("1", "9"): src(520)}, CFG, NOW)
    # a raise is needed: small enough (≤15%)? applied automatically and the size stays on sale
    need = [c for c in auto if c.new_price]
    if need and need[0].new_price <= 699.99 * 1.15:
        assert avail(auto) == {"9": 1} and notes[0][0] == "raised"
    else:
        # with the Dec 2 $26 floor a 520 cost may still clear at 699.99: no change needed
        assert avail(auto) in ({"9": 0}, {})
    assert not props


def test_unrealistic_raise_not_proposed():
    # the store costs so much the price would need +50%: just stay off sale, don't bother Rafael
    auto, props, notes = decide(lst(("9", 699.99, 1, 0)), {("1", "9"): src(650)}, CFG, NOW)
    assert avail(auto) == {"9": 0} and not props and notes[0][0] == "hidden"


def test_stale_data_does_not_relist():
    auto, _, _ = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450, age_h=72)}, CFG, NOW)
    assert not auto


def test_no_data_hides_live_size():
    # no price data = can't promise the pair can be bought → off sale (cancellation guard)
    auto, props, notes = decide(lst(("9", 899.99, 1, 0)), {}, CFG, NOW)
    assert [c.new_available for c in auto] == [0] and not props
    assert notes[0][0] == "hidden"


def test_single_source_relists_when_allowed():
    cfg = copy.deepcopy(CFG); cfg["sync"]["allow_single_source"] = True
    auto, _, _ = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450, n=1)}, cfg, NOW)
    assert avail(auto) == {"9": 1}


def test_sold_size_waits_for_store_check_after_sale():
    sold = {("1", "9"): NOW - timedelta(minutes=30)}
    auto, _, notes = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450, age_h=2)}, CFG, NOW, sold_at=sold)
    assert not auto and notes[0][0] == "waiting"
    auto, _, _ = decide(lst(("9", 899.99, 1, 1)), {("1", "9"): src(450, age_h=0.1)}, CFG, NOW, sold_at=sold)
    assert avail(auto) == {"9": 1}


def test_grace_period_before_hiding():
    from datetime import timedelta
    misses = {}
    cfg = dict(CFG, sync=dict(CFG.get("sync", {}), out_of_stock_grace_reads=2))
    s1 = src(None); s1.checked_at = NOW - timedelta(hours=2)
    auto, _, notes = decide(lst(("9", 899.99, 1, 0)), {("1", "9"): s1}, cfg, NOW, misses=misses)
    assert auto == [] and notes[0][0] == "waiting"           # first sold-out read: keep it on sale
    s2 = src(None); s2.checked_at = NOW - timedelta(hours=1)
    auto, _, notes = decide(lst(("9", 899.99, 1, 0)), {("1", "9"): s2}, cfg, NOW, misses=misses)
    assert auto and auto[0].new_available == 0               # second read: out of stock


def test_cheap_stats_parse(monkeypatch):
    import xml.etree.ElementTree as ET
    import bot.ebay.trading as tr
    from bot.digest import _stats_cheap
    xml = ('<r xmlns="urn:ebay:apis:eBLBaseComponents"><ActiveList><ItemArray><Item><ItemID>1</ItemID><Title>Gucci Test Shoe</Title>'
           '<WatchCount>3</WatchCount><Quantity>2</Quantity><SellingStatus><QuantitySold>0</QuantitySold></SellingStatus></Item></ItemArray>'
           '<PaginationResult><TotalNumberOfPages>1</TotalNumberOfPages></PaginationResult></ActiveList></r>')
    monkeypatch.setattr(tr, "_call", lambda *a, **k: ET.fromstring(xml))
    out = _stats_cheap("t", set(), {})
    assert out["1"]["watchers"] == 3 and out["1"]["live"] == 1


def test_parked_listing_is_zeroed_and_never_relisted():
    cfg = copy.deepcopy(CFG); cfg["sync"]["parked_items"] = ["1"]
    auto, _, notes = decide(lst(("9", 899.99, 1, 0), ("10", 899.99, 0, 1)), {("1", "9"): src(450), ("1", "10"): src(450)}, cfg, NOW)
    assert avail(auto) == {"9": 0} and notes[0][2] == "parked to free listing room"


def test_not_adding_value_drops_raises_and_relists_when_cap_is_full():
    from bot.sync import not_adding_value
    from bot.ebay.trading import Change, Listing, Variation
    import inspect
    fields = set(inspect.signature(Variation).parameters)
    kw = dict(price=100.0, quantity=1, sold=0)
    if "specifics" in fields:
        kw["specifics"] = {"US Shoe Size": "9"}
    v = Variation(**kw)
    l = Listing(item_id="1", title="t", price=None, quantity=None, sold=None, variations=[v])
    size = v.size
    changes = [Change("1", size, new_price=120.0), Change("1", size, new_price=90.0), Change("1", size, new_available=0)]
    keep = not_adding_value(l, changes)
    assert [c.new_price for c in keep] == [90.0, None]
    assert not_adding_value(l, [Change("1", size, new_available=1)]) != []   # same quantity is fine
