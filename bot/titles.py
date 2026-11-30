"""Fuller eBay titles (Rafael, Oct 5): eBay search matches on title words, and most titles used ~40–60 of the
80 characters. We add only words that are true for the listing: what the shoe is (sneakers / loafers / driving
shoes), the upper material from its item specifics, "Authentic" (every pair goes through eBay's Authenticity
Guarantee), and "Made in Italy" only when the listing's own Country of Manufacture says Italy.
Never added: style codes (Rafael, Oct 1), other brands, sizes, hype words.
"""
from __future__ import annotations

import re

MAX = 80
MATERIALS = ("Leather", "Suede", "Canvas", "Calfskin", "Nappa", "Mesh", "Knit", "Demetra", "Denim", "Ripstop",
             "Jacquard", "Nylon", "Patent Leather", "Textile")
SUFFIX = re.compile(r"(\s+Men'?s)?(\s+New)?\s*$", re.I)


def kind_of(title: str) -> str | None:
    t = title.lower()
    if any(w in t for w in ("airpods", "cufflink", "belt", "tie ")):
        return None
    if "driver" in t or "driving" in t:
        return "driver"
    if "moccasin" in t or "loafer" in t:
        return "loafer"
    if any(w in t for w in ("sneaker", "trainer", "basket", "rhyton", "screener", "ace ", "tennis", "mac80",
                            "re-web", "gazelle", "runner", "skate", "run ")):
        return "sneaker"
    return None


def _has(title: str, words: str) -> bool:
    return all(re.search(rf"\b{re.escape(w)}", title, re.I) for w in words.split())


PHRASES = ("Low Top", "High Top", "Mid Top")
GENERIC = {"sneakers", "loafers", "leather", "suede", "canvas", "demetra", "knit", "mesh", "calfskin", "nappa",
           "driving", "shoes", "jacquard", "nylon"}


def core_of(title: str) -> str:
    """The title without Men's / Authentic / trailing New tags, " - " separators and repeated words
    (Rafael, Nov 29: titles must be elegant and never repeat a word). "New" inside a model name
    (D&G "New Roma") is kept."""
    t = re.sub(r"\s+[-\u2013\u2014]+\s+", " ", title)
    t = re.sub(r"\b(Low|High|Mid)-Top\b", r"\1 Top", t, flags=re.I)
    t = re.sub(r"\b(Men'?s|Authentic)\b", " ", t, flags=re.I)
    t = re.sub(r"\s+New\s*$", "", t.strip(), flags=re.I)
    # "X Sneaker ... Low Top Sneakers": fold the type phrase into the singular word, drop the repeat
    m_tail = list(re.finditer(r"\b((?:Low|High|Mid) Top )Sneakers\b", t, re.I))
    if m_tail and re.search(r"\bSneaker\b", t, re.I):
        phrase = m_tail[-1].group(0)
        t = t[:m_tail[-1].start()] + t[m_tail[-1].end():]
        t = re.sub(r"\bSneaker\b", phrase, t, count=1, flags=re.I)
    if re.search(r"\bLoafers\b", t, re.I) and re.search(r"\bLoafer\b", t, re.I):
        t = re.sub(r"\bLoafers\b", " ", t, count=1, flags=re.I)
        t = re.sub(r"\bLoafer\b", "Loafers", t, count=1, flags=re.I)
    if re.search(r"\b(Mid Top|Slip-On|Slip On)\b", t, re.I):          # a mid-top / slip-on is not a "Low Top"
        t = re.sub(r"\bLow Top (?=Sneakers)", "", t, flags=re.I)
    seen, out = set(), []
    for w in t.split():
        k = w.lower().strip(",.")
        stem = k[:-1] if k.endswith("s") and len(k) > 4 else k
        if stem in {g[:-1] if g.endswith("s") else g for g in GENERIC} or k in GENERIC:
            if stem in seen:
                continue
            seen.add(stem)
        out.append(w)
    t = " ".join(out)
    for ph in PHRASES:                       # same phrase twice -> keep the first
        hits = [m.start() for m in re.finditer(rf"\b{ph}\b", t, re.I)]
        for pos in reversed(hits[1:]):
            t = t[:pos] + t[pos + len(ph):]
    return re.sub(r"\s+", " ", t).strip()


def enhance(title: str, specifics: dict | None = None) -> str | None:
    """Return the cleaned / fuller title, or None when nothing changes."""
    specifics = specifics or {}
    if re.search(r"\bwomen'?s\b", title, re.I) or str(specifics.get("Department", "")).lower() == "women":
        return None                 # men's-only rewrite; women's titles are left as built
    kind = kind_of(title)
    base = core_of(title)
    if kind is None:
        if re.search(r"men'?s", title, re.I):      # other shoes: just tidy
            new = f"{base} Men's New"
            return new if new != title and len(new) <= MAX else None
        return None
    extras: list[str] = []
    if kind == "sneaker":
        if not _has(base, "Sneakers") and not _has(base, "Shoes"):
            if re.search(r"\bSneaker\b", base, re.I):
                base = re.sub(r"\bSneaker\b", "Sneakers", base, count=1, flags=re.I)
                if not re.search(r"\b(Low|High|Mid|Slip-On) ?(Top)?\b", base, re.I):
                    base = re.sub(r"\bSneakers\b", "Low Top Sneakers", base, count=1)
            else:
                high = bool(re.search(r"\bHigh\b", base, re.I))
                mid = bool(re.search(r"\bMid Top\b", base, re.I))
                slip = bool(re.search(r"\bSlip-On\b", base, re.I))
                extras.append("Sneakers" if (mid or slip) else ("High Top Sneakers" if high and not _has(base, "High Top")
                                                                else ("Sneakers" if high else "Low Top Sneakers")))
    elif kind == "driver":
        if not _has(base, "Driving Shoes"):
            extras.append("Driving Shoes")
    elif kind == "loafer":
        base = re.sub(r"\bLoafer\b", "Loafers", base, count=1, flags=re.I)
        if not re.search(r"\b(Loafers|Moccasins?)\b", base, re.I):
            extras.append("Loafers")
    mat = specifics.get("Upper Material") or ""
    if isinstance(mat, list):
        mat = mat[0] if mat else ""
    mat = next((m for m in MATERIALS if m.lower() == mat.strip().lower()), "")
    if mat and not _has(base, mat):
        extras.append(mat)
    country = specifics.get("Country/Region of Manufacture") or ""
    if isinstance(country, list):
        country = country[0] if country else ""
    if country.strip().lower() == "italy" and not _has(base, "Italy"):
        extras.append("Made in Italy")
    order = {w: i for i, w in enumerate([mat, "Low Top Sneakers", "High Top Sneakers", "Sneakers",
                                          "Driving Shoes", "Loafers", "Made in Italy"])}

    def build(ex, authentic=True, mens=True):
        ex = sorted(ex, key=lambda w: order.get(w, 99))
        return " ".join(p for p in [base, "Men's" if mens else "", *ex, "Authentic" if authentic else "", "New"] if p)

    new = build(extras)
    while len(new) > MAX and extras:
        extras.pop()
        new = build(extras)
    if len(new) > MAX:
        new = build([], authentic=False)
    if len(new) > MAX:
        new = build([], authentic=False, mens=False)
    if len(new) > MAX or new == title:
        return None
    return new
