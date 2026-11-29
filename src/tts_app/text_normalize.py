"""Conservative normalization of Vietnamese text before synthesis.

Numbers, dates, times and a few common units/abbreviations are read out as
words. English words and code-switched phrases are left untouched.
"""
from __future__ import annotations

import re

_ONES = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")

_ABBREVIATIONS = {
    "kg": "kilôgam",
    "km": "kilômét",
    "cm": "xăngtimét",
    "mm": "milimét",
    "ts": "tiến sĩ",
    "gs": "giáo sư",
    "bs": "bác sĩ",
    "tv": "ti vi",
    "đ": "đồng",
}

_DATE_RE = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")
_TIME_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_CURRENCY_RE = re.compile(r"(?<=\d)\s*đ\b", re.IGNORECASE)
_UNIT_NUMBER_RE = re.compile(r"(?<![\w.])(\d+)(kg|km|cm|mm)\b", re.IGNORECASE)
_NUMBER_RE = re.compile(r"(?<![\w.])\d[\d.]*(?![\w.])")
_ABBREV_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _ABBREVIATIONS) + r")\b",
    re.IGNORECASE,
)


def _under_100(n: int) -> str:
    tens, ones = divmod(n, 10)
    if tens == 0:
        return _ONES[ones]
    head = "mười" if tens == 1 else f"{_ONES[tens]} mươi"
    if ones == 0:
        return head
    if ones == 1 and tens > 1:
        return f"{head} mốt"
    if ones == 5:
        return f"{head} lăm"
    return f"{head} {_ONES[ones]}"


def _under_1000(n: int) -> str:
    hundreds, rest = divmod(n, 100)
    if hundreds == 0:
        return _under_100(rest)
    head = f"{_ONES[hundreds]} trăm"
    if rest == 0:
        return head
    if rest < 10:
        return f"{head} lẻ {_ONES[rest]}"
    return f"{head} {_under_100(rest)}"


def number_to_words(value: int) -> str:
    """Read a non-negative integer the way a Vietnamese speaker would."""
    if value < 0:
        return f"âm {number_to_words(-value)}"
    if value < 1000:
        return _under_1000(value)
    parts: list[str] = []
    for scale, name in (
        (1_000_000_000, "tỷ"),
        (1_000_000, "triệu"),
        (1_000, "nghìn"),
        (1, ""),
    ):
        part, value = divmod(value, scale)
        if part:
            parts.append(f"{_under_1000(part)} {name}".strip())
    return " ".join(parts)


def _expand_number(match: re.Match[str]) -> str:
    token = match.group(0)
    if "." not in token:
        return number_to_words(int(token))
    groups = token.split(".")
    if all(len(group) == 3 for group in groups[1:]):
        return number_to_words(int(token.replace(".", "")))
    if len(groups) == 2 and len(groups[1]) in (1, 2):
        whole, frac = groups
        digits = " ".join(_ONES[int(d)] for d in frac)
        return f"{number_to_words(int(whole))} phẩy {digits}"
    return token


def _expand_date(match: re.Match[str]) -> str:
    day, month, year = match.groups()
    return (
        f"{number_to_words(int(day))} tháng {number_to_words(int(month))} "
        f"năm {number_to_words(int(year))}"
    )


def _expand_time(match: re.Match[str]) -> str:
    hour, minute = match.groups()
    text = f"{number_to_words(int(hour))} giờ"
    if int(minute):
        text += f" {number_to_words(int(minute))}"
    return text


def _expand_unit_number(match: re.Match[str]) -> str:
    value, unit = match.groups()
    return f"{number_to_words(int(value))} {_ABBREVIATIONS[unit.lower()]}"


def _expand_abbreviation(match: re.Match[str]) -> str:
    return _ABBREVIATIONS[match.group(0).lower()]


def normalize(text: str) -> str:
    """Expand numbers/dates/units, preserving English code-switched text."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""
    text = _DATE_RE.sub(_expand_date, text)
    text = _TIME_RE.sub(_expand_time, text)
    text = _CURRENCY_RE.sub(" đồng", text)
    text = _UNIT_NUMBER_RE.sub(_expand_unit_number, text)
    text = _NUMBER_RE.sub(_expand_number, text)
    text = _ABBREV_RE.sub(_expand_abbreviation, text)
    return re.sub(r"\s+", " ", text).strip()
