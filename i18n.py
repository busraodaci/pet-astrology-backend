"""
Language selection for API responses.

The app sends `Accept-Language: en|tr|ru|zh|cs|hi` on every request (see
frontend/src/i18n/LanguageContext.js). Reading modules keep their English
text as the source and look translations up per language; anything not yet
translated falls back to English, so a missing entry never breaks a reading.
"""

from typing import Optional

SUPPORTED = ("en", "tr", "ru", "zh", "cs", "hi")
# Non-standard tags some clients send.
_ALIASES = {"cz": "cs"}
DEFAULT = "en"


def parse_lang(header: Optional[str]) -> str:
    """'tr', 'tr-TR', 'zh-Hans-CN', 'cs-CZ', 'hi-IN', 'ru;q=0.9, en' → a supported code."""
    if not header:
        return DEFAULT
    for part in header.split(","):
        code = part.split(";")[0].strip().lower().replace("_", "-").split("-")[0]
        code = _ALIASES.get(code, code)
        if code in SUPPORTED:
            return code
    return DEFAULT


def get_lang(request) -> str:
    """FastAPI helper: the language a request asked for."""
    return parse_lang(request.headers.get("accept-language"))


def pick(table: dict, lang: str, key, default=None):
    """table[lang][key] with English fallback: table = {'en': {...}, 'tr': {...}}."""
    v = (table.get(lang) or {}).get(key)
    if v is None:
        v = (table.get(DEFAULT) or {}).get(key, default)
    return v


# ── Per-request language ─────────────────────────────────────────────
# Set once per request by LanguageMiddleware; reading modules call
# current_lang() at render time instead of threading a parameter through
# every function. ContextVars are per-task, so concurrent requests in
# different languages never mix.
from contextvars import ContextVar

_lang_var: ContextVar[str] = ContextVar("lang", default=DEFAULT)


def current_lang() -> str:
    return _lang_var.get()


def set_lang(lang: str):
    """For tests / scripts: returns a token for _lang_var.reset()."""
    return _lang_var.set(lang if lang in SUPPORTED else DEFAULT)


class LanguageMiddleware:
    """Pure ASGI middleware: reads Accept-Language into current_lang()."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        header = None
        for k, v in scope.get("headers") or []:
            if k == b"accept-language":
                header = v.decode("latin-1")
                break
        token = _lang_var.set(parse_lang(header))
        try:
            await self.app(scope, receive, send)
        finally:
            _lang_var.reset(token)


def lower(lang: str, text: str) -> str:
    """Language-aware lower-casing. Turkish has dotted/dotless i:
    'I' → 'ı' and 'İ' → 'i' (str.lower() would give 'i' and 'i̇')."""
    if not text:
        return text
    if lang == "tr":
        text = text.replace("I", "ı").replace("İ", "i")
    return text.lower()


# ── Sentence punctuation ──────────────────────────────────────────────
# Hindi ends sentences with the danda "।", Chinese with "。".
FULL_STOP = {"zh": "。", "hi": "।"}
_STOPS = ".。।"


def full_stop(lang: str) -> str:
    return FULL_STOP.get(lang, ".")


def strip_stop(text: str) -> str:
    """Drop a trailing full stop in any script: 'x.' / 'x。' / 'x।' → 'x'."""
    return (text or "").rstrip().rstrip(_STOPS).rstrip()


def end_sentence(lang: str, text: str) -> str:
    """Make sure `text` ends with a sentence mark (never doubled)."""
    t = (text or "").rstrip()
    if not t or t[-1] in _STOPS + "!?…»“”\"'）)":
        return t
    return t + full_stop(lang)
