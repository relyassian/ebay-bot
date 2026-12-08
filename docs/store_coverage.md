# Store coverage tracker (Rafael, Dec 8: "look at every website possible")
Status: FEED = Shopify /products.json or .js works (cheapest, 1 request per 250 items); PAGE = readable in Rafael's Chrome one page at a time;
BLOCKED = bot protection, not bypassed (use affiliate feed or Rafael's own browser at human pace); TODO = not tested yet.
Every read goes to data/scan_history.csv (changes only) even if the item is never listed.

| Store | Status | Tested | Notes |
|---|---|---|---|
| Jomashop | FEED (GraphQL) | daily | main source |
| GOAT, StockX | PAGE (Mac browser) | daily | |
| Nordstrom Rack | PAGE | daily | return policy verified Dec 8: 40 days from order |
| Farfetch | PAGE | Dec 8 | open size dropdown: navigate, wait 4s, click [role=combobox], read [role=option]; prices differ per size; ~6s per page, no block |
| END | FEED | Dec 8 | /en-us/products/<handle>.js gives per-size availability |
| Antonioli, Nugnes1920 | FEED | Dec 7 | collections/<c>/products.json; duty/shipping to verify |
| Baseblu, Coltorti, Tessabit | FEED | Dec 7 | no compare_at on Baseblu |
| Kith, Undefeated, Eleonora Bonucci | FEED | Dec 8 | compare_at present on Undefeated; mostly sportswear (thin margins) |
| Italist | FEED | Dec 8 | skip Vendor::BGW |
| A Ma Maniere, Shoe Palace, Sneaker Politics, Extra Butter, Bodega, Slam Jam, Julian Fashion | FEED | Dec 8 | added to data/feeds.yaml |
| LN-CC | no Shopify feed | Dec 8 | PAGE only |
| Cettire | PAGE, slow | | block triggered by rapid loads Dec 7; 1 page per 10-15s only |
| SSENSE, Mytheresa, Luisaviaroma | BLOCKED | | affiliate feed (Awin/Rakuten/CJ) is the legitimate route: needs Rafael's signup |
| TODO (test feed/page next) | | | A Ma Maniere, Concepts, Extra Butter, Bodega, Slam Jam, Julian Fashion, Giglio, Vitkac, Sugar, Yoox, Century 21, Neiman Last Call, Foot Locker, Flight Club, Stadium Goods, Shoe Palace, Finish Line, Zappos/6pm, Shopbop, Revolve, FWRD, Brownsfashion, Level Shoes, Ounass, Harrods, Selfridges, Net-a-Porter, Mr Porter, Luisaviaroma, Orchard Mile, Gilt, Rue La La, Saks (not Off 5th), Bloomingdale's Outlet, Macy's, Bergdorf |
## Vetting
Read independent reviews (Trustpilot, Reddit) before the first order from any store; a doubtful store is not dismissed, it gets one test order by Rafael. See docs/store_vetting.md.
## eBay sold research (Terapeak, Rafael's Seller Hub, Dec 8)
URL: https://www.ebay.com/sh/research?marketplace=EBAY-US&keywords=<q>&dayRange=90&tabName=SOLD ; read avg sold price, sell-through, total sellers.
Results so far: Fendi Match sneakers avg $276 (mixed, 38 sellers); Fendi Collapse canvas: no sales in 90d; Givenchy Yard Court: no sales in 90d; Margiela Sprinter avg $294 (6 sellers, mostly women's): Antonioli prices ($525-640) do NOT clear the floor on these.

## Feed run Dec 8 (GitHub Actions, public feeds)
- Read OK: Julian Fashion 7,500+, Extra Butter 7,500+, Kith 1,325, Bodega 1,681, Undefeated 538 products (cap raised to 60 pages; size option now read by name). Antonioli returned 0 and Nugnes/Slam Jam returned non-JSON from the datacenter IP: not bypassed, those three go through Rafael's browser/Mac collector.
- Screen (bot/screen.py -> data/feed_candidates.csv): 216 items with >=25% room between the eBay price needed for the floor and the store's compare-at price.
## Terapeak sold checks on feed finds (new condition, last 90 days, Dec 8)
- Rick Owens Scarpe sneakers (Kith $608, need eBay >= ~$830): avg sold $864 ($799-930), 2 sellers, 12.5% sell-through -> marginal pass (~$50-75 net), thin demand.
- Maison Margiela Replica sneakers (Kith $495, need ~$700): avg sold $449 -> FAIL.
- Loewe boots (Kith $600, need ~$820): avg sold $575 -> FAIL.
- Pattern: store "50% off retail" does not mean eBay pays near retail; luxury sneakers/boots sell on eBay at 35-65% of retail. Julian Fashion's compare-at prices look inflated (women's, unverified): do not trust without sold comps.

## Dec 8 discovery run (bot/discover.py, 90 domains)
25 public Shopify feeds readable; 64 not (blocked/non-Shopify), left alone. Added to data/feeds.yaml: packershoes, notre, feature, apb, dtlr, sneakersnstuff, oneblockdown, overkill, asphaltgold, stadiumgoods, doverstreet, baseblu, thedoublef, eleonorabonucci, rubaiyat, nakedcph, patta, nrml, blendsus, lapstone, rickowens-eu. Skipped: pinkcherry, universalstore, unionlosangeles (not relevant). Full list: data/discovered_feeds.csv.

## Dec 8 discovery batch 2 (243 domains)
44 readable, 198 not. Added 26 more feeds (skipped: brand's own sites, pre-owned resale sites like Fashionphile/Luxury Promise since new items only). Total feed stores now in data/feeds.yaml. Path past 100: affiliate feeds (Awin/Rakuten/CJ/Impact) need Rafael's signup; Mac collector for blocked stores; weekly eBay limit-increase request (Tuesdays 11:17 ET).
