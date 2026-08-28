"""Station string parsing with a discriminated result so callers can never
silently coerce an ambiguous or unparseable input (D-09, D-10, D-11, D-12).

Grammar order (first match wins), sourced from RESEARCH Pattern 1 and
PITFALLS.md "Station parsing":
  Km-plus       Km30+087, Km30+763,93
  Km-compact    Km30087, Km30103.11   (5-6 digits)
  bare-compact  30763.93              (5-6 digits)
  bare-ambiguous 30.087               (1-3 digits + decimal -> Ambiguous)
  bare-int      30                     (metres)
  peg           30-NC27, 30-31        (NamedPeg, never invents a metre)
"""

import re
from dataclasses import dataclass
from decimal import Decimal

_KM_PLUS = re.compile(r"^Km\s*(\d+)\s*\+\s*(\d+)([.,]\d+)?$", re.I)
_KM_COMPACT = re.compile(r"^Km\s*(\d{5,6})([.,]\d+)?$", re.I)
_BARE_COMPACT = re.compile(r"^(\d{5,6})([.,]\d+)?$")
_BARE_AMBIG = re.compile(r"^(\d{1,3})([.,]\d+)$")
_BARE_INT = re.compile(r"^(\d+)$")
_PEG = re.compile(r"^(\d+)-NC\d+$|^(\d+)-(\d+)$")


@dataclass(frozen=True)
class Station:
    original: str
    metres: Decimal
    canonical_id: str  # str(metres) — shared across spellings (D-12)


@dataclass(frozen=True)
class Ambiguous:
    original: str
    interpretations: list[Station]


@dataclass(frozen=True)
class NamedPeg:
    original: str
    label: str  # requires an explicit numeric value (D-11)


@dataclass(frozen=True)
class Unparseable:
    original: str
    reason: str


def _dec(s: str) -> Decimal:
    """Vietnamese comma-decimal to Decimal. Never builtin float()."""
    return Decimal(s.replace(",", "."))


def parse_station(text: str) -> Station | Ambiguous | NamedPeg | Unparseable:
    s = text.strip()

    m = _KM_PLUS.match(s)
    if m:
        km, m_part, dec = m.groups()
        metres = _dec(km) * 1000 + _dec(m_part + (dec or ""))
        return Station(s, metres, str(metres))

    m = _KM_COMPACT.match(s)
    if m:
        digits, dec = m.groups()
        metres = _dec(digits + (dec or ""))
        return Station(s, metres, str(metres))

    m = _BARE_COMPACT.match(s)
    if m:
        digits, dec = m.groups()
        metres = _dec(digits + (dec or ""))
        return Station(s, metres, str(metres))

    m = _BARE_AMBIG.match(s)
    if m:
        digits, dec = m.groups()
        decimal_m = _dec(digits + dec)  # 30.087 m
        compact = _dec(digits) * 1000 + _dec(dec[1:])  # "30+087" -> 30087 m
        return Ambiguous(
            s,
            [Station(s, decimal_m, str(decimal_m)), Station(s, compact, str(compact))],
        )

    m = _BARE_INT.match(s)
    if m:
        metres = _dec(m.group(1))
        return Station(s, metres, str(metres))

    if _PEG.match(s):
        return NamedPeg(s, s)

    return Unparseable(s, "no station grammar matched")
