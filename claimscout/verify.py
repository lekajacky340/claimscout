"""Rule-based verification of a free offer.

Encodes the claim checklist: an offer only counts as verified-free when
the page itself says so. No evidence => "unverified", never a guess.
"""

import re

FREE_SIGNALS = [
    r"free tier",
    r"free plan",
    r"free forever",
    r"free for(ever| life)",
    r"no credit card",
    r"no card required",
    r"without a credit card",
    r"card.?free",
    r"\$0",
    r"0\s*(usd|eur|gbp)?\s*(/|per)?\s*month",
    r"no payment (method )?required",
    r"free credits?",
]

TRIAL_SIGNALS = [
    r"free trial",
    r"trial (period|days)",
    r"\d+\s*days? free",
    r"try (it )?free",
]

CARD_REQUIRED_SIGNALS = [
    r"credit card required",
    r"card required",
    r"payment method required",
    r"requires? a credit card",
    r"add (a|your) (credit )?card",
    r"verify (your )?payment",
]

PAID_SIGNALS = [
    r"starts? at \$",
    r"from \$\d+",
    r"paid plan",
    r"upgrade to (a )?paid",
    r"pricing (starts|from)",
]


NEGATED_CARD_PHRASES = [
    r"no (credit )?card required",
    r"without a credit card",
    r"no payment (method )?required",
    r"card.?free",
    r"no card\b",
]


def _hits(patterns, text: str):
    found = []
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            found.append(m.group(0))
    return found


def verify_offer(title: str, url: str, page_text: str, snippet: str = ""):
    """Return a verdict dict for one offer.

    verdict is one of:
      "free-no-card"   page states free with no card required
      "free-trial"     free trial / limited free period
      "needs-card"     page asks for a card or payment
      "unverified"     not enough evidence on the page
    """
    haystack = f"{title}\n{snippet}\n{page_text}"
    # Strip negated phrases first: "no credit card required" must not
    # trigger the "credit card required" rule.
    cleaned = haystack
    for pat in NEGATED_CARD_PHRASES:
        cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)
    free = _hits(FREE_SIGNALS, haystack)
    trial = _hits(TRIAL_SIGNALS, haystack)
    card = _hits(CARD_REQUIRED_SIGNALS, cleaned)
    paid = _hits(PAID_SIGNALS, cleaned)

    if card:
        return {
            "verdict": "needs-card",
            "title": title,
            "url": url,
            "evidence": card[:3],
            "note": "Page asks for a card or payment method.",
        }
    if free:
        return {
            "verdict": "free-no-card",
            "title": title,
            "url": url,
            "evidence": free[:3],
            "note": "Page states free with no card required.",
        }
    if trial:
        return {
            "verdict": "free-trial",
            "title": title,
            "url": url,
            "evidence": trial[:3],
            "note": "Free trial / limited free period; check what happens after.",
        }
    if paid:
        return {
            "verdict": "needs-card",
            "title": title,
            "url": url,
            "evidence": paid[:3],
            "note": "Page shows paid pricing.",
        }
    return {
        "verdict": "unverified",
        "title": title,
        "url": url,
        "evidence": [],
        "note": "Could not confirm free/no-card from the page text.",
    }
