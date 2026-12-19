"""The backend's one masking module. Mirrors maskPhone / maskId in frontend/components/creditlens/util.tsx."""

import re

# \d also matches Bangla digits; the leading 01[3-9] spells both. A phone may be written with spaces or dashes between groups ("+880 1712-345678").
_PHONE = re.compile(r"(?<!\d)(?:\+?88[ -]?)?[0০][ -]?[1১][3-9৩-৯](?:[ -]?\d){8}(?!\d)")
_ACCOUNT = re.compile(r"(?<!\d)\d{3,}(?:[ -]\d{3,})*(?!\d)")  # digit groups; masked only at 10+ digits, so 30,000 and dates stay


def mask_phone(s: str) -> str:
    d = "".join(str(int(c)) for c in s if c.isdecimal())  # Bangla digits to Latin
    return "•" * len(d) if len(d) < 6 else d[:3] + "*" * (len(d) - 5) + d[-2:]


def mask_name(s: str) -> str:
    return " ".join(w[0] + "*" * max(len(w) - 1, 1) for w in s.split())


def mask_id(s: str) -> str:
    return "••••" + "".join(c for c in s if c.isalnum())[-4:]


def _account(m: re.Match) -> str:
    return mask_id(m[0]) if sum(c.isdecimal() for c in m[0]) >= 10 else m[0]


def mask_text(s: str, names=()) -> str:
    """Phone numbers, account numbers (10+ digits, also in groups like 1234 5678 9012) and each word of `names`.
    Amounts such as 30,000 are left alone."""
    out = _ACCOUNT.sub(_account, _PHONE.sub(lambda m: mask_phone(m[0]), s))
    for w in {w for n in names for w in n.split() if len(w) > 1}:
        out = re.sub(rf"\b{re.escape(w)}\b", lambda m: mask_name(m[0]), out, flags=re.IGNORECASE)
    return out
