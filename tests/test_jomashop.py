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
