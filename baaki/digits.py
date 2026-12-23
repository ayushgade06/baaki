"""Digits and money as printed. Script conversion happens here, never in the model."""
import re
from decimal import Decimal, InvalidOperation

_DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")
# One regex for "basic + allowance = total" as orders print it: 523+317=840, Rs.351 + Rs.209 = Rs. 560
_RS = r"(?:rs\.?|₹|रु\.?|र\.)?\s*"
_NUM = r"(\d[\d,]*)"
SUM_RE = re.compile(rf"{_RS}{_NUM}(?:/-)?\s*\+\s*{_RS}{_NUM}(?:/-)?\s*[=\-–—]\s*{_RS}{_NUM}", re.I)


def ascii_digits(s: str) -> str:
    return s.translate(_DEVANAGARI)


def whole(s) -> str | None:
    """Digit string of a whole-rupee cell ('१६,६२०' -> '16620'), or None if it is not one."""
    t = re.sub(rf"^{_RS}", "", ascii_digits(str(s or "")).strip(), flags=re.I)
    t = re.sub(r"(/-|\.00?)$", "", t.replace(",", "").replace(" ", ""))
    return t if t.isascii() and t.isdigit() and len(t) <= 7 else None


def money(s) -> Decimal | None:
    """A payslip amount exactly as printed, or None. Ambiguous text is None, never a guess."""
    if s is None or isinstance(s, bool):
        return None
    t = re.sub(rf"^{_RS}", "", ascii_digits(str(s)).strip(), flags=re.I)
    t = re.sub(r"/-$", "", t).replace(",", "").strip()
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        return None
