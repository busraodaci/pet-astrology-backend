"""
Life Cycles — Saturn returns, squares, oppositions, Jupiter returns and the
Lunar Nodal return (~18.6 years). These are the "test and ripening" beats of
a life — when the world tends to ask "have you grown into what you said
you would?"

Dates come from the ephemeris (Swiss Ephemeris, built-in Moshier model, the
same engine as astro_calculator), not from mean periods: each event is the
moment the transiting planet reaches the exact angle to its natal position
(R2-21; mean periods were off by up to ~11 months). Slow planets turn
retrograde, so one event can be exact two or three times — every exact
crossing is listed in `passes`, and `date` is the first of them. Dates are
local calendar days (birth `timezone_offset`, hours east of UTC; default 0).

Search: each event is looked for in a window around its mean-motion
estimate (Saturn ±700 d, Jupiter ±300 d, True Node ±90 d — larger than the
eccentricity + retrograde-loop spread), sampled every few days, and every
sign change of the angular distance to the target is refined by bisection
(~1 minute). ~6,000 ephemeris calls per birth, cached per (date, time, tz).

Birth time barely matters here (Saturn moves ~2′ a day, the True Node a few
arc-minutes): without a time, local noon is used (`time_known=False`).
"""

import copy
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Dict, List, Optional, Tuple, Union

import swisseph as swe

from i18n import current_lang
from locales import localized

# Mean periods in days — only used to centre the ephemeris search windows.
SATURN_DAYS = 29.4571 * 365.2422
JUPITER_DAYS = 11.862 * 365.2422
NODAL_DAYS = 18.6129 * 365.2422
HORIZON_YEARS = 90.0

_FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED


# ─── Event templates ─────────────────────────────────────────────────
# Each event has a phase, a short label, and a "voice" paragraph the
# front-end can render verbatim.

SATURN_PHASES = {
    "conjunction": {
        "label": "Saturn Return",
        "tone": "threshold/integration",
        "voice": (
            "Saturn returns to where it was when you were born. The world asks "
            "you to integrate what you have actually become — career, "
            "commitments, the structure of your life. What was provisional now "
            "asks for foundation. Many people meet a major life threshold here."
        ),
    },
    "square_first": {
        "label": "Saturn Opening Square",
        "tone": "first threshold",
        "voice": (
            "The first big threshold of your Saturn cycle. The structures you've "
            "built are pressed for honesty. This is constructive friction — "
            "what doesn't bear weight will be re-examined."
        ),
    },
    "opposition": {
        "label": "Saturn Opposition",
        "tone": "midpoint reckoning",
        "voice": (
            "The midpoint between Saturn returns. The seed planted at the last "
            "return now reaches its fullest expression — and reveals what it "
            "isn't. A culminating year, often demanding either commitment or "
            "honest release."
        ),
    },
    "square_last": {
        "label": "Saturn Closing Square",
        "tone": "closing threshold",
        "voice": (
            "The closing threshold before Saturn returns. Old commitments must be "
            "honestly assessed. This is the year to tie up what you intend to "
            "carry forward and let go of what was practice."
        ),
    },
}

JUPITER_PHASE = {
    "label": "Jupiter Return",
    "tone": "expansion / opportunity",
    "voice": (
        "Jupiter returns to its natal position. A 12-year wave of expansion "
        "begins — one of the more generous transits in life. New territory, "
        "new teachers, larger room. The work is to receive without grasping."
    ),
}

NODAL_PHASE = {
    "label": "Nodal Return",
    "tone": "soul reset",
    "voice": (
        "The Lunar Nodes return to their natal positions every ~18.6 years. "
        "A subtle but profound 'soul reset' — the karmic axis re-aligns. Often "
        "marks shifts in vocation, relationship, or inner direction."
    ),
}


