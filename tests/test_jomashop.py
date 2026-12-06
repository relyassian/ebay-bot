import json
from pathlib import Path

from bot.sources.jomashop import parse, refresh_rows

FIX = json.loads((Path(__file__).parent / "fixtures" / "jomashop_productdetail.json").read_text())


def test_parse_sizes():
    s = parse(FIX)
    assert s["6"] == {"in_stock": True, "price": 199.95}
    assert s["7"]["price"] == 205.95
    assert s["9.5"]["in_stock"] is False and s["9.5"]["price"] is None
    assert s["11"]["in_stock"] is False  # label had a trailing space


def test_refresh_only_matching_rows():
    rows = [
        {"item_id": "1", "size": "6", "cost": "250", "source": "Jomashop old", "url": "https://www.jomashop.com/burberry-terrace-leather-low-top-sneakers-8099414.html", "in_stock_sources": "1", "checked_at": "x", "overseas": "false"},
        {"item_id": "1", "size": "9.5", "cost": "250", "source": "Jomashop old", "url": "https://www.jomashop.com/burberry-terrace-leather-low-top-sneakers-8099414.html", "in_stock_sources": "1", "checked_at": "x", "overseas": "false"},
        {"item_id": "2", "size": "6", "cost": "99", "source": "GOAT", "url": "https://goat.com/x", "in_stock_sources": "1", "checked_at": "x", "overseas": "false"},
    ]
    n = refresh_rows(rows, "burberry-terrace-leather-low-top-sneakers-8099414", parse(FIX), "2026-12-06T20:00:00Z")
    assert n == 2 and rows[0]["cost"] == "199.95" and rows[1]["cost"] == "" and rows[1]["in_stock_sources"] == "0"
    assert rows[2]["cost"] == "99"


def test_compact_and_apply_instock():
    from bot.sources.jomashop import apply_instock, parse_compact
    keys = ["a-1", "b-2", "c-3"]
    res = parse_compact("0 6@199.95 7@205.95/10 ; 1 /5 ; 2 8_EEE@253.95 8.5@171.95/8", keys)
    assert res["a-1"] == {"6": 199.95, "7": 205.95} and res["b-2"] == {} and "?width" in res["c-3"]
    rows = [{"item_id": "1", "size": s, "cost": "250", "source": "Jomashop old", "url": "https://www.jomashop.com/a-1.html", "in_stock_sources": "1", "checked_at": "x"} for s in ("6", "8")]
    assert apply_instock(rows, "a-1", res["a-1"], "2026-12-06T22:00:00Z") == 1
    assert rows[0]["cost"] == "250" and rows[0]["checked_at"] == "2026-12-06T22:00:00Z"  # price never changed
    assert rows[1]["cost"] == "" and rows[1]["in_stock_sources"] == "0"
    assert apply_instock(rows, "c-3", res["c-3"], "x") == 0
