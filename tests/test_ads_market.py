from types import SimpleNamespace as NS

from bot.ads import best_rate
from tests._cfg import load_config
from bot.market import _matches


def _listing(price):
    v = NS(size="10", price=price, available=1)
    return NS(item_id="X1", variations=[v], price=price, quantity=1, sold=0)


def test_best_rate_picks_highest_that_keeps_margin():
    cfg = load_config()
    src = {("X1", "10"): NS(cost=400.0, overseas=False, source="GOAT")}
    # very profitable at $1,000: should take the top step
    assert best_rate(_listing(1000), src, cfg, [0.08, 0.10, 0.12, 0.15]) == 0.15
    # thin margin: no step keeps 1.5x the floor
    assert best_rate(_listing(640), src, cfg, [0.08, 0.10, 0.12, 0.15]) is None


def test_best_rate_needs_a_source():
    cfg = load_config()
    assert best_rate(_listing(1000), {}, cfg, [0.08, 0.15]) is None


def test_market_match():
    p = {"brand": "Gucci", "model": "Ace Sneaker", "style_code": "386750 A38G0 9064"}
    assert _matches("Gucci Men's Ace Sneaker White Leather Size 10", p)
    assert _matches("GUCCI 386750A38G0 9064 trainers", p)
    assert not _matches("Gucci Rhyton Sneaker", p)


def test_match_rejects_other_colorways_and_womens():
    p = {"brand": "Gucci", "model": "Basket", "colorway": "White Demetra Red"}
    assert _matches("Gucci Basket Low White Demetra Red Men's 9", p)
    assert not _matches("Gucci Basket Low Green White Demetra", p)
    assert not _matches("Gucci Basket Women's White Demetra Red", p)


def test_priced_for_market(monkeypatch, tmp_path):
    import bot.newlistings as nl
    monkeypatch.setattr(nl, "MKT_CACHE", tmp_path / "m.json")
    import bot.market as mk
    _real = nl.load_config
    def _cfg():
        c0 = _real()
        c0["pricing"] = dict(c0.get("pricing", {}), match_market=True, list_uncompetitive=False)
        return c0
    monkeypatch.setattr(nl, "load_config", _cfg)
    c = {"brand": "Gucci", "model": "Ace", "category": "sneaker",
         "sizes": [{"us": "9", "cost": 300.0, "price": 900.0, "source": "GOAT"},
                   {"us": "10", "cost": 600.0, "price": 1100.0, "source": "GOAT"}]}
    monkeypatch.setattr(mk, "product_market", lambda p: {"n": 10, "median": 700.0, "cheapest": 500.0})
    out, why = nl.priced_for_market("x", c)
    assert why is None and [s["us"] for s in out["sizes"]] == ["9"] and out["sizes"][0]["price"] == 699.99
    monkeypatch.setattr(mk, "product_market", lambda p: {"n": 1, "median": 300.0, "cheapest": 300.0})
    (tmp_path / "m.json").unlink()
    out, why = nl.priced_for_market("y", c)
    assert why is None and len(out["sizes"]) == 2      # no real competition: keep our prices


def test_market_drops_never_below_floor(monkeypatch):
    from datetime import datetime, timezone
    import bot.market as mk
    from bot.sync import market_drops
    cfg = load_config()
    cfg = dict(cfg, pricing=dict(cfg["pricing"], market_floor_net=75, decay_floor_mult=1.5))   # test the floor mechanism itself, not today's config value
    now = datetime.now(timezone.utc)
    v1 = NS(size="9", price=900.0, available=1)
    v2 = NS(size="10", price=900.0, available=1)
    lst = NS(item_id="X1", variations=[v1, v2], price=None, quantity=None, sold=None)
    src = {("X1", "9"): NS(cost=300.0, overseas=False, source="GOAT", checked_at=now),
           ("X1", "10"): NS(cost=540.0, overseas=False, source="GOAT", checked_at=now)}
    monkeypatch.setattr(mk, "market_for", lambda iid, **kw: {"median": 700.0, "n": 8})
    ch = {c.size: c.new_price for c in market_drops(lst, src, cfg, [], now=now)}
    assert ch["9"] == 699.99                       # matched the market
    assert 700 < ch["10"] < 900                    # as close as the 1.5x floor allows


