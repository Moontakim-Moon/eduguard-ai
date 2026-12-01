"""Turn human-readable option names in uploaded files into dataset codes.

Batch files may contain, for every category or yes/no column:
* the dataset code (for example Course = 12), or
* the English option name (Course = "Nursing"), or
* the Bangla option name (Course = "নার্সিং").

Matching ignores upper/lower case, repeated spaces, different dash characters and
Bangla digits. Codes keep working, so older files remain valid. Option names are
unique within each column (checked by a unit test), so every name maps to exactly
one code.
"""

from __future__ import annotations

import difflib
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..ml import labels
from .inputs import BY_FEATURE, BY_KEY, FIELDS, Field

_TRANSLATIONS = Path(__file__).resolve().parents[1] / "translations"
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_DASHES = re.compile(r"\s*[\-‐‑‒–—―−]\s*")
_SPACES = re.compile(r"\s+")
_NUMBER = re.compile(r"^\d+(\.0+)?$")

# Extra words accepted for yes/no columns (besides each column's own translated labels)
_GENERIC_YES = ("1", "yes", "y", "true", "হ্যাঁ", "হ্যা", "হাঁ")
_GENERIC_NO = ("0", "no", "n", "false", "না")
_ATTENDANCE_YES = ("1", "day", "daytime", "day time", "দিন", "দিনের বেলা", "দিনের ক্লাস")
_ATTENDANCE_NO = ("0", "evening", "night", "সন্ধ্যা", "সন্ধ্যার ক্লাস")


def normalize(text: Any) -> str:
    """Canonical form used for matching: no case, single spaces, one dash style, Western digits."""
    value = "" if text is None else str(text)
    value = value.translate(_BN_DIGITS).replace(" ", " ")
    value = _DASHES.sub("-", value.strip())
    return _SPACES.sub(" ", value).casefold()


def _field(field: Field | str) -> Field:
    if isinstance(field, Field):
        return field
    return BY_KEY.get(field) or BY_FEATURE[field]


@lru_cache(maxsize=None)
def _binary_words(key: str) -> tuple[dict[str, int], tuple[str, str], tuple[str, str]]:
    """(normalized word -> 0/1, (yes_en, no_en), (yes_bn, no_bn)) for a yes/no column."""
    catalogs = {lang: json.loads((_TRANSLATIONS / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "bn")}
    own = {lang: (catalogs[lang]["fields"][key]["yes"], catalogs[lang]["fields"][key]["no"]) for lang in ("en", "bn")}
    yes_words = list(_ATTENDANCE_YES if key == "attendance" else _GENERIC_YES)
    no_words = list(_ATTENDANCE_NO if key == "attendance" else _GENERIC_NO)
    yes_words += [own["en"][0], own["bn"][0]]
    no_words += [own["en"][1], own["bn"][1]]
    mapping = {normalize(w): 1 for w in yes_words}
    mapping.update({normalize(w): 0 for w in no_words})
    return mapping, own["en"], own["bn"]


@lru_cache(maxsize=None)
def _category_words(feature: str) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for code, _uci, en, bn in labels.CATEGORY_LABELS[feature]:
        mapping[normalize(en)] = code
        mapping[normalize(bn)] = code
    return mapping


def resolve(field: Field | str, raw: Any) -> Any:
    """Return the code for a category/yes-no cell, None if it matches nothing.

    Empty cells and numeric columns are returned unchanged so that the normal
    validation reports them (for example "This field is required").
    """
    f = _field(field)
    if f.kind not in ("category", "binary"):
        return raw
    text = normalize(raw)
    if text == "":
        return raw
    if f.kind == "binary":
        return _binary_words(f.key)[0].get(text)
    if _NUMBER.match(text):
        code = int(float(text))
        return code if code in labels.valid_codes(f.feature) else None
    return _category_words(f.feature).get(text)


def option_labels(field: Field | str, lang: str) -> list[str]:
    """Valid option names for a column in one language (in the order shown to users)."""
    f = _field(field)
    if f.kind == "binary":
        _, en, bn = _binary_words(f.key)
        return list(bn if lang == "bn" else en)
    if f.kind == "category":
        return [text for _code, text in labels.options(f.feature, lang)]
    return []


def _shared_prefix(a: str, b: str) -> int:
    count = 0
    for x, y in zip(a, b):
        if x != y:
            break
        count += 1
    return count


def suggest(field: Field | str, raw: Any, lang: str, n: int = 3) -> list[str]:
    """Closest valid option names for an unrecognised value (empty list if none are close)."""
    f = _field(field)
    if f.kind == "binary":
        return option_labels(f, lang)
    if f.kind != "category":
        return []
    query = normalize(raw)
    if not query or _NUMBER.match(query):
        return []
    scored: list[tuple[float, float, str]] = []
    for _code, _uci, en, bn in labels.CATEGORY_LABELS[f.feature]:
        display = bn if lang == "bn" else en
        best = 0.0   # match quality (whole name, a single word, or contained text)
        whole = 0.0  # similarity to the whole name, used to rank equally good matches
        for candidate in (en, bn):
            norm = normalize(candidate)
            full_ratio = difflib.SequenceMatcher(None, query, norm).ratio()
            whole = max(whole, full_ratio)
            words = [w for w in re.split(r"[\s\-/(),]+", norm) if len(w) > 2]
            word_ratio = max([difflib.SequenceMatcher(None, query, w).ratio() for w in words] or [0.0])
            score = max(full_ratio if full_ratio >= 0.6 else 0.0, word_ratio if word_ratio >= 0.75 else 0.0)
            if len(query) >= 3 and query in norm:
                score = max(score, 0.75)
            if len(query) >= 4 and any(_shared_prefix(query, w) >= max(4, int(0.7 * len(query))) for w in words):
                score = max(score, 0.75)  # same word stem, e.g. "nurse" / "nursing"
            best = max(best, score)
        if best > 0:
            scored.append((best, whole, display))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    return [display for _score, _whole, display in scored[:n]]


def readable(field: Field | str, code: Any, lang: str) -> str:
    """Option name for a code (used for example rows and the Excel template)."""
    f = _field(field)
    if f.kind == "binary":
        _, en, bn = _binary_words(f.key)
        pair = bn if lang == "bn" else en
        return pair[0] if int(code) == 1 else pair[1]
    if f.kind == "category":
        return labels.label(f.feature, int(code), lang)
    return str(code)


CATEGORY_AND_BINARY = tuple(f for f in FIELDS if f.kind in ("category", "binary"))
