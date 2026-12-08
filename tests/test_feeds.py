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
