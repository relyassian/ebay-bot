"""Answer eBay buyer messages through the Trading API (Rafael, Dec 3: answer every message as soon as possible).

A scheduled Claude task reads buyer-message emails (Gmail, sender @members.ebay.com), writes the answer and pushes
requests/messages/<name>.json:   {"item_id": "820428186695", "buyer": "jananebal", "body": "Hi, ..."}
This module (workflow messages.yml, which has the eBay token) finds the buyer's UNANSWERED message for that item on eBay,
checks it exists, and replies in the same thread (AddMemberMessageRTQ). Nothing is sent when the message can't be found,
is already answered, or the body is empty/too long. Every outcome is logged and sent to Telegram.
"""
from __future__ import annotations
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
REQ = ROOT / "requests" / "messages"
DONE = REQ / "done"
LOG = ROOT / "data" / "messages_log.json"
FORBIDDEN = ("resale", "reselling", "resell", "dropship", "drop ship", "my supplier", "i buy it", "buy it after")


def validate_body(body: str) -> str | None:
    b = (body or "").strip()
    if not b:
        return "empty reply"
    if len(b) > 2000:
        return "reply is over eBay's 2000-character limit"
    low = b.lower()
    for w in FORBIDDEN:
        if w in low:
            return f"reply mentions '{w}'"
    return None


def unanswered(token: str, days: int = 30) -> list[dict]:
    from bot.ebay.trading import _call, NS
    now = datetime.now(timezone.utc)
    frm = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    to = now.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    root = _call("GetMemberMessages",
                 f"<MailMessageType>All</MailMessageType><MessageStatus>Unanswered</MessageStatus>"
                 f"<StartCreationTime>{frm}</StartCreationTime><EndCreationTime>{to}</EndCreationTime>"
                 "<Pagination><EntriesPerPage>100</EntriesPerPage><PageNumber>1</PageNumber></Pagination>", token)
    out = []
    for ex in root.findall(".//e:MemberMessageExchange", NS):
        q = ex.find("e:Question", NS)
        if q is None:
            continue
        out.append({
            "message_id": q.findtext("e:MessageID", namespaces=NS),
            "sender": q.findtext("e:SenderID", namespaces=NS),
            "item_id": ex.findtext("e:Item/e:ItemID", namespaces=NS),
            "body": (q.findtext("e:Body", namespaces=NS) or "")[:600],
        })
    return out


def history(token: str, days: int = 60) -> list[dict]:
    """Every buyer message of the last `days` days with our answer (if any), so replies have context."""
    from bot.ebay.trading import _call, NS
    now = datetime.now(timezone.utc)
    frm = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    to = now.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    root = _call("GetMemberMessages",
                 f"<MailMessageType>All</MailMessageType><StartCreationTime>{frm}</StartCreationTime>"
                 f"<EndCreationTime>{to}</EndCreationTime>"
                 "<Pagination><EntriesPerPage>100</EntriesPerPage><PageNumber>1</PageNumber></Pagination>", token)
    out = []
    for ex in root.findall(".//e:MemberMessageExchange", NS):
        q = ex.find("e:Question", NS)
        if q is None:
            continue
        out.append({"message_id": q.findtext("e:MessageID", namespaces=NS), "sender": q.findtext("e:SenderID", namespaces=NS),
                    "item_id": ex.findtext("e:Item/e:ItemID", namespaces=NS), "title": ex.findtext("e:Item/e:Title", namespaces=NS),
                    "status": ex.findtext("e:MessageStatus", namespaces=NS),
                    "date": q.findtext("e:CreationDate", namespaces=NS) or ex.findtext("e:CreationDate", namespaces=NS),
                    "question": (q.findtext("e:Body", namespaces=NS) or "")[:600],
                    "response": (ex.findtext("e:Response", namespaces=NS) or "")[:600]})
    return out


