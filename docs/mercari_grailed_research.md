# Mercari and Grailed research (Dec 4, 2026)

Sources read: Mercari fee page (mercari.com/us/help_center/article/169), Mercari prohibited items, Grailed fee page
(support.grailed.com .../30282580172045), Grailed shipping policy (.../32230394627853), closo.co Grailed fee article
(third party, processing is approximate), Grailed sold search read in Rafael's logged-in browser pane (Gucci Ace, 40 recent solds).

## Fees
| | Mercari | Grailed | eBay (ours) |
|---|---|---|---|
| Selling fee | 10% of price + buyer-paid shipping | 9% (price >= $120, from 5/20/26); 6% with $1.99 min under $120 | 13.6% |
| Payment processing | none for new listings | separate, about 3.5% + $0.30-0.49 (not stated on the official page) | included |
| Ads | none found | none found | 8-20% promoted |
| All-in | about 10% | about 12.5% | about 22% with ads + buffer |
| Payout | direct deposit ~5 business days (free); instant $3, max $600/mo | not confirmed | |

## Shipping
- Mercari prepaid labels, 3-5 lb (shoes): USPS Ground Advantage $12.83-16.99; UPS Ground Saver / FedEx Economy about $8-13. Buyer pays 3.6% buyer protection. Either side can pay shipping; free shipping event for buyers on $50+.
- Grailed: seller ships (about $12-18 per shoebox) or the buyer pays. Ship within 7 calendar days of purchase (2 business days if expedited) or the order auto-cancels and the buyer is refunded. A buyer may agree to extend up to 14 days.

## Rules that hit our model (buy after sale)
- Mercari prohibits dropshipping and "items you do not currently have that are on order". Account-ban risk, not a fee. Rafael chose to go ahead knowing this (Dec 2).
- Grailed: the shipping policy page is silent on possession, but a 7-day auto-cancel is the same cancellation problem as eBay's. Store delivery plus repack plus ship has to fit in 7 days.

## How things sell (the important part)
Grailed sold, Gucci Ace (40 recent solds, mostly used): range $55-$315, typical $100-$200, new/NWT $225-$300, one outlier $810. Our stock cost for the new Ace is about $583-$809, and our eBay prices are far above Grailed's. Mercari search shows used Aces at $100-$240.
=> Same shoe, new, sells for roughly a third of our cost on Grailed. Crosslisting our eBay catalog as-is would lose money.

## Profit math (per sale, fees only; subtract store cost, tax, shipping-in)
- Mercari: net = price x 0.90 - label (if seller-paid, ~$13-17)
- Grailed: net = price x (1 - 0.09 - 0.035) - $0.49 - label (~$12-18)
- Example, $300 new Ace on Grailed: $300 - $27 - $10.50 - $0.49 - $15 = about $247 net; cost $583+ => about -$340.
- To net $100 on Grailed: sale price >= (cost + $100 + $15 + $0.49) / 0.875. For a $250 store cost that is about $418; for $583 it is about $798.

## Conclusion
Neither site beats eBay for this inventory. They only pay off when (a) the brand is Grailed-native (Rick Owens, Margiela, Chrome Hearts, Balenciaga, Bape, Supreme), (b) new sold prices exceed store cost / 0.875 + about $130, and (c) the 7-day ship window can be met. Next step in each new chat: pull NWT sold comps for the top styles in `data/source_prices.csv`, keep only styles that clear the formula above, then list those.
