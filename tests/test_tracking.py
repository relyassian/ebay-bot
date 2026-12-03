from bot.tracking import check_format, size_matches, validate
from bot.ebay.trading import Sale

def sale(**k):
    d = dict(order_id="O1", item_id="I1", title="t", size="US 10.5 (Gucci 10 / UK 10 / EU 44)", price=1.0,
             buyer_city="", ship_to=[], created="")
    d.update(k); return Sale(**d)

def req(**k):
    d = dict(order_id="O1", item_id="I1", size="10.5", carrier="UPS", tracking="1Z999AA10123456784")
    d.update(k); return d

def test_formats():
    assert check_format("UPS", "1Z999AA10123456784") is None
    assert check_format("UPS", "12345") is not None
    assert check_format("FedEx", "123456789012") is None
    assert check_format("USPS", "9400111899223197428490") is None
    assert check_format("Bogus", "1") is not None

def test_size():
    assert size_matches("US 10.5 (Gucci 10 / UK 10 / EU 44)", "10.5")
    assert not size_matches("US 10 (x)", "10.5")

def test_validate():
    assert validate(req(), [sale()])[0] is None
    assert validate(req(order_id="X"), [sale()])[0]
    assert validate(req(size="9"), [sale()])[0]
    assert validate(req(), [sale(), sale()])[0]                      # two matching lines: refuse
    assert validate(req(), [sale(tracking="1Z999AA10123456784")])[0] == "ALREADY_DONE"
    assert "different" in validate(req(), [sale(tracking="1Z999AA10123456799")])[0]
