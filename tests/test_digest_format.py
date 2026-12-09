from datetime import datetime
from bot.digest import format_digest, summarize_needs


def test_digest_is_grouped_and_plain():
    act = [{"kind": "problem", "text": "X (1): eBay refused the change (... It looks like you've reached the amount you can list ..."}] * 5 + [
        {"kind": "problem", "text": "ferragamo-mark-leather-derby-shoes-black: eBay rejected the draft: Error 21919303: The item specific Style is missing. Add"}]
    out = format_digest(datetime(2026, 12, 8, 10), [], 296, 280, 359, 4, ({"a": 3}, {"a": 20}), [], "✅ All systems normal", act, 59)
    assert "📦 eBay · Tue, Dec 8" in out and "296 on eBay · 280 with sizes for sale" in out and "59 stores checked" in out and "SOLD" not in out and "week" in out
    assert "listing limit is full" in out and "5 price/stock changes" in out and "“Style” detail is empty" in out
    assert "21919303" not in out and out.count("\n") < 20


def test_no_needs():
    assert "Nothing needs you" in format_digest(datetime(2026, 12, 8), [], 1, 1, 0, None, None, [], "ok", [], 0)
