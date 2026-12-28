from bot.feeds import parse, save

P = [{"handle": "a", "vendor": "V", "title": "T", "product_type": "Shoes",
      "variants": [{"price": "100.00", "compare_at_price": "200.00", "available": True, "option1": "42"},
                   {"price": "100.00", "compare_at_price": "200.00", "available": False, "option1": "43"}]}]

def test_parse_discount_and_sizes():
    r = parse(P, "https://x.com", "t")[0]
    assert r["discount"] == "0.50" and r["sizes_in_stock"] == "42" and r["sizes_total"] == 2

def test_save_records_changes(tmp_path):
    rows = parse(P, "https://x.com", "t")
    assert save("x", rows, tmp_path) == 1          # new
    assert save("x", rows, tmp_path) == 0          # unchanged
    for v in P[0]["variants"]: v["price"] = "120.00"
    assert save("x", parse(P, "https://x.com", "t2"), tmp_path) == 1   # price up

def test_history_is_one_file_per_day_and_old_file_untouched(tmp_path, monkeypatch):
    from bot import digest
    old = tmp_path / "data" / "feed_history.csv"; old.parent.mkdir(parents=True)
    old.write_text("checked_at,store,handle\n2026-12-01T00:00:00Z,x,a\n")
    before = old.read_bytes()
    monkeypatch.setattr(digest, "ROOT", tmp_path)
    assert digest._feed_history() == old                      # before the first daily file
    save("x", parse(P, "https://x.com", "2026-12-28T23:59:00Z"), tmp_path)
    save("y", parse(P, "https://x.com", "2026-12-29T00:01:00Z"), tmp_path)
    d = tmp_path / "data" / "feed_history"
    assert sorted(f.name for f in d.iterdir()) == ["2026-12-28.csv", "2026-12-29.csv"]
    assert all(f.read_text().startswith("checked_at,store,handle,change") for f in d.iterdir())
    assert digest._feed_history().name == "2026-12-29.csv" and old.read_bytes() == before

def test_store_file_has_no_timestamp_and_times_are_recorded_once(tmp_path):
    save("x", parse(P, "https://x.com", "2026-12-28T06:00:00Z"), tmp_path)
    f = tmp_path / "data" / "store_scans" / "x.csv"
    first = f.read_bytes()
    save("x", parse(P, "https://x.com", "2026-12-28T12:00:00Z"), tmp_path)
    assert f.read_bytes() == first and b"checked_at" not in first     # unchanged store = unchanged file
    save("y", parse(P, "https://x.com", "2026-12-28T12:01:00Z"), tmp_path)
    assert (tmp_path / "data" / "scan_times.csv").read_text().split() == ["store,checked_at", "x,2026-12-28T12:00:00Z", "y,2026-12-28T12:01:00Z"]
