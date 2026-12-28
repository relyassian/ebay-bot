# Luxury Footwear Arbitrage Bot — Project Brief

## Goal
**Make as much money as possible** reselling new luxury shoes on eBay without ever cancelling an order. The bot finds items priced low at reputable stores, lists them on eBay at the highest price that still sells, keeps every size's price and stock in sync with the stores, and alerts Rafael when there's money to be made or something sells. Rafael's only routine manual step is buying the pair after a sale.

## Hard rules (never violate)
1. **Profit floor $100 net per item; target $250.** Tier A ≥ $250 (top-priority alert), Tier B $100–249, under $100 = don't list.
2. **Net profit** = eBay price × (1 − 0.136 fees − promoted rate − 0.01 buffer) − landed cost − reship cost.
   **Landed cost** = source price − promo + shipping (default $20) + NJ sales tax 6.625% only on taxable items (items ship to eBay's NJ authenticator; NJ exempts clothing and footwear, so shoes, belts and ties pay no tax; jewelry like cufflinks does; confirmed by Rafael's GOAT order, Oct 4) + 10% duty if shipped from overseas. Cashback never counts until proven paid. All numbers live in `config.yaml`.
3. **Never cause a cancellation.** A size is live only if a store has it in stock at a price that clears the floor. Rafael (Oct 1) chose to allow a single store (`sync.allow_single_source: true`) and accepts that risk; stock is still re-checked daily and sizes with no store are hidden. Out-of-stock cancellations were Rafael's biggest past problem.
4. **New items only**: new with box. No used, worn, B-grade, sample, or damaged box.
5. **Quantity 1 per size, always.** When a size sells, relist it at 1 only if it's still sourceable at a profit.
6. **Accuracy**: size, width, colorway, style code, and condition must match the source exactly. Identify products by **style code**, never by name, but **never show the style code on eBay** (title, description or item specifics; Rafael, Oct 1: makes price comparison harder). Codes live only in the bot's data files. Only fill item specifics that are verifiably true.
7. **Listing terms**: no returns, free shipping, handling ≥ 3 business days (longer for slow stores), Best Offer OFF by default (Rafael, Sept 30). eBay doesn't allow Best Offer on multi-size listings, so shoes never have it. Single items (cufflinks, ties, one-size) get it only when net at the list price ≥ `listing.best_offer_min_net` ($400): auto-accept at the price that nets ≥ $250, auto-decline below the price that nets $100, anything in between → ask Rafael.
8. **Photos**: eBay catalog photos first. If none, use the store/marketplace product photo of the exact style code (GOAT/StockX, white background; Rafael, Oct 11 overrode catalog-only after being told the takedown risk). Never another eBay seller's photos. No photo from either → "needs photos" alert, don't auto-list.
9. **"Discontinued"** in a title only when verified (brand no longer sells it and no retail stock). Save the evidence.
10. **Never auto-buy.** The bot sends buy links; Rafael buys.
11. **Dry-run by default.** Nothing writes to eBay unless `dry_run: false` and `--live` is passed. Log every decision.
12. **Approvals**: Rafael (Oct 5): new listings no longer need his OK when every size clears the floor, the product has an eBay catalog photo and a verified style code, and that style code isn't already listed (`listing.auto_publish`, `bot/newlistings.auto_ok`); he gets a Telegram note for each. Price changes don't need his OK either (Oct 5): raises up to `sync.auto_raise_pct` (15%) are applied automatically when a store gets pricier; bigger gaps keep the size off sale; drops (still ≥ floor) and quantity changes are automatic.
13. **No idol worship (Rafael, Oct 4)**: never list brands or products connected to idol worship: confirmed Oct 4: Dior, Hermès, Christian Louboutin, Versace, Nike, Saint Laurent, Valentino, and religious/mythological imagery (Medusa, Buddha, crosses, angels, saints). Ask Rafael before adding any other brand. The list lives in `config.yaml` → `exclude`; `bot/listing.py` blocks matching drafts.
14. **Cash cap**: stop listing new items when money spent on bought-but-unpaid orders exceeds $5,000.

