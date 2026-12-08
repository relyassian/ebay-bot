# eBay plan: complete (Dec 8, 2026). Source of truth for rules: CLAUDE.md. This file = how it all runs.

## A. Goal and hard limits
- Make the most money selling NEW designer goods (shoes first; apparel, bags, belts, ties, wallets too) sourced from stores only AFTER a sale. Qty 1 per size. Never auto-buy. Never tell a store it is resale. Hide the source from buyers (no style codes, store names, source links, packing slips).
- Profit: hard floor $50 net per size; target $100-250. Ads 2% only on items netting >= $200. Cash cap: stop listing if unpaid bought orders exceed $5,000.
- Content filter: banned brands Versace, Chrome Hearts; every product filtered for crosses/Christian imagery, saints, angels, Madonna, Medusa/idol figures, Buddha, LGBTQ/pride, immodest or explicit items; no photos of women modeling.
- eBay limits: $470k listed value (reached; increase refused Dec 6); daily API quota resets 3am ET.

## B. Finding items (discovery)
1. Store feeds read by GitHub Actions (free): Shopify boutiques (Antonioli, Nugnes 1920, Italist, Baseblu), Jomashop GraphQL, StockX/GOAT asks.
2. Browser-only stores (Cettire, END, Farfetch, SSENSE, Mytheresa): Mac collector script, 1 page per 10-15 s; Chrome (Claude) for one-offs. Never evade a store's bot block.
3. More stores, in tiers: easy feeds > readable pages > browser-only. Vet each: established, ships to US with tracking, returns path, independent reviews (docs/store_vetting.md). Candidates: Farfetch, SSENSE, Mytheresa, Net-a-Porter, Luisaviaroma, Yoox, The Outnet, Saks, Neiman Last Call, Bloomingdale's, Century 21, Gilt, Zappos/6pm, Flight Club, Stadium Goods, Foot Locker, Finish Line, Kicks Crew, Level, Flannels, Selfridges, Harvey Nichols, Zalando, Tessabit, Giglio, more Shopify boutiques.
4. Wide sweep (slower): every product, no discount requirement; store price, sizes, color, retail if shown, URL, checked_at -> one tracker file.
5. Free tools: Actions, Mac collector, Chrome, Apify ($5/mo cap, logged), Terapeak. Firecrawl exhausted: last resort.

## C. Matching and sizes
- Single-store items: the store's own page is the match; priced by us if no retail/comps. Color, width, condition must match the page (new with box; new without box only if the store sells it so and the listing says so).
- Sizes: convert to US when sure; otherwise list the store's own size (e.g. EU 43) with a conversion table. Never skip.

## D. Profit and demand
- Net = eBay price x (1 - 13.6% fees - ad rate - 1% buffer) - landed cost. Landed = store price - promo + shipping ($20-30) + tax only where taxable (NJ: no tax on footwear/clothing) + 10% duty if overseas. Cashback never counts.
- Demand: eBay sold prices (Terapeak), watchers, views, sales log. Rank candidates by profit per pair x demand; fill scarce listing room with the best.

## E. Listing
- Draft -> eBay verify -> auto-publish if every size clears the floor, catalog photo exists, style code verified and not already listed; else Telegram for approval. Terms: no returns, free shipping, handling >= 3 days, Best Offer off (single items >= $400 net only). Fuller titles (true keywords only). Photos: eBay catalog first, then store photo (strip metadata), else "needs photos".
- Categories supported: shoes, belts, ties, men's/women's apparel, women's bags and scarves, men's bags and wallets.

## F. Pricing over time
- Start near top of sold range; few comps = at/just above retail. Unsold 7 days: -3% steps, never below 1.5x required profit. 14-day sale badges only with honest discounts. Raises up to 15% auto when a store gets pricier; bigger gaps keep the size off sale.

## G. Monitoring (continuous)
- Priority: live sizes first, oldest rows next, sale-prone stores (END) most often. No age-based hiding: a size comes off only when a check shows sold out or profit < $50. Write only changes. Scripts do the reading; Claude reviews summaries and failures.
- Reader fails 3 runs in a row: disabled and Rafael alerted. Sales/ads/price logs feed a weekly review.

## H. When something sells
- Instant Telegram alert: order #, US + native size, cheapest in-stock store and link, best promo, exact ship-to, eVTN note. Rafael buys.
- Authenticity Guarantee items (sneakers, loafers): ship to NJ address, repack, eBay's free label. Non-AG: direct ship to buyer (plain box, no invoice) per Dec 6 decision. Ship-by date from the sale email; alert 1 day before if not in hand.
- Tracking goes to eBay only when a real number exists (parsed from store emails). Real profit per order in data/profit_actuals.csv.

## I. Reporting and control
- One morning Telegram digest (sales, views/watchers, top 3, "needs you"); sales instantly. Commands: STATUS, PAUSE, RESUME, APPROVE/SKIP. Dashboard sheet, monthly CSV, buyer replies drafted for approval.
- Scheduled tasks: daily listing run 4:13am ET (Sun-Fri, min 18 new), afternoon price/stock monitor 3:41pm ET, 3-hourly source probe, sale-alerts chain.

