# Order + shipping email monitor (Rafael, Dec 2)

Scheduled task "eBay order and shipping email monitor" reads TWO Gmail inboxes: rafsselect@gmail.com (connector Gmail_a46dbaf8; since Dec 13 the eBay account email, so eBay sale/offer/message emails arrive here) AND relyassian@gmail.com (connector Gmail_a28ecd92; store order and shipping emails still go here) and keeps eBay in step with real shipments.
Read only in Gmail: never reply, send, delete, label or click links.

## What it watches
1. eBay "You made the sale" emails -> note the eBay order id, item, size (the sale-alerts bot already sends Rafael the buy link; do not duplicate).
2. Store order confirmations (GOAT, Cettire, Jomashop, END, Farfetch, SSENSE, Italist, Mytheresa, StockX...) -> match to ONE open eBay sale
   (style code or exact product name + colorway + size, bought after the sale). Record in data/purchases.csv:
   date,store,store_order,ebay_order,item_id,size,cost,email_id. If it matches zero or more than one open sale, do not guess: list it under "Needs you".
3. Store shipping emails with a tracking number -> write requests/tracking/<ebay_order_id>.json
   {"order_id","item_id","size","carrier","tracking","store","store_order","email_id"} and push.
   bot/tracking.py (workflow tracking-apply) then validates and writes to eBay.

## No-mistake rules
- Only a real tracking number printed in the shipping email (never the order number, never a guess). Carrier = the carrier named in the email (UPS, FedEx, USPS, DHL); bot checks the number's format fits it.
- The store order must be the one bought for that eBay order (same item, same size). Two possible matches = do not file, ask Rafael.
- Never overwrite tracking already on an eBay order (bot refuses).
- After writing, the bot reads the order back from eBay and Telegrams the result. If a Telegram says UNVERIFIED or NOT added, tell Rafael.
- Authenticity Guarantee orders (sneakers, loafers) ship to the authenticator: tracking still goes on the eBay order. First live one: confirm on eBay that the tracking shows.
- Cancellations, delays, "out of stock" or refund emails from a store: tell Rafael at once (this is the cancellation risk).
- Each run: report only new things (new sale, new purchase matched, tracking filed, problems). Nothing new = one line.
