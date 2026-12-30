from bot.listing import SizeLine, ag_eligible, build_description, strip_ag_claim

C = {"category": "loafer", "brand": "B", "model": "M"}


def line(price):
    return SizeLine("10", "43", price, 0, "", "", 0, "")


def test_claim_only_at_500_and_up():
    assert "Authenticity Guarantee" not in build_description(C, [line(499.99)])
    assert "authenticators" not in build_description(C, [line(349), line(600)])
    assert "Authenticity Guarantee" in build_description(C, [line(500)])
    assert not ag_eligible([])


def test_strip_existing_claim():
    out = strip_ag_claim(build_description(C, [line(900)]))
    assert "uthentic" not in out and "Ships within" in out
