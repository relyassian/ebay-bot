from types import SimpleNamespace as NS

from bot import experiments as exp
from bot.ebay.trading import Change


def _listing(prices):
    vs = [NS(size=s, price=p, available=1) for s, p in prices.items()]
    return NS(item_id="1", variations=vs, price=None, quantity=None, sold=None)


def test_target_is_charm_and_ten_percent():
    assert exp.target(500.0, 10) == 559.99      # 550 -> next 9.99 on the ten grid
    assert exp.target(499.99, 10) == 549.99


def test_raises_remember_base_and_skip_touched(monkeypatch):
    cfg = {"experiments": {"price_test": {"pct": 10, "test": ["1"]}}}
    st = {}
    out = exp.raises(cfg, _listing({"9": 499.99, "10": 499.99}), [Change("1", "10", new_price=1.0)], st)
    assert [c.size for c in out] == ["9"] and out[0].new_price == 549.99
    assert st["base"]["1"]["9"] == 499.99
    # second run: price already at target -> no change
    out2 = exp.raises(cfg, _listing({"9": 549.99, "10": 549.99}), [], st)
    assert out2 == []


def test_active_only_for_test_items(tmp_path, monkeypatch):
    monkeypatch.setattr(exp, "STATE", tmp_path / "e.json")
    cfg = {"experiments": {"price_test": {"pct": 10, "days": 14, "test": ["1"], "control": ["2"]}}}
    assert exp.active(cfg, "1") and not exp.active(cfg, "2")


def test_drops_step_twice_and_stop_at_floor():
    cfg = {"experiments": {"price_test": {"down": ["1"]}}}
    st = {}
    out = exp.drops(cfg, _listing({"9": 500.0}), [], st, lambda size, p: round(p * 0.97, 2))
    assert out[0].new_price == 470.45                      # two 3% steps = about -6%
    # floor reached immediately -> no change
    assert exp.drops(cfg, _listing({"9": 500.0}), [], {}, lambda size, p: None) == []
