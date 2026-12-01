"""Price test (Rafael, Dec 1). Test listings are raised by `pct` over their price when the test started and held there
(no drops, market matching or sale badges) for `days`; control listings are left alone. The base prices are recorded in
data/experiments.json so the result can be read out later. Raises never go below the profit floor (they only raise)."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from bot.config import ROOT
from bot.profit import charm_up

STATE = ROOT / "data" / "experiments.json"


def _cfg(cfg: dict) -> dict:
    return (cfg.get("experiments") or {}).get("price_test") or {}


def test_items(cfg: dict) -> set[str]:
    return set(map(str, _cfg(cfg).get("test", [])))


def active(cfg: dict, item_id: str, now: datetime | None = None) -> bool:
    """True while this listing is held at its test price."""
    if str(item_id) not in test_items(cfg):
        return False
    s = load()
    start = s.get("started")
    if not start:
        return True
    now = now or datetime.now(timezone.utc)
    return (now - datetime.fromisoformat(start)).days < int(_cfg(cfg).get("days", 14))


def load() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def target(base: float, pct: float) -> float:
    return round(charm_up(base * (1 + pct / 100)), 2)


def raises(cfg: dict, listing, auto: list, state: dict) -> list:
    """Changes that move each live size of a test listing to base * (1 + pct). Remembers the base price on first sight."""
    from bot.ebay.trading import Change
    pct = float(_cfg(cfg).get("pct", 10))
    base = state.setdefault("base", {}).setdefault(str(listing.item_id), {})
    touched = {c.size for c in auto}
    rows = ([(v.size, v.price, v.available) for v in listing.variations] if listing.variations
            else [(None, listing.price, (listing.quantity or 0) - (listing.sold or 0))])
    out = []
    for size, price, available in rows:
        key = size or "-"
        if key not in base and price:
            base[key] = round(float(price), 2)
        if available <= 0 or size in touched or key not in base:
            continue
        want = target(base[key], pct)
        if abs(want - price) >= 0.005:
            out.append(Change(listing.item_id, size, new_price=want))
    return out


def save(state: dict, cfg: dict) -> None:
    if test_items(cfg) and not state.get("started"):
        state["started"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        state["control"] = list(map(str, _cfg(cfg).get("control", [])))
    STATE.write_text(json.dumps(state, indent=1))
