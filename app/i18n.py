"""English / Bangla interface translations.

All interface text lives in app/translations/en.json and bn.json (same keys). User data
(student references, notes, file names) is never translated.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import g, request

LANGS = ("en", "bn")
DEFAULT_LANG = "en"
_DIR = Path(__file__).with_name("translations")
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_catalogs: dict[str, dict[str, Any]] = {}


def catalog(lang: str) -> dict[str, Any]:
    if lang not in _catalogs:
        _catalogs[lang] = json.loads((_DIR / f"{lang}.json").read_text(encoding="utf-8"))
    return _catalogs[lang]


def flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in tree.items():
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(flatten(value, full))
        else:
            out[full] = value
    return out


def _lookup(lang: str, key: str) -> str | None:
    node: Any = catalog(lang)
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


def current_lang() -> str:
    return getattr(g, "lang", DEFAULT_LANG)


def translate(key: str, lang: str | None = None, **kwargs: Any) -> str:
    lang = lang or current_lang()
    text = _lookup(lang, key) or _lookup(DEFAULT_LANG, key) or key
    if kwargs:
        if lang == "bn":
            kwargs = {k: digits(v, "bn") if isinstance(v, (int, float)) else v for k, v in kwargs.items()}
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def digits(value: Any, lang: str | None = None) -> str:
    text = str(value)
    return text.translate(_BN_DIGITS) if (lang or current_lang()) == "bn" else text


def pct(value: float, decimals: int = 0, lang: str | None = None) -> str:
    return digits(f"{value * 100:.{decimals}f}%", lang)


def resolve_lang(user_lang: str | None) -> str:
    if user_lang in LANGS:
        return user_lang
    cookie = request.cookies.get("lang")
    if cookie in LANGS:
        return cookie
    best = request.accept_languages.best_match(LANGS)
    return best or DEFAULT_LANG
