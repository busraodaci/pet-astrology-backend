"""
Translated overlays for the reading libraries.

English stays the source of truth inside each module (e.g.
planet_in_sign.INTERPRETATIONS). For every other language there is a JSON
file  locales/<lang>/<module>.<TABLE>.json  holding ONLY the display text, in
the same tree shape:

    dict keys   → same keys as strings (int 3 → "3", tuple ("Moon","Square","Sun")
                  → "Moon|Square|Sun")
    lists       → same length; null keeps the English item
    leaves      → translated strings

`localized(table, "planet_in_sign", "INTERPRETATIONS", "tr")` returns a deep
copy of the English table with those strings swapped in. Anything missing
stays English, so a partial translation can never break a reading.

The English skeletons are produced by  scripts/i18n_extract.py.
"""

import copy
import json
import os
from functools import lru_cache
from typing import Any

from i18n import DEFAULT

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")


def _skey(k: Any) -> str:
    if isinstance(k, tuple):
        return "|".join(str(x) for x in k)
    return str(k)


@lru_cache(maxsize=None)
def _load(lang: str, module: str, table: str):
    path = os.path.join(_DIR, lang, f"{module}.{table}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _overlay(src: Any, tr: Any) -> Any:
    if tr is None:
        return src
    if isinstance(src, dict) and isinstance(tr, dict):
        out = dict(src)
        for k, v in src.items():
            t = tr.get(_skey(k))
            if t is not None:
                out[k] = _overlay(v, t)
        return out
    if isinstance(src, (list, tuple)) and isinstance(tr, list):
        items = [
            _overlay(v, tr[i]) if i < len(tr) else v
            for i, v in enumerate(src)
        ]
        return type(src)(items) if isinstance(src, tuple) else items
    if isinstance(src, str) and isinstance(tr, str) and tr.strip():
        return tr
    return src


_cache: dict = {}


def localized(table: Any, module: str, name: str, lang: str) -> Any:
    """The English `table` with `lang` text swapped in (cached per language)."""
    if not lang or lang == DEFAULT:
        return table
    key = (module, name, lang)
    if key not in _cache:
        _cache[key] = _overlay(copy.deepcopy(table), _load(lang, module, name))
    return _cache[key]
