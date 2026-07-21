"""Conservative deterministic extraction for conventional fixed-rate notes.

This intentionally extracts fewer bonds with higher precision. Complex, floating,
linked, convertible, preferred, and structured securities remain in manual review.
"""
from dataclasses import dataclass
from decimal import Decimal
import re


REJECTION_TERMS = (
    "common stock", "depositary shares", "autocallable", "contingent coupon",
    "linked notes", "convertible notes", "preferred stock", "warrants",
)

TRANCHE_PATTERN = re.compile(
    r"(?P<size>\$\s?[\d,.]+(?:\s*(?:million|billion))?)\s+"
    r"(?P<coupon>\d{1,2}(?:\.\d{1,4})?)\s*%\s+"
    r"(?P<title>(?:(?:senior|subordinated|secured|unsecured|fixed[ -]rate)\s+)*notes\s+due\s+)"
    r"(?P<maturity>20\d{2})",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ExtractedTranche:
    name: str
    currency: str
    issue_size: Decimal
    coupon_rate: Decimal
    maturity_year: int
    seniority: str
    evidence_quote: str
    confidence: int = 78


@dataclass(frozen=True)
class Classification:
    accepted: bool
    reason: str


def classify_document(text: str) -> Classification:
    lowered = text.lower()
    matched_rejections = [term for term in REJECTION_TERMS if term in lowered]
    matches = list(TRANCHE_PATTERN.finditer(text))
    if matched_rejections and not matches:
        return Classification(False, f"Unsupported security type: {matched_rejections[0]}")
    if not matches:
        return Classification(False, "No conventional fixed-rate note tranche found")
    unique_count = len(extract_fixed_rate_tranches(text))
    return Classification(True, f"Found {unique_count} conventional fixed-rate tranche candidate(s)")


def extract_fixed_rate_tranches(text: str) -> list[ExtractedTranche]:
    results = []
    seen = set()
    for match in TRANCHE_PATTERN.finditer(text):
        coupon = Decimal(match.group("coupon"))
        year = int(match.group("maturity"))
        size = _parse_usd_amount(match.group("size"))
        title_words = match.group("title").strip()
        name = f"{coupon.normalize()}% {title_words.title()} {year}"
        key = (coupon, year, size, title_words.lower())
        if key in seen:
            continue
        seen.add(key)
        seniority = "Senior" if "senior" in title_words.lower() else "Subordinated" if "subordinated" in title_words.lower() else ""
        results.append(ExtractedTranche(
            name=name,
            currency="USD",
            issue_size=size,
            coupon_rate=coupon,
            maturity_year=year,
            seniority=seniority,
            evidence_quote=_compact(match.group(0)),
        ))
    return results


def _parse_usd_amount(value: str) -> Decimal:
    cleaned = value.lower().replace("$", "").replace(",", "").strip()
    multiplier = Decimal("1")
    if cleaned.endswith("million"):
        cleaned, multiplier = cleaned.removesuffix("million").strip(), Decimal("1000000")
    elif cleaned.endswith("billion"):
        cleaned, multiplier = cleaned.removesuffix("billion").strip(), Decimal("1000000000")
    return Decimal(cleaned) * multiplier


def _compact(value: str) -> str:
    return " ".join(value.split())
