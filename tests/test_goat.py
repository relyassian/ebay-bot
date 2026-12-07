from bot.sources import goat

def test_parse_and_offset_apply():
    data = goat.parse_lines("0 9.5@500 10@600\n1 \n")
    assert data[0]["9.5"] == 500 and data[1] == {}
    rows = [
        {"item_id": "1", "size": "10", "cost": "498", "source": "GOAT x", "url": "https://www.goat.com/sneakers/a", "overseas": "false", "in_stock_sources": "1", "checked_at": ""},
        {"item_id": "1", "size": "10.5", "cost": "590", "source": "GOAT x", "url": "https://www.goat.com/sneakers/a", "overseas": "false", "in_stock_sources": "1", "checked_at": ""},
        {"item_id": "1", "size": "11", "cost": "700", "source": "GOAT x", "url": "https://www.goat.com/sneakers/a", "overseas": "false", "in_stock_sources": "1", "checked_at": ""},
    ]
    st, ch = goat.apply(rows, ["a"], data, "2026-12-06T00:00:00Z")
    assert rows[0]["cost"] == "500" and rows[1]["cost"] == "600"
    assert rows[2]["cost"] == "" and rows[2]["in_stock_sources"] == "0"
