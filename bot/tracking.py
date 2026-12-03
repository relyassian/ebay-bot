"""Apply store shipping emails to eBay orders, with checks so a wrong number never reaches a buyer.

Flow: a scheduled Claude task reads the shipping email, then writes requests/tracking/<order_id>.json:
  {"order_id": "...", "item_id": "...", "size": "10.5", "carrier": "UPS", "tracking": "1Z...",
   "store": "GOAT", "store_order": "...", "email_id": "<gmail message id>"}
This module (run by .github/workflows/tracking-apply.yml, which has the eBay token) validates and applies it.
Nothing is written unless ALL checks pass; every outcome is logged and sent to Telegram.
"""
from __future__ import annotations
import json, re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQ = ROOT / "requests" / "tracking"
DONE = REQ / "done"
LOG = ROOT / "data" / "tracking_log.json"

PATTERNS = {
    "UPS": re.compile(r"^1Z[0-9A-Z]{16}$"),
    "FedEx": re.compile(r"^(\d{12}|\d{15}|\d{20}|\d{22})$"),
    "USPS": re.compile(r"^9\d{19,25}$"),
    "DHL": re.compile(r"^(\d{10}|\d{11})$"),
}
REQUIRED = ("order_id", "item_id", "size", "carrier", "tracking")


def clean(tracking: str) -> str:
    return re.sub(r"[\s-]", "", str(tracking)).upper()


def check_format(carrier: str, tracking: str) -> str | None:
    """None if OK, else the reason it is rejected."""
    if carrier not in PATTERNS:
        return f"carrier '{carrier}' not one of {sorted(PATTERNS)}"
    if not PATTERNS[carrier].match(clean(tracking)):
        return f"{tracking!r} is not a valid {carrier} tracking number"
    return None


def size_matches(order_size: str | None, want: str) -> bool:
    if not order_size:
        return False
    norm = lambda x: re.sub(r"^US\s*", "", x.split("(")[0].strip(), flags=re.I).strip().lower()
    return norm(order_size) == norm(want)


def validate(req: dict, sales: list) -> tuple[str | None, object | None]:
    """Return (error, sale). Exactly one eBay order line must match order, item and size."""
    miss = [k for k in REQUIRED if not str(req.get(k, "")).strip()]
    if miss:
        return f"missing fields {miss}", None
    err = check_format(req["carrier"], req["tracking"])
    if err:
        return err, None
    lines = [s for s in sales if s.order_id == str(req["order_id"]).strip()]
    if not lines:
        return "order not found in the last 45 days of eBay orders", None
    hit = [s for s in lines if s.item_id == str(req["item_id"]).strip() and size_matches(s.size, str(req["size"]))]
    if len(hit) != 1:
        return f"{len(hit)} order lines match item {req['item_id']} size {req['size']} (need exactly 1)", None
    sale = hit[0]
    if sale.tracking:
        if clean(sale.tracking) == clean(req["tracking"]):
            return "ALREADY_DONE", sale
        return f"order already has a different tracking number ({sale.carrier} {sale.tracking}); not overwriting", None
    return None, sale


def _log(entry: dict) -> None:
    data = json.loads(LOG.read_text()) if LOG.exists() else []
    data.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry})
    LOG.write_text(json.dumps(data, indent=1))


def apply_requests(live: bool) -> int:
    files = sorted(REQ.glob("*.json"))
    if not files:
        print("no tracking requests"); return 0
    from bot.alerts import send as tg_send
    from bot.ebay.auth import access_token
    from bot.ebay.trading import get_orders, add_tracking
    tok = access_token()
    sales = get_orders(tok, 45)
    DONE.mkdir(parents=True, exist_ok=True)
    applied = []
    for f in files:
        try:
            req = json.loads(f.read_text())
        except Exception as e:
            _log({"file": f.name, "status": "rejected", "why": f"bad json: {e}"}); f.rename(DONE / f.name); continue
        err, sale = validate(req, sales)
        tag = f"order {req.get('order_id')} ({req.get('store','?')} #{req.get('store_order','?')})"
        if err == "ALREADY_DONE":
            _log({"file": f.name, "status": "already_done", **req}); print("already done:", tag)
        elif err:
            _log({"file": f.name, "status": "rejected", "why": err, **req}); print("REJECTED", tag, err)
            tg_send(f"Tracking NOT added for {tag}: {err}. Check the shipping email and eBay order by hand.")
        elif not live:
            print(f"DRY RUN: would add {req['carrier']} {clean(req['tracking'])} to {tag}")
            _log({"file": f.name, "status": "dry_run", **req}); continue   # leave file so a live run applies it
        else:
            add_tracking(str(req["order_id"]), clean(req["tracking"]), req["carrier"], tok)
            applied.append((f, req, tag))
            continue
        f.rename(DONE / f.name)
    if applied:
        after = get_orders(tok, 45)               # read back from eBay: trust only what eBay now shows
        for f, req, tag in applied:
            ok = any(s.order_id == str(req["order_id"]) and clean(s.tracking) == clean(req["tracking"]) for s in after)
            _log({"file": f.name, "status": "verified" if ok else "UNVERIFIED", **req})
            tg_send(f"Tracking added to eBay for {tag}: {req['carrier']} {clean(req['tracking'])}" +
                    ("" if ok else ". WARNING: eBay did not show it afterwards, check the order by hand."))
            print("VERIFIED" if ok else "UNVERIFIED", tag)
            f.rename(DONE / f.name)
    return 0
