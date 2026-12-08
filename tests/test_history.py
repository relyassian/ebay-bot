import csv
from bot.history import record

def _w(p, rows):
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, ["item_id","size","cost","source","url","overseas","in_stock_sources","checked_at"])
        w.writeheader(); w.writerows(rows)

def test_records_only_changes(tmp_path):
    s, h, l = tmp_path/"s.csv", tmp_path/"h.csv", tmp_path/"l.json"
    base = dict(item_id="1", size="10", cost="100", source="GOAT", url="", overseas="false", in_stock_sources="1", checked_at="t")
    _w(s, [base]); assert record(s, h, l, "n1") == 1
    assert record(s, h, l, "n2") == 0                      # unchanged -> nothing
    _w(s, [{**base, "cost": "120"}]); assert record(s, h, l, "n3") == 1
    rows = list(csv.DictReader(h.open()))
    assert [r["change"] for r in rows] == ["new", "up"]