## J. Improving over time
- Log start vs sold price per model; weekly review of price tests, ad fees, views-to-sales; adjust ranking, ads and stores. Store reliability scored by shipping/returns experience.

## K. Known gaps (as of Dec 8)
1. 36h hide rule still in code. 2. Unmappable sizes still skipped in code. 3. Live listings not yet rescanned with new filter (D&G). 4. END/Farfetch rows stale. 5. Cettire per-size method broken. 6. No eBay sold comps for Antonioli/Nugnes finds. 7. Only 3 sales so far: demand unproven. 8. Listing limit reached. 9. Repo is public (address and sources visible; Rafael chose to keep it).

## Growth targets (Rafael, Dec 8 01:55 ET): raise every week
- Phase 1: 100 stores read automatically + 500 items live. Phase 2: 500 stores + 1,000 items live. Then raise again each week.
- Status Dec 8: 59 feed stores, ~296 live listings. Blockers: eBay $470k listed-value cap (weekly Tuesday 11:17 ET limit request is scheduled), daily API quota (resets 3am ET).
- Weekly routine: discover new store feeds (bot/discover.py + new domain batch), screen (bot/screen.py), Terapeak-check top men's candidates, request limit increase, report counts vs targets.

## New channel idea (Rafael, Dec 8 02:27 ET): eBay Motors car parts store
Not started. Shares the same eBay account and the same $470k listed-value cap, so the limit increase comes first. Needs: parts-compatibility (year/make/model) data, supplier with real stock feed, return policy (eBay Motors expects returns), niche pick. Research before any purchase or listing.

## Parking (Rafael, Dec 8): free listing room without losing listings
`sync.parked_items: [item ids]` in config.yaml sets every size to quantity 0 (listing, watchers and history stay) and blocks relisting. Remove the id to bring it back; the normal sync relists sizes that are sourceable. Nothing is parked yet. Plan: after 14 days, park the zero-view/zero-watcher ones and confirm eBay's listed-value count drops (untested whether eBay excludes quantity-0 listings from the cap).
## Car parts store (Rafael, Dec 8): NEW separate eBay account
Rafael opens it himself (account creation, ID and passwords stay with him). eBay's multiple-accounts policy allows separate accounts per product line but prohibits registering accounts to avoid limits: use it only for car parts, never to hold shoe listings. Linked accounts can share restrictions. Next: find a reliable parts supplier with a stock feed and fitment data.
- Car parts account name idea (Rafael, Dec 8 02:34): "Raf's Auto Parts" (or similar). Check eBay username/store-name availability and that the name does not use a car brand name (trademark) before registering.
- Name decision (Rafael, Dec 8 02:39): "Raf's Auto Parts" (username idea: rafsautoparts).

## Auto parts supplier checklist (Rafael, Dec 8 02:56 ET)
Rafael may bring his own distributor; vet it against this before anything is bought: (1) cheap wholesale cost with real margin after eBay 13.6% + $0.40, ads and shipping; (2) usable product photos with permission to use; (3) ships straight to the customer in plain/unbranded packaging, no invoice with their pricing; (4) handles returns/RMAs with the buyer's return window covered (no held inventory); (5) live stock + price feed or API; (6) fitment data (ACES/PIES) or MPN to fill eBay's catalog; (7) genuine parts only, brand-authorised; (8) reviews read (independent). Apply the luxury rules too: never reveal the source, Quantity/stock sync, profit floor, no cancellations, scan history, weekly limit review.

## Auto parts supplier research (Dec 8 03:00 ET), first pass. Vendor-published info, NOT verified by independent reviews yet
- eBay drop-shipping rule (read Dec 8): allowed only from a wholesale supplier you have an agreement with BEFORE listing; you are the seller on packing slips/invoices; supplier may not reuse eBay order info. This is the compliant route for parts (unlike the luxury buy-after-sale flow).
- Candidates (Spark Shipping / X-Cart / Flxpoint, all vendor marketing): Turn14 (150k SKUs, API, no minimum, next-day, pricier), Keystone (500k SKUs, feeds/API, no minimum, needs sales-tax number + resale certificate), Motor State (300k, EDI/API, 1-2 day), Meyer (250k replacement parts, API), Premier Performance (50k, performance), Sophio (50+ DCs, 800 brands, RMA within 30 days, buyer pays return freight), Parts Unlimited (powersports).
- Returns gap to solve: eBay Motors parts expect a 30-day minimum buyer window with free return label; supplier windows are usually 30 days from invoice, so the buyer's clock outlasts ours. Need a supplier that accepts returns for the buyer's full window, or price the return cost in.
- Aftermarket is fine if labelled "aftermarket/replacement"; counterfeit brand parts are banned by eBay (account block).
- Rafael may bring his own distributor; vet it against the checklist above.
- Dec 8 03:35 ET: parked the 10 highest-value zero-view/zero-watcher listings (about $17k) as a test: `sync.parked_items` in config.yaml. Check next run that eBay's refusals ("exceed the amount you can list") drop; remove ids to bring listings back.