def test_floor100_items_go_lower(monkeypatch):
    from datetime import datetime, timezone
    import bot.market as mk
    from bot.sync import market_drops
    cfg = load_config()
    cfg = dict(cfg, pricing={k: v for k, v in cfg["pricing"].items() if k != "market_floor_net"})
    now = datetime.now(timezone.utc)
    lst = NS(item_id="X9", variations=[NS(size="10", price=900.0, available=1)], price=None, quantity=None, sold=None)
    src = {("X9", "10"): NS(cost=480.0, overseas=False, source="GOAT", checked_at=now)}
    monkeypatch.setattr(mk, "market_for", lambda iid, **kw: {"median": 500.0, "n": 8})
    normal = market_drops(lst, src, cfg, [], now=now)[0].new_price
    cfg2 = dict(cfg, pricing=dict(cfg["pricing"], floor100_items=["X9"]))
    test = market_drops(lst, src, cfg2, [], now=now)[0].new_price
    assert test < normal


def test_market_floor_net_80_goes_lower_than_default(monkeypatch):
    from datetime import datetime, timezone
    import bot.market as mk
    from bot.sync import market_drops
    cfg = load_config()
    base = dict(cfg, pricing={k: v for k, v in cfg["pricing"].items() if k != "market_floor_net"})
    now = datetime.now(timezone.utc)
    lst = NS(item_id="X8", variations=[NS(size="10", price=900.0, available=1)], price=None, quantity=None, sold=None)
    src = {("X8", "10"): NS(cost=480.0, overseas=False, source="GOAT", checked_at=now)}
    monkeypatch.setattr(mk, "market_for", lambda iid, **kw: {"median": 500.0, "n": 8})
    old = market_drops(lst, src, base, [], now=now)[0].new_price
    new = market_drops(lst, src, dict(base, pricing=dict(base["pricing"], market_floor_net=80)), [], now=now)[0].new_price
    assert new < old
    from bot.profit import net_profit


def test_category_fee_athletic_8_percent_casual_13_6():
    """Nov 24: Athletic Shoes ($150+) pay 8%; Casual Shoes keep 13.6% (real orders: $27.20 on $339.99 vs $132.90 on $974)."""
    from bot.config import load_config
    from bot.profit import net_profit, with_category_fee
    cfg = load_config()
    athletic, casual = "820229263683", "355429385763"          # Ferragamo Lunar (15709) / Gucci Ace (24087)
    assert with_category_fee(cfg, athletic)["profit"]["ebay_fee_rate"] == 0.107
    assert with_category_fee(cfg, casual)["profit"]["ebay_fee_rate"] == cfg["profit"]["ebay_fee_rate"]
    assert net_profit(339.99, 165, with_category_fee(cfg, athletic)) > net_profit(339.99, 165, cfg)


def test_undercut_cheapest_rule(monkeypatch):
    from datetime import datetime, timezone
    import bot.market as mk
    from bot.sync import market_drops
    cfg = load_config()
    cfg = dict(cfg, pricing=dict(cfg["pricing"], undercut_cheapest=20, market_floor_net=26))
    now = datetime.now(timezone.utc)
    lst = NS(item_id="U1", variations=[NS(size="9", price=900.0, available=1), NS(size="10", price=900.0, available=1)],
             price=None, quantity=None, sold=None)
    src = {("U1", "9"): NS(cost=300.0, overseas=False, source="GOAT", checked_at=now),
           ("U1", "10"): NS(cost=560.0, overseas=False, source="GOAT", checked_at=now)}
    monkeypatch.setattr(mk, "market_for", lambda iid, **kw: {"median": 700.0, "cheapest": 650.0, "n": 3})
    ch = {c.size: c.new_price for c in market_drops(lst, src, cfg, [], now=now)}
    assert 620 <= ch["9"] <= 630            # ~$20 under the $650 cheapest
    assert ch["10"] > 630                   # cost 560: held at the $26 net floor, not below it


def test_cheapest_may_be_a_dict(monkeypatch):
    """market.json stores the cheapest comp as a dict; the undercut rule must not crash on it (Dec 4 sync failure)."""
    from datetime import datetime, timezone
    import bot.market as mk
    from bot.sync import market_drops
    cfg = load_config()
    cfg = dict(cfg, pricing=dict(cfg["pricing"], undercut_cheapest=20, market_floor_net=26))
    now = datetime.now(timezone.utc)
    lst = NS(item_id="U2", variations=[NS(size="9", price=900.0, available=1)], price=None, quantity=None, sold=None)
    src = {("U2", "9"): NS(cost=300.0, overseas=False, source="GOAT", checked_at=now)}
    monkeypatch.setattr(mk, "market_for", lambda iid, **kw: {"median": 700.0, "cheapest": {"price": 650.0, "url": "x"}, "n": 3})
    ch = {c.size: c.new_price for c in market_drops(lst, src, cfg, [], now=now)}
    assert 620 <= ch["9"] <= 630