def reply(token: str, item_id: str, buyer: str, message_id: str, body: str) -> None:
    from bot.ebay.trading import _call
    _call("AddMemberMessageRTQ",
          f"<ItemID>{escape(item_id)}</ItemID><MemberMessage><Body>{escape(body.strip())}</Body>"
          f"<EmailCopyToSender>true</EmailCopyToSender><ParentMessageID>{escape(message_id)}</ParentMessageID>"
          f"<RecipientID>{escape(buyer)}</RecipientID></MemberMessage>", token)


def _log(entry: dict) -> None:
    rows = json.loads(LOG.read_text()) if LOG.exists() else []
    rows.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry})
    LOG.write_text(json.dumps(rows[-300:], indent=1))


def apply_requests(live: bool) -> int:
    from bot.alerts import send as tg_send
    from bot.ebay.auth import access_token
    files = sorted(f for f in REQ.glob("*.json") if not f.name.startswith("_"))
    for f in REQ.glob("_*.json"):          # _check.json: just refresh data/messages_open.json
        f.rename(DONE / f.name) if DONE.exists() else f.unlink()
    tok = access_token()
    open_msgs = unanswered(tok)
    (ROOT / "data" / "messages_open.json").write_text(json.dumps(
        {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "unanswered": open_msgs,
         "history": history(tok)}, indent=1))
    if not files:
        print(f"no message requests; {len(open_msgs)} unanswered")
        return 0
    DONE.mkdir(parents=True, exist_ok=True)
    for f in files:
        try:
            req = json.loads(f.read_text())
        except Exception as e:
            _log({"file": f.name, "status": "bad json", "error": str(e)}); continue
        item, buyer, body = str(req.get("item_id", "")), str(req.get("buyer", "")), req.get("body", "")
        err = validate_body(body)
        match = [m for m in open_msgs if m["item_id"] == item and (m["sender"] or "").lower() == buyer.lower()]
        if not err and not match:
            err = "no unanswered message from that buyer on that item (already answered, or wrong item/buyer)"
        if not err and len(match) > 1:
            match = sorted(match, key=lambda m: m["message_id"])[-1:]
        if err:
            _log({"file": f.name, "status": "refused", "item_id": item, "buyer": buyer, "error": err})
            tg_send(f"Reply to {buyer} on item {item} NOT sent: {err}.")
            f.rename(DONE / f.name)
            continue
        if not live:
            print(f"DRY RUN: would reply to {buyer} on {item}: {body[:80]}")
            continue
        try:
            reply(tok, item, buyer, match[0]["message_id"], body)
            _log({"file": f.name, "status": "sent", "item_id": item, "buyer": buyer, "question": match[0]["body"], "body": body})
            tg_send(f"Replied to {buyer} (item {item}). Q: {match[0]['body'][:140]} | A: {body[:200]}")
        except Exception as e:
            _log({"file": f.name, "status": "failed", "item_id": item, "buyer": buyer, "error": str(e)[:300]})
            tg_send(f"Reply to {buyer} on {item} FAILED: {str(e)[:200]}")
        f.rename(DONE / f.name)
    return 0


def new_message_alerts() -> list[str]:
    """One short Telegram line per NEW unanswered buyer message (Rafael, Dec 23: tell me about eBay messages).
    Seen ids live in data/messages_alerted.json, so each message alerts once."""
    from bot.ebay.auth import access_token
    seen_f = ROOT / "data" / "messages_alerted.json"
    seen = set(json.loads(seen_f.read_text())) if seen_f.exists() else set()
    open_msgs = unanswered(access_token(), days=7)
    first_run = not seen_f.exists()
    out = []
    for m in open_msgs:
        if m["message_id"] in seen:
            continue
        seen.add(m["message_id"])
        if not first_run:                  # first run only records what is already open
            out.append(f"New eBay message from {m['sender']} on item {m['item_id']}: {m['body'][:200]}")
    seen_f.write_text(json.dumps(sorted(seen)))
    return out
