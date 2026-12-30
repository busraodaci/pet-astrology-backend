"""
Logs never carry personal data (birth data, names, coordinates, emails).

Code paths already log only types, ids and counts. This formatter is the
safety net for what they can't control (exception messages from libraries,
tracebacks, third-party loggers): the FINAL formatted line is scrubbed of
anything that looks like a date, a clock time, a coordinate/offset or an
email address before it is written.

    install()   # once, at startup (server.py)

Redaction is regex-based and cheap (a handful of compiled patterns on lines
that are already rare: warnings, errors, access log lines without bodies).
The log timestamp itself is produced by the formatter and is kept.
"""

import logging
import re

_PATTERNS = (
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "<email>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b"), "<ip>"),
    (re.compile(r"\b[0-9a-fA-F]{1,4}(?::[0-9a-fA-F]{0,4}){3,7}\b"), "<ip>"),
    (re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}(?:[T ][\d:.]+)?(?:Z|[+-]\d{2}:?\d{2})?\b"), "<date>"),
    (re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"), "<date>"),
    (re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b"), "<time>"),
    (re.compile(r"(?<![\w.])-?\d{1,3}\.\d{2,}\b"), "<num>"),
)


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text


class RedactingFormatter(logging.Formatter):
    """Wraps another formatter (uvicorn's coloured/access ones included) and
    scrubs its output. The leading timestamp, when present, is kept."""

    def __init__(self, inner: logging.Formatter = None):
        super().__init__(FORMAT)
        self.inner = inner or logging.Formatter(FORMAT)

    def format(self, record: logging.LogRecord) -> str:
        line = self.inner.format(record)
        if self.inner.usesTime():
            head = self.inner.formatTime(record, self.inner.datefmt)
            if line.startswith(head):
                return head + redact(line[len(head):])
        return redact(line)


FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


def install(level: int = logging.INFO) -> None:
    """Scrub every handler of the root logger and of uvicorn's loggers."""
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    root.setLevel(level)
    for name in ("", "uvicorn", "uvicorn.error", "uvicorn.access"):
        for handler in logging.getLogger(name).handlers:
            if not isinstance(handler.formatter, RedactingFormatter):
                handler.setFormatter(RedactingFormatter(handler.formatter))