# Short "tone" tags shown under each event. The labels and voice paragraphs
# are translated in locales/<lang>/life_cycles.*.json; these tags are short
# enough to keep here.
TONE_TAGS: Dict[str, Dict[str, str]] = {
    "tr": {
        "threshold/integration": "eşik / bütünleşme",
        "first threshold": "ilk eşik",
        "midpoint reckoning": "yolun ortasında hesaplaşma",
        "closing threshold": "kapanış eşiği",
        "expansion / opportunity": "genişleme / fırsat",
        "soul reset": "ruhsal sıfırlanma",
    },
    "ru": {
        "threshold/integration": "порог / интеграция",
        "first threshold": "первый порог",
        "midpoint reckoning": "итоги середины пути",
        "closing threshold": "завершающий порог",
        "expansion / opportunity": "расширение / возможности",
        "soul reset": "перезагрузка души",
    },
    "zh": {
        "threshold/integration": "门槛／整合",
        "first threshold": "第一道门槛",
        "midpoint reckoning": "中途盘点",
        "closing threshold": "收尾的门槛",
        "expansion / opportunity": "扩展／机遇",
        "soul reset": "灵魂重置",
    },
    "cs": {
        "threshold/integration": "práh / integrace",
        "first threshold": "první práh",
        "midpoint reckoning": "bilance v polovině cesty",
        "closing threshold": "závěrečný práh",
        "expansion / opportunity": "rozšíření / příležitost",
        "soul reset": "restart duše",
    },
    "hi": {
        "threshold/integration": "दहलीज़ / एकीकरण",
        "first threshold": "पहली दहलीज़",
        "midpoint reckoning": "आधे रास्ते का हिसाब",
        "closing threshold": "समापन की दहलीज़",
        "expansion / opportunity": "विस्तार / अवसर",
        "soul reset": "आत्मा का रीसेट",
    },
}


def _phase_text(table: Dict, name: str, phase: str = None) -> Dict:
    """label / tone / voice for one event in the request language."""
    lang = current_lang()
    loc = localized(table, "life_cycles", name, lang)
    entry = loc[phase] if phase else loc
    if lang == "en":
        return entry
    tone = entry.get("tone")
    return {**entry, "tone": TONE_TAGS.get(lang, {}).get(tone, tone)}


def _years_between(a: date, b: date) -> float:
    """Calendar years between two dates (decimal)."""
    return (b - a).days / 365.2422


def _format_age(years: float) -> str:
    """Pretty-print an age like 'around age 29'."""
    return f"~age {round(years)}"


# ─── Ephemeris search ────────────────────────────────────────────────

def _lon(body: int, jd: float) -> float:
    return swe.calc_ut(jd, body, _FLAGS)[0][0]


def _wrap(x: float) -> float:
    """Angle folded into (-180, 180]."""
    x = (x + 180.0) % 360.0 - 180.0
    return 180.0 if x == -180.0 else x


def _crossings(body: int, target: float, jd0: float, jd1: float,
               step: float) -> List[Tuple[float, bool]]:
    """Every exact crossing of `target` longitude in [jd0, jd1]:
    [(jd, retrograde_at_crossing), ...] in time order."""
    out: List[Tuple[float, bool]] = []
    t_prev = jd0
    f_prev = _wrap(_lon(body, jd0) - target)
    t = jd0
    while t < jd1:
        t = min(t + step, jd1)
        f = _wrap(_lon(body, t) - target)
        # a real crossing passes through 0, not through the ±180 seam
        if (f_prev <= 0 < f or f_prev >= 0 > f) and abs(f - f_prev) < 90:
            a, b, fa = t_prev, t, f_prev
            for _ in range(24):            # 4-day bracket → < 1 s of time
                m = (a + b) / 2
                fm = _wrap(_lon(body, m) - target)
                if (fa <= 0 < fm) or (fa >= 0 > fm):
                    b = m
                else:
                    a, fa = m, fm
            jd = (a + b) / 2
            speed = swe.calc_ut(jd, body, _FLAGS)[0][3]
            out.append((jd, speed < 0))
        t_prev, f_prev = t, f
    return out


def _local_day(jd: float, tz_hours: float) -> str:
    y, mo, d, h = swe.revjul(jd)
    dt = datetime(y, mo, d, tzinfo=timezone.utc) + timedelta(hours=h + tz_hours)
    return dt.date().isoformat()


# (body, kind, mean period, quarter step, window ±days, sample step)
_BODIES = {
    "saturn": (swe.SATURN, SATURN_DAYS, 700.0, 4.0),
    "jupiter": (swe.JUPITER, JUPITER_DAYS, 300.0, 3.0),
    "node": (swe.TRUE_NODE, NODAL_DAYS, 90.0, 1.0),
}

_SATURN_QUARTERS = {1: "square_first", 2: "opposition", 3: "square_last", 0: "conjunction"}