## Sizing
- Canonical size = US. Store native size + system for every source price.
- Gucci men's = UK (UK 10 = US 10.5 = EU 44). D&G = IT/EU (US = IT − 33; confirm with D&G's own chart). Ferragamo = US with widths D/EE/EEE (EU = US + 34).
- Can't map a size confidently → skip it. Width is part of the size for dress shoes.
- eBay variation label: `US 10.5 (Gucci 10 / UK 10 / EU 44)`, with a conversion table in the description.

## Pricing
1. eBay sold comps for the exact style code + size (active listings as a fallback).
0. **Build the account first (Rafael, Oct 11)**: while `pricing.match_market` is on, list near-market products first (drafts are processed closest-to-market first; the listing limit is tight) and park above-market ones as "uncompetitive". They are not dropped: turn `match_market` off later and they list at planned prices.
2. Start near the **top** of the recent sold range. With few comps, price at or just above retail. Verified discontinued → up to +15% over last retail, capped at the highest comp.
3. Unsold after 7 days → drop 3% per step, never below 1.5× the required profit (Rafael, Oct 5: $150 normally, $300 on LV; `pricing.decay_floor_mult`). Listing minimum stays $100. Slow on purpose so drops aren't obvious.
4. Log start vs. final sale price per model so starting prices improve.
5. **eBay sale badges** (Rafael, Oct 5; `bot/markdown.py`, `config.yaml` → `markdown`): a 14-day eBay markdown sale ("X% off" with the crossed-out price) on every listing where ALL live sizes still make 1.5× the required profit at the sale price (steps 20/15/10/5%). Honest discounts only: never raise a price just to show a bigger discount (eBay and FTC rules on fake reference prices). While in a sale, the sync checks profit at the sale price and skips weekly drops; any price change drops the listing from the sale (eBay rule). Renewed when < 1 day is left.
6. **Fuller titles** (Rafael, Oct 5; `bot/titles.py`, `listing.fuller_titles`): the sync fills titles toward 80 characters with true keywords only (Men's, material from item specifics, Low/High Top Sneakers / Loafers / Driving Shoes, Authentic, Made in Italy only if the listing says so). Never style codes.

## Fulfillment
- **Never say it's a resale order (Rafael, Oct 21)**: never tell GOAT, or any store or third party, that an order is for resale (no order notes, support messages, emails or drafts that mention resale/reselling/eBay). Buy-alerts and drafts written for stores say nothing about why he is buying.
- All luxury shoes on Rafael's account go through **eBay Authenticity Guarantee** (sneakers and loafers). Ship to the authenticator address with the **eVTN on address line 2**. Accessories (e.g. cufflinks) don't.
- **Dec 3 (Rafael + eBay policy check): never ship a store order straight to the authenticator.** eBay's drop shipping help page says buying from another retailer/marketplace that ships directly to your customer is not allowed (https://www.ebay.com/help/selling/posting-items/setting-postage-options/drop-shipping?id=4176). Buy-alerts now say: ship to Rafael's NEW JERSEY address (NJ doesn't tax footwear/clothing; a Las Vegas ship-to cost $46.88 tax on a $607 GOAT order, NY is taxed too), then repack plainly and send with eBay's free Authenticity Guarantee label, which already carries the eVTN. Don't put GOAT paperwork in the box. Ship-by date is on the eBay sale email (e.g. Dec 7): if the pair isn't in hand 1 day before, alert Rafael. This replaces the old 'ship direct from GOAT' decision (GOAT also truncated the eVTN line).
- Sale alert: order #, US + native size to buy, cheapest in-stock store + link, best promo code, exact address to paste, eVTN warning if needed.
- Add tracking to eBay only when a real tracking number exists. Parse store shipping emails for tracking automatically.

## Source notes
- END US, Farfetch, SSENSE, Cettire, GOAT load sizes/stock with JavaScript: check them in a real browser and treat "SOLD OUT" on the page as out of stock. END sale items sell out within days.
- Italist is Shopify: `/products/<handle>.js` gives per-size availability; skip its `Vendor::BGW` (BrandsGateway) items.
- Mytheresa product pages show stock per size in plain HTML.

## Sources (one adapter per store in `bot/sources/`, status in `sources.yaml`)
StockX (official API, M2) → Cettire (needs a headless browser: prices load via JavaScript) → GOAT (new only) → Farfetch, SSENSE, END US, Italist, Mytheresa. Saks Off 5th excluded (shutting down). Ranking: lowest landed cost, unless another store is within $15 with better returns or faster shipping. An adapter failing 3 runs in a row is disabled and Rafael is alerted.

## eBay integration (decided)
- Rafael's 21 existing listings were created on the website, so they are revised with the **Trading API** (`GetItem`, `ReviseFixedPriceItem`) using an OAuth user token. The Inventory API can only manage listings it created.
- `GetItem` returns variation `Quantity` including units already sold (available = Quantity − QuantitySold), but `ReviseFixedPriceItem` takes the AVAILABLE quantity and eBay adds the sold units itself: to show N available, send `Quantity = N`. Sending sold + N once put sold-out sizes back on sale.
- New listings (M3) may use the Inventory API or the Trading API; decide in M3.
- The browser-driving assistant can't press Save on eBay, so everything goes through the API or a Seller Hub upload CSV.

## Existing store
The bot adopts listings that already exist on the seller account (keeping watchers and sales history) instead of recreating them, and ignores items listed in `config.yaml` → `sync.ignore_items`. Legacy listings get the same checks as new ones.

## Alerts
Telegram first (instant setup), WhatsApp Business Cloud API later (needs Meta-approved templates). Alert on every Tier A/B opportunity, sales, offers needing a decision, paused listings, and adapter failures. Daily summary. "PAUSE" / "RESUME" kill switch.

## Also required
Google Sheet dashboard (read-only) each run · bookkeeping per order (sale, fees, cost, tax, promo, net) with a monthly CSV export · read eBay selling limits each run · per-store authentication pass/fail tracking · AI-drafted buyer replies, sent per the Buyer message rule above.

## Product scope
- Now: luxury men's shoes (sneakers, loafers, dress shoes). Belts and ties are supported but only listed when a deep discount clears the floor: new luxury belts/ties resell on eBay below retail (checked Sept 30), so typical buy-price ceilings are ~65–80% off retail (e.g. Gucci GG Supreme belt ≤ ~$199, Ferragamo Gancini ≤ ~$128); ties almost never qualify.
- **Apparel in scope (Rafael, Oct 28)**: men's shirts, pants, jackets, knitwear etc. are fine at any price point as long as they clear the same $100 net floor and pass the idol-worship / inappropriate-content filter (nothing Christian or religious, nothing inappropriate or explicit; brands in `config.yaml` → `exclude`). The listing pipeline only supports shoes, belts and ties today, so apparel categories must be added to `bot/listing.py` only after research finds candidates that clear the floor.
- Later, only if the numbers prove out: wallets, cardholders, sunglasses, bags, then high-ticket apparel (≥ ~$800 retail). Skip cheap apparel.
- Cufflinks are in scope (Rafael, Sept 30): Ferragamo Logo Engraved Cufflinks (356084785661) sourced from Cettire, the only store with stock, so it's listed in `sync.single_source_items`.
- Belts are sized as the brand marks them (usually cm); ties are one-size single listings. Neither goes through Authenticity Guarantee.

## Architecture
Python, single repo · GitHub Actions cron (no server) · Supabase Postgres (`db/schema.sql`) · secrets in `.env` / GitHub secrets, never committed.

## Milestones (each: tests pass → commit → next)
- **M1**: config, schema, alerts, eBay Trading API client (read + revise price/qty per size), plan-apply CLI, GitHub Actions dry run.
- **M2**: StockX adapter + size mapping + comps + profit calc + opportunity alerts + dashboard. Re-verify all legacy listings first.
- **M3**: new listings with catalog photos and full item specifics; improve legacy titles. Launch mode.
- **M4**: automatic sync (reprice, decay, zero out, relist sold sizes) + sale alerts.

## How the pieces run
- `daily-sync` workflow: applies `plans/approved/*.csv`, then fixes every listing against `data/source_prices.csv` (hide unsourceable sizes, including live sizes with no row checked in the last 36h; relist sold sizes that are sourceable again; raise underwater sizes up to +15% automatically (bigger gaps stay off sale); drop unsold sizes 3% after 7 days at the same price, never below the floor; `bot/pricing.py`, history in `data/price_log.json`, sales in `data/sales_log.csv` with start vs. sold price).
- Stores in the Mac's built-in browser (Oct 2): StockX and GOAT work (how-to in `docs/research_routine.md`); Farfetch blocks; ebay.com pages show a bot check, so listing data comes from `data/snapshot.json` (push `requests/snapshot`). eBay stock photos come from the Catalog API (`bot/catalog.py`, push style codes to `requests/catalog.txt`).
- `sale-alerts` workflow: always-on chain (`bot/listen.py`). Each run lasts ~25 min: answers Telegram within seconds (long polling), checks new orders every 10 min, lists approved drafts, commits state, then starts the next run. `daily-sync` restarts the chain if it stops. GitHub's cron never fired for it, so there is no schedule.
- Telegram (Rafael, Oct 5: few messages): ONE short morning update (`bot/digest.py`, after 6am NY: sales, views/watchers with change since yesterday, top 3 by interest, change counts, and a "Needs you" list from `data/notices.json`: missing photos, drafts waiting for his OK, eBay errors). New listings and price changes are never announced on their own; sales arrive instantly as one bold message. Replies to his commands still come right away. Rafael can reply in plain English: exact commands (`yes R1`, `no <draft>`, `STATUS`, `PAUSE`, `RESUME`) run directly; anything else goes to `bot/chat.py` (Claude Haiku 4.5 via `ANTHROPIC_API_KEY`, compact state to keep each reply under ~1 cent), which answers from the bot's state and can only approve/skip waiting items, pause/resume, or save a request to `data/rafael_requests.txt` for the daily research run.
- New listings: `data/candidates/<id>.yaml` (format in `bot/listing.py`) → `daily-sync` builds a draft, applies the rules, has eBay verify it (nothing listed), and sends it to Telegram. Rafael replies `APPROVE <id>` / `SKIP <id>`; `sale-alerts` (every 30 min) lists approved drafts with fresh numbers. Price raises the sync proposes get codes (`R1`, `R2`…, state in `data/raises.json`); `APPROVE R1` / `APPROVE ALL` / `SKIP R1` applies them right away and relists the size if the rules allow. `PAUSE` / `RESUME` / `STATUS` also work on Telegram. Telegram messages are plain English (`bot/report.py`): what Rafael must do first, then changes grouped per product with sizes collapsed. Business policies are copied from `listing.template_item_id`.
- `connect-ebay` workflow: one-time eBay approval; stores the refresh token as a repo secret.
- The repo variable `LIVE=true` is the on/off switch for writing to eBay.
- Until source adapters exist, `data/source_prices.csv` is maintained by a daily research task.
- **M5**: Cettire, GOAT, other stores; promo inbox; tracking ingest.

## Rafael's Dec 2 loosening (chat, 17:46 ET)
Single size netting >= $26 is enough to list; list even at/above market; check as many reliable stores as possible (find stores first); Nike allowed (removed from `exclude`), idol worship/Christian imagery still not; new without box OK when a store sells it so (label honestly; ask if unsure; Authenticity Guarantee needs a box); exact-match info may come from the store page; photos from any website OK. Details in docs/research_routine.md.

## Rafael's Dec 2 standing target (18:47 ET)
As many NEW products as possible every day, hard minimum 18 (Rafael raised it from 10 at 18:49 ET), maximizing profit, with items, source prices, stock and profit monitored constantly. Two recurring scheduled tasks own this: "eBay daily listing run (min 18 new items)" (4:13am ET, Sun-Fri, after eBay's quota resets at 3am ET) and "eBay price and stock monitor (afternoon)" (3:41pm ET, Sun-Fri). eBay's daily Trading API call quota is the bottleneck: apply for the Application Growth Check and cut polling.

## Hide the source (Rafael, Dec 3)
Nothing a buyer can see (title, subtitle, description, item specifics, photo file names/metadata, messages) may help find the item cheaper elsewhere: no style code/SKU/MPN, no store or marketplace names, no source URLs or store watermarks, no supplier shipping or packing-slip text. Real retail price is allowed only as the brand's own retail price, never naming a store. Strip EXIF/metadata and file names from store photos; reverse-image search can't be fully prevented, so prefer catalog or own-edited photos where possible.

## Rafael's Dec 6 decisions (chat, 16:27 ET)
- **Direct shipping chosen** for orders that do NOT go through eBay Authenticity Guarantee: the store ships straight to the buyer (`fulfillment.direct_ship_non_ag: true`; ask for a plain box, no invoice). This overrides the Dec 3 "never ship straight" rule for those items only. Risk disclosed to Rafael: eBay's drop-shipping policy (https://www.ebay.com/help/selling/posting-items/setting-postage-options/drop-shipping?id=4176). AG items (sneakers, loafers, authenticated brands) still go to the NJ address first, then eBay's authenticator label.
- Profit: hard minimum $50 net; drop/market floors $100; ads 2%, removed from listings netting < $100 (`ads.no_ad_below_net`); sale alerts show the max store price that keeps the floor (`bot/sales.py`); real profit per order in `data/profit_actuals.csv` (`bot/reconcile.py`).
- Goal: 500 live listings; eBay monthly limit $470k listed value (increase refused Dec 6). Fill with lower-priced items.

## Rafael's Dec 8 decisions (chat)
- **Exclusions narrowed**: brand-wide bans dropped for Dior, Hermès, Louboutin, Saint Laurent, Valentino (names are founders' names; brands are not built on idol worship). Still banned brands: Versace (Medusa) and Chrome Hearts (cross). Everything else is filtered per product: crosses/Christian imagery, saints, angels, Madonna, Medusa/idol figures, Buddha, LGBTQ/pride, immodest women's items, nothing explicit. Other religious symbols are fine. Nike/Adidas/sportswear OK. Ask before banning another brand.
- **Sources**: as many stores as possible, no discount threshold; any item that clears the $50 net floor. Items with no retail comparison are priced by us.
- **Sizes**: unmappable sizes are listed in the store's own size with a conversion table, not skipped.
- **Staleness**: Rafael accepts the cancellation risk: sizes stay live regardless of data age; hide only on a check showing sold out or below the floor. Monitor oldest rows and sale-prone stores (END) first. (Supersedes the 36h hide rule once implemented in bot/sync.py; not yet changed.)

## Rafael's Dec 8 decisions, part 2 (chat, 01:00 ET)
- **Scan history**: keep a record of everything scanned, even items never listed (`bot/history.py` -> `data/scan_history.csv`, changes only).
- **No price decay**: `pricing.decay: false`. Hold prices; report listings with no traction at 2 weeks and 1 month and ask Rafael. Supersedes Pricing rule 3.
- **Sizes stay live regardless of data age** (`max_source_age_hours: 8760`); a sold size is only relisted on a store read <= 36h old (`relist_max_age_hours`).
- **$50 floor must be after ALL fees**; verify against real orders (`data/profit_actuals.csv`).
- **Ads**: may raise the price a little and add a promoted ad instead of lowering margin.
- **Returns**: eBay shoe categories only allow 30/60 days (no 14). Enable where the loss from a return is manageable (see docs/PLAN.md).
- **Bot blocks**: never bypassed (CAPTCHA/bot-detection is off-limits); use official feeds, APIs, slower reads, Rafael's own logged-in browser.
- **Stores**: read reviews, do not dismiss on a hunch; a doubtful store gets at most a test order by Rafael.
- **Returns (Rafael, Dec 8 01:06 ET): never hold inventory.** Returns stay OFF (`listing.returns: none`) unless the store's own window verifiably covers the buyer's window so the pair can always go back for a full refund. No store qualifies yet, so no listing offers returns. The 30-day test is cancelled.

## Buyer message format (Rafael, Dec 21 3:04 and 4:14 PM ET)
Every buyer message: open with a short thanks ("Thank you for reaching out to us," / "Thank you for shopping with us,"), blank line, the message, blank line, "Thank you," and on the next line "The Raf's Select Team". Applies to all `requests/messages/*.json` bodies (use \n\n and \n in the JSON string).

## Buyer message rule (Rafael, Dec 27 7:38 PM ET; overrides every other message rule here or in any task text)
1. Never message a buyer about delays, shipping problems or anything they didn't ask about. Still tell Rafael about them.
2. If a buyer asks a question and the answer is clear and confirmed from the listing or Rafael's records, answer it without asking him.
3. If you don't have the answer, aren't sure, the question is about a delay or problem, or the answer would be no, we don't have it or we can't help: ask Rafael first with a draft. Look for a way to say yes. Never tell a buyer to shop somewhere else.
4. Anything to ask or tell Rafael goes in the existing main luxury resale chat, not a new or separate chat. If a task can't post there, tell him which one and why before changing how it runs.

## Rafael's Dec 21 4:14 PM ET operating orders (chat)
- **Checks without Firecrawl**: do email, price and stock checks in Claude's own browser. If a size or price needs fixing on eBay right now, fix it directly in the browser (Rafael's signed-in Chrome) instead of waiting for the bot. Raises stay within auto_raise_pct; drops must still clear the floor.
- **Email (rafsselect@gmail.com only)**: once an email is no longer needed, delete it (trash). Mark everything read after reading; nothing should stay unread. relyassian@gmail.com stays read-only. Keep emails still needed (pending replies, tracking, receipts for open orders) until done.
- **Prospect follow-ups**: if someone asks a question and hasn't bought, draft a follow-up after ~1 day, ~1 week, ~1 month and send it only after Rafael's OK (stop at a reply, a purchase, or a no). No price negotiation, no returns promises.
- **Feedback**: leave feedback for buyers after every sale (once eligible) and respond to feedback received, positive or negative; negative goes to NEEDS RAFAEL first. Do whatever else is honest and allowed to raise stars, views and sales.
- **Accounts for buying**: create store accounts with rafsselect@gmail.com (Rafael types passwords and verification codes; needs his OK per store).
- **Coupons**: always look for and store coupons/promos (data/coupons.md); buy cheaper, sell higher.
- **Claude buying on its own**: still undecided (rule 10 stands: never auto-buy).
- Keep everything constantly updated and watched.

## Rafael's Dec 21 6:17 PM ET additions (chat)
- **Buyer messages**: follow the "Buyer message rule" above (the desk check reads them; the bot upgrade to alert on new messages is a to-do).
- **Add sizes without asking** when a store has the size in stock and it clears the $50 net floor (state the assumption afterwards).
- **Store accounts** with the rafsselect Gmail are created as sales come in (Rafael types passwords/codes).
- **Claude buying on its own: OFF** until the business is bigger (rule 10 stands; revisit later).

## Width questions (Rafael, Dec 26 10:26 PM ET)
Whenever a buyer or prospect asks about a shoe's width, check the brand's own website (e.g. ferragamo.com) for that style before replying, then answer only what the brand page and our data show. If the brand no longer lists it, say so; never state a width neither shows. Never name the store we buy from.
