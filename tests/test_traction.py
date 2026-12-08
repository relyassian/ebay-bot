from bot.traction import report

def test_flags_old_unsold_listings():
    s = {"2026-11-01": {"a": {"name": "A", "views_7d": 0, "watchers": 0, "live": 3}, "b": {"name": "B", "views_7d": 5, "watchers": 1, "live": 2}},
         "2026-12-05": {"a": {"name": "A", "views_7d": 1, "watchers": 0, "live": 3}, "b": {"name": "B", "views_7d": 5, "watchers": 1, "live": 2},
                        "c": {"name": "C", "views_7d": 0, "watchers": 0, "live": 1}}}
    r = report("2026-12-05", s, sold_items={"b"})
    assert [x["item_id"] for x in r["30d"]] == ["a"] and r["14d"] == []