@lru_cache(maxsize=512)
def _event_skeletons(birth_iso: str, hour: float, tz_hours: float,
                     horizon_years: float = HORIZON_YEARS) -> Tuple:
    """Language-free events for one birth: tuples of
    (kind, phase, cycle_index, first_jd, ((local_date, retrograde), ...))."""
    b = date.fromisoformat(birth_iso)
    jd_birth = swe.julday(b.year, b.month, b.day, hour - tz_hours)
    jd_end = jd_birth + horizon_years * 365.2422
    events = []

    def scan(key, target, centre, kind, phase, cycle):
        body, _, win, step = _BODIES[key]
        lo, hi = max(jd_birth + 30, centre - win), min(jd_end, centre + win)
        if lo >= hi:
            return
        hits = _crossings(body, target, lo, hi, step)
        if hits:
            passes = tuple((_local_day(jd, tz_hours), retro) for jd, retro in hits)
            events.append((kind, phase, cycle, hits[0][0], passes))

    # Saturn: every quarter of the cycle (90° steps ahead of natal Saturn).
    body, period, _, _ = _BODIES["saturn"]
    natal = _lon(body, jd_birth)
    m = 1
    while jd_birth + period * m / 4 - _BODIES["saturn"][2] < jd_end:
        q = m % 4
        phase = _SATURN_QUARTERS[q]
        kind = "saturn_return" if q == 0 else "saturn_phase"
        cycle = m // 4 if q == 0 else m // 4 + 1
        scan("saturn", (natal + 90.0 * q) % 360, jd_birth + period * m / 4, kind, phase, cycle)
        m += 1

    for key, kind in (("jupiter", "jupiter_return"), ("node", "nodal_return")):
        body, period, win, _ = _BODIES[key]
        natal = _lon(body, jd_birth)
        n = 1
        while jd_birth + period * n - win < jd_end:
            scan(key, natal, jd_birth + period * n, kind, "conjunction", n)
            n += 1
    events.sort(key=lambda e: e[3])
    return tuple(events)


def _texts(kind: str, phase: str) -> Dict:
    if kind in ("saturn_return", "saturn_phase"):
        return _phase_text(SATURN_PHASES, "SATURN_PHASES", phase)
    if kind == "jupiter_return":
        return _phase_text(JUPITER_PHASE, "JUPITER_PHASE")
    return _phase_text(NODAL_PHASE, "NODAL_PHASE")


def _parse_hour(birth_time: Optional[str]) -> Optional[float]:
    if not birth_time:
        return None
    try:
        h, mi = str(birth_time).split(":")[:2]
        h, mi = int(h), int(mi)
    except (ValueError, TypeError):
        return None
    if not (0 <= h < 24 and 0 <= mi < 60):
        return None
    return h + mi / 60.0


def life_cycles(birth: Union[date, datetime, str], today: date = None,
                birth_time: Optional[str] = None, timezone_offset: float = 0.0,
                time_known: bool = True) -> Dict:
    """
    Build the full life-cycles payload for a birth date.

    birth_time "HH:MM" (local) is optional; without it, or with
    time_known=False, local noon is used (the slow planets hardly move in a
    day). timezone_offset: hours east of UTC at birth; event days are given
    in that local calendar.

    Returns:
        {
          'birth_date': 'YYYY-MM-DD', 'today': 'YYYY-MM-DD',
          'current_age': 32.6,
          'method': 'ephemeris',
          'past': [...], 'upcoming': [...], 'next': {...} | None,
        }
    Each event: kind, phase, label, tone, voice, date (first exact pass),
    age, cycle_index, passes: [{'date', 'retrograde'}], pass_count.
    An event whose first pass is past but whose last pass is still ahead
    is listed under upcoming (it is still unfolding).
    """
    if isinstance(birth, str):
        birth = datetime.fromisoformat(birth.replace("Z", "+00:00")).date()
    if isinstance(birth, datetime):
        birth = birth.date()
    if today is None:
        today = date.today()
    hour = _parse_hour(birth_time) if time_known else None
    if hour is None:
        hour, time_known = 12.0, False
    tz = float(timezone_offset or 0.0)

    all_events: List[Dict] = []
    for kind, phase, cycle, first_jd, passes in _event_skeletons(birth.isoformat(), hour, tz):
        first = date.fromisoformat(passes[0][0])
        all_events.append({
            "kind": kind,
            "phase": phase,
            **copy.deepcopy(_texts(kind, phase)),
            "date": passes[0][0],
            "age": round(_years_between(birth, first), 1),
            "cycle_index": cycle,
            "passes": [{"date": d, "retrograde": r} for d, r in passes],
            "pass_count": len(passes),
        })

    today_iso = today.isoformat()
    past = [e for e in all_events if e["passes"][-1]["date"] < today_iso]
    upcoming = [e for e in all_events if e["passes"][-1]["date"] >= today_iso]
    next_event = upcoming[0] if upcoming else None

    return {
        "birth_date": birth.isoformat(),
        "today": today_iso,
        "current_age": round(_years_between(birth, today), 2),
        "method": "ephemeris",
        "time_known": time_known,
        "past": past,
        "upcoming": upcoming,
        "next": next_event,
    }
