import csv, yaml
from bot.screen import fx_rates, shipping, screen
from bot.config import load_config

XML = "<Cube currency='USD' rate='1.0700'/><Cube currency='GBP' rate='0.8560'/>"

def test_rates():
    r = fx_rates(XML)
    assert r["EUR"] == 1.07 and round(r["GBP"], 2) == 1.25 and round(r["SAR"], 4) == 0.2667
    assert fx_rates("garbage") == {"USD": 1.0}

def test_shipping_rules():
    us = {"currency": "USD", "duty": "domestic", "ship_usd": 10, "free_at": 300}
    assert shipping(us, 100) == (10.0, "") and shipping(us, 301) == (0.0, "")
    assert shipping({"currency": "EUR", "duty": "included", "ship_usd": 30}, 500)[0] is None   # not the US price
    assert shipping({"currency": "USD"}, 500)[0] is None                                        # duty unknown
    assert shipping({"currency": "USD", "duty": "domestic"}, 500)[0] is None                    # fee unknown
    only = {"currency": "USD", "duty": "domestic", "ship_usd": 0, "only_above": 175}
    assert shipping(only, 200) == (0.0, "") and shipping(only, 100)[0] is None

def test_only_verified_items_reach_the_buy_list(tmp_path):
    d = tmp_path / "data" / "store_scans"; d.mkdir(parents=True)
    for name in ("good", "euro", "missing"):
        (d / f"{name}.csv").write_text("handle,vendor,title,type,price,compare_at,discount,sizes_in_stock,sizes_total,url\n"
                                       "a,V,Leather sneaker,Shoes,200.00,900.00,0.78,42,1,u\n")
    (tmp_path / "data" / "store_costs.yaml").write_text(yaml.safe_dump({"stores": {
        "good": {"currency": "USD", "duty": "domestic", "ship_usd": 10}, "euro": {"currency": "EUR"}}}))
    ok, un = screen(cfg=load_config(), root=tmp_path, rates=fx_rates(XML))
    assert [x["store"] for x in ok] == ["good"] and ok[0]["ship"] == 10.0
    assert [x["store"] for x in un] == ["euro"] and un[0]["price"] == 214.0      # "missing" has no known currency: skipped

def test_excluded_brands_never_show(tmp_path):
    d = tmp_path / "data" / "store_scans"; d.mkdir(parents=True)
    (d / "good.csv").write_text("handle,vendor,title,type,price,compare_at,discount,sizes_in_stock,sizes_total,url\n"
                                "a,Versace,Leather sneaker,Shoes,200.00,900.00,0.78,42,1,u\n")
    (tmp_path / "data" / "store_costs.yaml").write_text(yaml.safe_dump({"stores": {"good": {"currency": "USD", "duty": "domestic", "ship_usd": 10}}}))
    assert screen(cfg=load_config(), root=tmp_path, rates=fx_rates(XML)) == ([], [])

def test_sales_tax_and_outbound_postage_are_counted(tmp_path):
    d = tmp_path / "data" / "store_scans"; d.mkdir(parents=True)
    (d / "good.csv").write_text("handle,vendor,title,type,price,compare_at,discount,sizes_in_stock,sizes_total,url\n"
                                "a,V,Leather sneaker,Shoes,200.00,900.00,0.78,42,1,u\n")
    (tmp_path / "data" / "store_costs.yaml").write_text(yaml.safe_dump({"stores": {"good": {"currency": "USD", "duty": "domestic", "ship_usd": 10}}}))
    cfg = {**load_config(), "screen": {"sales_tax_rate": 0.1, "outbound_label": 5}}
    ok, _ = screen(cfg=cfg, root=tmp_path, rates=fx_rates(XML))
    assert ok[0]["landed"] == 236.0          # (200 + 10) * 1.1 + 5
