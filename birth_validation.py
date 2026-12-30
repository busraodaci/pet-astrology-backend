"""
Shared birth-date checks for request models (B3-07).

Every endpoint that takes a person's (or an owner's) birth date uses these, so
the rules can't drift apart between routes:

  * YYYY-MM-DD (a longer ISO timestamp is accepted where the route allows it),
    a real calendar day (no Feb 31), year 1800–2200 (ephemeris range);
  * not in the future. "Today" is the latest calendar day anywhere on Earth
    (UTC+14), so a birth today in any timezone passes.

Violations raise ValueError inside pydantic validators → 422 invalid_input,
before the reading pass is even looked at for binding (reading_pass.py).
"""

import re
from datetime import date, datetime, timedelta, timezone
from typing import Optional

_DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}")
_DATE_EXACT = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def latest_birth_day() -> date:
    return (datetime.now(timezone.utc) + timedelta(hours=14)).date()


def valid_birth_date(v: str, exact: bool = False) -> str:
    if not isinstance(v, str) or not (_DATE_EXACT if exact else _DATE_PREFIX).match(v):
        raise ValueError("birth_date must be YYYY-MM-DD")
    d = date.fromisoformat(v[:10])
    if not (1800 <= d.year <= 2200):
        raise ValueError("birth_date out of range")
    return v


def not_future(v: str) -> str:
    if date.fromisoformat(v[:10]) > latest_birth_day():
        raise ValueError("birth_date is in the future")
    return v


def past_birth_date(v: str) -> str:
    """Format + range + not in the future (required field)."""
    return not_future(valid_birth_date(v))


def optional_past_birth_date(v: Optional[str]) -> Optional[str]:
    """Same for an optional field: None / "" stay as they are."""
    if v is None or v == "":
        return v
    return past_birth_date(v)
