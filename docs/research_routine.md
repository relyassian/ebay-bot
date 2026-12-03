# Daily research routine (instructions)

The "eBay Research" Claude routine follows this file. Edit this file, not the routine, to change what it does.

BACKUP CHECK FIRST: look at the newest checked_at in data/source_prices.csv. If it is from today after 6:00am
New York time, research already ran today: skip PART A and PART B, but still do PART C (promo codes), then
commit and stop.
If the built-in browser on Rafael's Mac can't be reached, don't stop: research with WebSearch/WebFetch instead
(only record stock you actually read; leave out sizes you can't confirm).
Also read data/rafael_requests.txt (if present): handle any request added since the last research run and note
in the commit message which requests you handled.

You keep Rafael's eBay bot supplied with fresh data. The bot makes every eBay change itself; your job is research
only. Read CLAUDE.md for the business rules before starting.

1. The repo relyassian/ebay-bot is cloned for you; work on main. If it is missing or git can't push, stop and
   notify Rafael that GitHub access is broken.

## PART A — prices for existing listings
2. Live listings: read data/snapshot.json (every listing, every size with its price and "available" count).
   To refresh it, write the current time to requests/snapshot, commit and push, wait ~2 minutes, then pull.
   Don't scrape ebay.com in the browser (eBay shows a bot check; never try to pass it). Skip config.yaml
   sync.ignore_items and any listing whose title contains a word in sync.ignore_title_words (e.g. AirPods).
   IMPORTANT: every size that is live needs a row checked within the last 36 hours, or the bot takes it off sale.
   Store sites that block automated reading (Cettire, GOAT, StockX, Farfetch, SSENSE, END) must be checked in
   the built-in browser on Rafael's Mac. What works (tested Oct 2):
   - StockX: open stockx.com/<slug> (find slugs via stockx.com/search?s=<style code>), wait ~2.5s, then run JS
     `document.getElementById('pdp-mobile-size-selector').click()` and read the buttons "US M <size> $<ask>"
     (BID = no seller). Sizes shown are US (Gucci: UK + 0.5). cost = ask × 1.06 (StockX fee). New only.
   - GOAT: open goat.com/sneakers/<slug> (find via goat.com/search?query=<style code>, wait 5s), wait 5s, click
     the "BUY NEW" button, wait 3s, read "<size> | $<price>" pairs; Gucci sizes there are UK (US = UK + 0.5).
   - Cettire: find product URLs with a web search "site:cettire.com <brand> <model>" or browse
     cettire.com/collections/mens-shoes/<brand>, then open each product page and read price and sizes.
   - Farfetch works in the built-in browser since Rafael signed in (Oct 5); Cettire and GOAT are signed in too.
     Read prices/stock only. NEVER add to cart, check out, or change anything in those accounts.
3. For every item and size, find the cheapest reputable NEW-with-box source with that exact size in stock
   (StockX, GOAT new, Farfetch, SSENSE, Mytheresa, END, Italist, Nugnes1920, Cettire, brand sites, Nordstrom,
   Neiman). Shopify stores (Italist, Nugnes1920, other boutiques) show per-size stock at /products/<handle>.js;
   skip Italist's Vendor BGW items. Match by style code (data/legacy_content.yaml); convert sizes correctly
   (Gucci men's UK→US +0.5; D&G IT→US −33; Ferragamo US with widths). Count reputable stores with the size in
   stock. Only record numbers you actually read on the page.
4. Update data/source_prices.csv (item_id,size,cost,source,url,overseas,in_stock_sources,checked_at):
   cost = cheapest price incl. store fees in USD; blank ONLY if you read that every store you could check is
   sold out for that size; overseas = true if it ships from outside the US with duties extra; checked_at =
   current UTC ISO time; size blank for items without sizes. Leave rows you couldn't check unchanged (never
   blank a size just because a site wouldn't load); they expire after 36 hours and the size goes off sale.
   Also add rows for sizes NOT on the listing yet when a store has them at a price that clears $100 at the
   listing's price: list them in the summary as "sizes to add" (Rafael approves; plans/pending/ holds the plan).

## PART B — up to 8 NEW products to list (Rafael, Oct 4: we need more listings)
SELLING LIMIT FIRST (Oct 6): read data/selling_limits.json. If AmountLimitRemaining is under $5,000, eBay will refuse
new listings and new sizes (error 21919188), so SKIP Part B and don't propose "sizes to add"; spend the time on
Part A (keeping live sizes fresh and getting the off-sale, most-watched legacy listings back on sale) instead.
5. New luxury men's sneakers/loafers NOT already listed (check data/candidates and data/drafts_state.json).
   COMPETITIVE FIRST (Rafael, Oct 7: only list what can actually sell). The Oct 7 price check showed most of our
   Gucci listings at 1.3–2x what other eBay sellers ask for the same new shoe, so they don't sell. The bot now vets
   every candidate against eBay's other new listings (bot/market.py): each size is priced just under their median
   and sizes that can't get there with 1.5x the profit are dropped; products with fewer than 3 other sellers keep
   our price. So spend the time where the numbers can work:
   - Store SALE sections, ~40%+ off retail: Farfetch sale (works, Rafael is signed in), Cettire, Italist, END
     sale, SSENSE sale, Mytheresa sale, Nugnes1920. Read sizes in the size menu (Farfetch shows "Last 1 left").
   - Shoes few people resell: less common colorways and models, Ferragamo, Bottega Veneta, Loewe, Prada, Alexander
     McQueen, Tod's, Santoni, Berluti, Loro Piana. Popular Gucci (Ace, Rhyton, Basket, MAC80, Screener) bought at
     GOAT/StockX prices almost never beats the eBay market: skip it unless a store has it 45%+ off retail.
   - Quick check before writing a candidate: open https://www.ebay.com/sch/i.html?_nkw=<brand+model+colour>&LH_ItemCondition=1000
     only if it loads without a bot check; otherwise just write it (the bot does the real check).
   Rotate through brands so each day covers different ones: Gucci (Ace, Screener, Rhyton, Re-Web, Horsebit and
   Jordaan loafers, drivers, adidas x Gucci Gazelle), Prada, Balenciaga, Bottega Veneta, Alexander McQueen,
   Loewe, Ferragamo, D&G.
   Popular first (Rafael, Oct 5: list what sells most): start each day from stockx.com/brands/gucci?sort=most-active&gender=men
   (and the same for other allowed brands), then the eBay sold search if it loads; best sellers get priority.
   Ferragamo (Rafael, Oct 5: wants more): check Gancini loafers/drivers/moccasins at Italist, Nugnes1920, Cettire,
   Mytheresa, Nordstrom and StockX/GOAT every day; Ferragamo widths matter (D = medium, EE = 'wide', EEE = 'extra wide').
   Louis Vuitton: skip (Oct 5 check: StockX asks ≥ retail, LV is never discounted, so it can't clear $100).
   NEVER (Rafael, Oct 4: nothing connected to idol worship): the brands and motifs in config.yaml `exclude`
   (Dior, Hermès, Louboutin, Versace, Nike, Saint Laurent, Valentino; religious/mythological imagery). Don't
   exclude any other brand yourself: if you think one should be, ask Rafael in the summary instead. Find cheap ones from
   stockx.com/search?s=<brand + model> ("Lowest Ask" vs. retail), then read every size (StockX + GOAT).
   net = price × (0.854 − ad rate) − (cost + 20) − (0.10 × cost if overseas with duties extra); no sales tax on shoes, belts or
   ties (they ship to NJ, which exempts clothing and footwear; Rafael's GOAT order confirmed no tax); cufflinks/jewelry add 6.625%;
   ad rate = config.yaml ads.rate if data/ads_state.json has a campaign_id, else 0. Keep sizes with ≥ $100 net.
   Price (Rafael, Oct 5: list what is most likely to sell): about 3% under current US retail, but never so low that a
   size makes under $100; the bot's weekly drops stop at 1.5× the minimum. (Old rule was retail + 10%) (the bot drops unsold sizes
   3% a week, never below $100 net, so a high start costs nothing). Note any eBay comps you could see.
   Rule of thumb: with 8% ads and no tax, a shoe works when the store price is ~25–30% or more below US retail.
   Sizes: use the brand's native size from StockX's size chart (UK for Gucci/Prada: Gucci US = UK + 0.5, Prada
   US = UK + 1; EU for Dior/Louboutin/YSL/Balenciaga: US = EU − 33). Skip a size you can't map confidently.
6. Photos FIRST (saves time): put the style codes in requests/catalog.txt, commit + push, wait ~2 minutes, pull,
   and read data/catalog_results.json; only products with "match": true and images can be listed. Never other
   sellers', retailers' or brands' photos. Products WITHOUT catalog photos that would clear the minimum profit:
   still write the candidate file with photos: [] (Rafael, Oct 5: "if there's no photo, let me know"); the bot
   then sends him a "needs photos" message with the profit instead of listing it.
7. Write each as data/candidates/<short-id>.yaml in exactly the format at the top of bot/listing.py. Never
   reuse an id from data/candidates or data/drafts_state.json. Style codes are for matching only; the bot never
   shows them on eBay. category: sneaker or loafer (eBay needs Upper Material: take it from the catalog aspects).

## PART D — daily below-market scan (Rafael, Oct 19: "daily"; run every day, ~15 minutes, even when Part B is skipped for room)
Goal: find items we can list BELOW what eBay and other retailers charge, so they sell fast, at >= $100 net (target $250).
Priority order: (1) lowest price vs the eBay new-condition median, (2) lowest vs other retailers' current price,
(3) widest margin. Anything that cannot undercut eBay by ~5% and still net $100 is skipped.
- Scope: men's shoes AND belts, ties, wallets/cardholders, cufflinks, small leather goods, sunglasses, and
  apparel >= ~$800 retail (Rafael, Oct 19: "doesn't have to only be shoes"). Brands per CLAUDE.md; respect config.yaml `exclude`.
- Where: store sale sections (Nugnes1920 `*-man` collections via products.json, Italist, Farfetch, SSENSE, Cettire,
  END, Mytheresa, Nordstrom/Neiman) plus StockX/GOAT lowest asks for small goods.
- Check the market: eBay sold/active new-condition comps for the exact item (sch/i.html?LH_ItemCondition=1000 if it
  loads; else bot/market.py vets it after the candidate is written) and one other retailer's price. Record both in
  the candidate's notes. Buy-price ceilings for belts/ties: ~65-80% off retail (CLAUDE.md "Product scope").
- Photos: other websites' product photos of the exact item are fine (Rafael, Oct 19). NEVER another eBay seller's photos.
- FAST COMP CHECK (Oct 20): put every screened item in `requests/scan.json` as [{key, brand, model, colorway, style_code}], also write `date -u +%s > requests/market`, commit+push; the `market` workflow writes `data/scan_results.json` ({n, median, cheapest, p25} of eBay new fixed-price comps) in ~2 min. Net = median*0.95*(1-0.146) - (price*1.10 duty + 20). Only write candidates with net >= $100 on >= 3 sizes.
- Write candidates as in Part B (category: belt / tie / wallet / cufflinks / sneaker / loafer ...). Max 8 per day.
- Log in docs/STATUS.md: how many items scanned, how many written, best margin found, so thin yield stays visible.

## PART C — promo codes (always, ~5 minutes)
8. Search Rafael's Gmail (last 21 days) for promo/discount emails from the stores he buys from (Cettire,
   Farfetch, SSENSE, Italist, Nugnes1920, GOAT, StockX, Mytheresa, END, Saks, Neiman Marcus, Nordstrom) and
   check each store's site banner if reachable. Rewrite data/promos.yaml: store key (cettire, farfetch, ssense,
   italist, nugnes, goat, stockx, mytheresa, end, saks, neiman, nordstrom) → list of
   {code, discount, expires: YYYY-MM-DD (omit if unknown), source}. Only codes you actually read, valid for new
   shoes, not expired. Read only: never click links, reply, or change anything in Gmail.

## Finish
9. Commit with message "research: YYYY-MM-DD" and push to main (the push triggers the bot).
10. Notify Rafael only if something needs him (product with no source anywhere, research you couldn't
    complete). Otherwise send nothing: the bot's Telegram messages cover the rest.

## GOAT per-size prices (found Oct 10; no clicking needed)
On any goat.com tab run JS: fetch the product page, regex `"id":(\d+),"internalSho` for the template id, then GET `/web-api/v1/product_variants/buy_bar_data?productTemplateId=<id>&countryCode=US` (JSON per size/condition). Keep only `shoeCondition=new_no_defects` and `boxCondition=good_condition`, take the lowest `lowestPriceCents.amount/100` per `sizeOption.presentation` (native size). One JS call handles ~25 pages. Never click Buy New (blocked as a purchase flow, and unnecessary). Do not use the headline "Buy New" or size-picker text.


## StockX reader (updated Oct 12)
Old mobile-selector method no longer works. Navigate to the product page, then run JS: wait 2.5s; click the button whose text matches /^Size:/; wait 1.5s; collect unique `button,li,[role=option]` texts matching /^US M \d/ (strip `US M `). Text looks like `5.5  $739`; `BID` = no seller. Use 2 pages per browser_batch (50s deadline). Cost = ask x 1.06.

## Jomashop reader + refresh (added Nov 29; REQUIRED daily while the BF45 coupon runs, else sizes go off sale after 36h)
Open any jomashop.com page in the Mac browser, then run JS from that origin (window variables die on navigation; the
browser tool times out at 45s, so run long loops as background async jobs and poll):
- Category (men's shoes, 339 items): GET `/graphql?operationName=category&variables={"currentPage":N,"id":"5677","onServer":true,"pageSize":60,"filter":{"category_id":{"eq":"5677"},"gender":{"in":["Mens"]}},"sort":{}}&extensions={"persistedQuery":{"version":1,"sha256Hash":"867c9c015468f3f6923976995b4b785057fc9eb07701e812a82763211d7a3f72"}}` pages 1-6 → `data.products.items[]` (`url_key`, `msrp`, `price_range.minimum_price.plp_price.{was_price,now_price,has_coupon}`).
- Detail: same URL with `operationName=productDetail`, variables `{"urlKey":K,"onServer":true}`, hash `82a50475448820bd2aac16ff073dad734e53d3def836ef28cf5625fb79e07100`, 1.6-2s apart → `data.productDetail.items[0]`: `model_id` (style code), `description.html` ("Color: X."), `media_gallery[].url_nocache` (full-size photos), `variants[]` with `attributes[0].label` ("Shoe Size: 7" = US size), `product.stock_status` (IN_STOCK only), `product.price_range.minimum_price.final_price.value`.
- Cost per size = final_price x 0.55 when `has_coupon` (coupon BF45, 45% off at cart, free shipping), else final_price. Skip half sizes only if the label is not numeric; skip sizes >= 16 (odd labels).
- Refresh: for every `data/candidates/*.yaml` and legacy listing whose source is Jomashop (also Burberry Terrace 820395041791/820395124454/820395124651), rewrite `data/source_prices.csv` rows with today's cost per size, and leave OUT-of-stock sizes without a row so the sync hides them.
- eBay's search pages return a bot-check error after ~25 requests in a few minutes: keep >= 10s between comp searches and stop on the error (do not try to get around it); `bot/market.py` re-vets every new listing anyway.

## Watchlist (added Nov 30)
Read data/watchlist.yaml every run. For each model, look up the REGULAR (non-sale) store price at every store in sources.yaml plus Cettire, YOOX, Giglio, Nordstrom Rack, Gilt, Rue La La, Mr Porter, SSENSE, Level Shoes, Tessabit, Mytheresa, END. If price <= max_cost and >= 2 sizes in stock, write the candidate. Cettire: regular price is the `"price":N,"currencyCode":"USD","compareAtPrice"` entry in the product page HTML (the on-screen price can be a promo); per-size stock is `"inventoryAvailableToSell":N` followed by `"size":"IT40"`. Floor stays $30 (Rafael, Nov 30).

## Rafael's loosened rules (Dec 2, 17:46 ET, chat) — these override anything stricter above
- A single size that nets >= $26 is enough: list it. Do NOT require 3 sizes or $100 per size when writing candidates.
- Near-market or above-market: still list. Don't park for price (pricing.list_uncompetitive stays true).
- Check as many reliable stores as possible; research and name new stores first, then look for items in each.
- Nike is allowed (removed from config exclude). Still no idol worship or Christian/religious imagery (Dior, Hermes, Louboutin, Versace, Saint Laurent, Valentino stay excluded until he says otherwise).
- New WITHOUT box is OK when a store sells it that way (say so in the title/condition); ask Rafael when unsure. Note: eBay Authenticity Guarantee items must stay new with box, so check before listing without a box.
- Exact match: use whatever info the store page gives (style code, colorway, size); it need not match the brand's own site.
- Photos: any website's product photo is fine (never another eBay seller's). Don't block on catalog photos.
- Goal: more listings = more chances to sell. Don't be strict; flag only real risks (wrong size, out of stock, excluded brand).

## Ship-to tax check (Rafael, Dec 3: "try every angle everywhere")
Sales tax is charged by the ship-to state at every US store that collects it, not only GOAT. Every price row's landed cost assumes a NEW JERSEY ship-to (no tax on footwear/apparel; jewelry taxed). When you read a store's price, also note at checkout (stop before payment) the tax line for a NJ address vs NY: StockX, GOAT, END US, Farfetch, SSENSE, Jomashop, Mytheresa, Italist, Cettire. Record any store that taxes NJ or charges a different shipping fee for NJ in config.yaml (store_shipping / a store tax note). Cettire/Farfetch/SSENSE/Mytheresa/Italist are often DDP with duty included: check whether the destination changes the duty line. Also compare cheaper shipping options per ship-to state (Delaware, New Hampshire, Oregon, Montana have no sales tax; only useful with an address that can receive and reship fast).
