"""
Transit Chart calculations.

A "transit chart" places the *current* planetary positions for a target moment
against a person's *natal* chart, then identifies the aspects formed between
the two sets of placements:

    "What's happening for me astrologically right now?"
    "When does the Saturn transit I'm in start, peak and end?"

Pure pyswisseph math (Moshier ephemeris, same as astro_calculator), no AI,
no network.

Ranking follows the usual practice of transit literature (R. Hand, Planets in
Transit; S. Forrest): what matters most is a SLOW planet touching a PERSONAL
point. Each aspect's `weight` = transit-planet weight × natal-point weight ×
closeness, so Pluto/Saturn to the Sun outranks Mercury to Mars at the same orb.

Slow transits (Jupiter … Pluto, North Node) carry a `window` — the start,
exact hit(s) and end of the current pass through orb, retrograde 2nd/3rd hits
included — found by sampling the transit planet's longitude and refining
each crossing by bisection.

Public API:
    get_transit_positions(target_date)         → dict of planet → position
    calculate_transit_chart(natal_chart, ...)  → full transit chart payload
"""

from datetime import datetime, timezone as _tz
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import swisseph as swe

from astro_calculator import (
    PLANETS,
    calculate_planet_position,
    get_sign_from_longitude,
)
from i18n import current_lang

# ─────────────────────────────────────────────────────────────────────
# Orbs. Transits use tighter orbs than natal charts: the transit body moves
# and the interest is the active window, not years of faint influence.
# Slow planets are capped further (Hand / most desktop software use 1–3° for
# outer-planet transits); a 5° Pluto orb would span ~5 years.
# Format: aspect_name → (target_angle_in_degrees, orb_in_degrees)
# ─────────────────────────────────────────────────────────────────────
TRANSIT_ASPECTS: Dict[str, Tuple[float, float]] = {
    "Conjunction":     (0,   5.0),
    "Opposition":      (180, 5.0),
    "Trine":           (120, 4.0),
    "Square":          (90,  4.0),
    "Sextile":         (60,  3.0),
    "Quincunx":        (150, 2.0),
    "Semisextile":     (30,  1.5),
    "Semisquare":      (45,  1.5),
    "Sesquiquadrate":  (135, 1.5),
}

SLOW_ORB_CAP: Dict[str, float] = {
    "Jupiter": 3.0, "Saturn": 3.0,
    "Uranus": 2.0, "Neptune": 2.0, "Pluto": 2.0,
    "North Node": 2.0,
}

# Internal classification used by the app for colours / counts. "challenging"
# stays as the internal value because the frontend compares it; it is never
# shown — users see `nature_label` ("growth point").
ASPECT_NATURE: Dict[str, str] = {
    "Conjunction":    "neutral",   # depends on planets involved
    "Opposition":     "challenging",
    "Trine":          "harmonious",
    "Square":         "challenging",
    "Sextile":        "harmonious",
    "Quincunx":       "challenging",
    "Semisextile":    "neutral",
    "Semisquare":     "challenging",
    "Sesquiquadrate": "challenging",
}

NATURE_LABEL: Dict[str, Dict[str, str]] = {
    "en": {"harmonious": "flow", "challenging": "growth point", "neutral": "emphasis"},
    "tr": {"harmonious": "akış", "challenging": "gelişim noktası", "neutral": "vurgu"},
    "ru": {"harmonious": "поток", "challenging": "точка роста", "neutral": "акцент"},
    "zh": {"harmonious": "顺流", "challenging": "成长点", "neutral": "强调"},
    "cs": {"harmonious": "plynutí", "challenging": "bod růstu", "neutral": "důraz"},
    "hi": {"harmonious": "प्रवाह", "challenging": "विकास बिंदु", "neutral": "ज़ोर"},
}

# Shown when the birth time is unknown (pets, or a person without a time).
NO_TIME_NOTE: Dict[str, str] = {
    "en": ("Birth time unknown: houses, Ascendant and Midheaven are left out, and so "
           "are transits to the natal Moon — on a birth day the Moon moves about 13°, "
           "more than a transit orb, so its exact position isn't known."),
    "tr": ("Doğum saati bilinmiyor: evler, Yükselen ve Tepe Noktası (MC) gösterilmiyor; "
           "natal Ay'a gelen transitler de gösterilmiyor — Ay bir günde yaklaşık 13° "
           "ilerler, bu da bir transit orbundan fazladır, yani tam konumu bilinemez."),
    "ru": ("Время рождения неизвестно: дома, Асцендент и MC не показаны, как и транзиты "
           "к натальной Луне — за день рождения Луна проходит около 13°, больше орбиса "
           "транзита, поэтому её точное положение неизвестно."),
    "zh": ("出生时间未知：不显示宫位、上升点和天顶，也不显示对本命月亮的行运——"
           "月亮一天大约移动13°，超过行运的容许度，因此无法确定它的准确位置。"),
    "cs": ("Čas narození není známý: domy, Ascendent a Medium coeli (MC) nejsou zobrazeny, "
           "stejně jako tranzity k natálnímu Měsíci — během dne narození urazí Měsíc asi 13°, "
           "víc než orbis tranzitu, takže jeho přesná poloha není známá."),
    "hi": ("जन्म का समय अज्ञात है: भाव, लग्न और मध्याकाश (MC) नहीं दिखाए गए हैं, और न ही "
           "जन्म कुंडली के चंद्रमा पर गोचर — जन्म के दिन चंद्रमा लगभग 13° चलता है, जो गोचर के "
           "ऑर्ब से ज़्यादा है, इसलिए उसकी सटीक स्थिति ज्ञात नहीं है।"),
}

# How long a transit planet stays on a point: Moon hours, inner planets
# days, outer planets months to years.
PLANET_WEIGHT: Dict[str, float] = {
    "Moon":       0.4,
    "Mercury":    0.5,
    "Venus":      0.5,
    "Sun":        0.6,
    "Mars":       0.7,
    "Jupiter":    0.85,
    "Saturn":     0.95,
    "Uranus":     1.0,
    "Neptune":    1.0,
    "Pluto":      1.0,
    "North Node": 0.7,
}

# How personal the natal point is (lights and angles first; generational
# planets, shared by everyone born within years, last).
NATAL_WEIGHT: Dict[str, float] = {
    "Sun": 1.0, "Moon": 1.0, "Ascendant": 1.0, "Midheaven": 1.0,
    "Mercury": 0.9, "Venus": 0.9, "Mars": 0.9,
    "Jupiter": 0.7, "Saturn": 0.7,
    "North Node": 0.6, "South Node": 0.6,
    "Uranus": 0.5, "Neptune": 0.5, "Pluto": 0.5,
}

ANGLES = ("Ascendant", "Midheaven")

# Window search: (sample step in days, half-span in days) per slow planet.
# Spans cover the longest realistic in-orb pass with the capped orbs
# (Pluto ~2 years, Neptune ~2.5 years incl. retrograde loops).
_WINDOW_SAMPLING: Dict[str, Tuple[int, int]] = {
    "Jupiter": (2, 400), "Saturn": (3, 800),
    "Uranus": (5, 1100), "Neptune": (5, 1300), "Pluto": (5, 1500),
    "North Node": (3, 500),
}
_FLAGS = swe.FLG_MOSEPH

# The true node wobbles: its daily motion turns direct and retrograde several
# times a month around a mean retrograde drift of ~3'/day, so the momentary
# speed says nothing about whether the contact is building or fading. Its
# phase is read from the window instead: an exact date still ahead →
# applying, every exact date behind → separating.
WINDOW_PHASE = frozenset(("North Node",))


def window_phase(window: Optional[Dict], today_iso: str, fallback: Optional[str]) -> Optional[str]:
    if not window or not window.get("exact"):
        return fallback if window is None else None
    return "applying" if any(e >= today_iso for e in window["exact"]) else "separating"


# ─────────────────────────────────────────────────────────────────────
# Position helpers
# ─────────────────────────────────────────────────────────────────────

def _date_to_julian(target_date: datetime) -> float:
    """Convert a Python datetime (any tz) to Julian Day in UT."""
    if target_date.tzinfo is None:
        # Treat naive datetimes as UTC to keep the math unambiguous.
        target_date = target_date.replace(tzinfo=_tz.utc)
    utc_dt = target_date.astimezone(_tz.utc)
    return swe.julday(
        utc_dt.year,
        utc_dt.month,
        utc_dt.day,
        utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0,
    )


def get_transit_positions(target_date: Optional[datetime] = None) -> Dict[str, Dict]:
    """Position of every tracked planet at `target_date` (default: now)."""
    if target_date is None:
        target_date = datetime.now(_tz.utc)
    return _positions_at(round(_date_to_julian(target_date), 5))


@lru_cache(maxsize=256)
def _positions_cached(jd: float) -> Dict[str, Dict]:
    import logging
    log = logging.getLogger(__name__)
    positions: Dict[str, Dict] = {}
    for planet_name, planet_id in PLANETS.items():
        try:
            positions[planet_name] = calculate_planet_position(planet_id, jd)
        except Exception as e:  # pragma: no cover - missing ephemeris body
            log.warning("Skipping %s in transits: %s", planet_name, e)
    return positions


def _positions_at(jd: float) -> Dict[str, Dict]:
    # Copy so callers can't mutate the cached dicts.
    return {k: dict(v) for k, v in _positions_cached(jd).items()}


def _lon(planet: str, jd: float) -> float:
    return swe.calc_ut(jd, PLANETS[planet], _FLAGS)[0][0]


def _wrap(d: float) -> float:
    """Fold an angle difference into (-180, 180]."""
    d = (d + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def _iso(jd: float) -> str:
    y, m, d, _h = swe.revjul(jd)
    return f"{y:04d}-{m:02d}-{d:02d}"


@lru_cache(maxsize=32)
def _series(planet: str, center_day: int) -> Tuple[Tuple[float, ...], Tuple[float, ...]]:
    """Sampled longitudes of a slow planet around a day (cached per day)."""
    step, span = _WINDOW_SAMPLING[planet]
    jds = tuple(float(center_day + k * step) for k in range(-(span // step), span // step + 1))
    return jds, tuple(_lon(planet, jd) for jd in jds)


def _bisect(fn, a: float, b: float, iters: int = 16) -> float:
    """Root of fn between a and b (fn(a), fn(b) of opposite sign)."""
    fa = fn(a)
    for _ in range(iters):
        m = (a + b) / 2
        fm = fn(m)
        if (fm <= 0) == (fa <= 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


@lru_cache(maxsize=2048)
def _window(planet: str, target: float, orb: float, center_day: int) -> Optional[Dict]:
    """Start / exact hits / end of the pass through orb that contains
    `center_day` (UT dates). start or end is None when beyond the search span."""
    jds, lons = _series(planet, center_day)
    vals = [_wrap(l - target) for l in lons]
    inorb = [abs(v) <= orb for v in vals]
    i0 = min(range(len(jds)), key=lambda k: abs(jds[k] - center_day))
    if not inorb[i0]:
        near = [k for k in (i0 - 1, i0 + 1) if 0 <= k < len(jds) and inorb[k]]
        if not near:
            return None
        i0 = near[0]
    lo = hi = i0
    while lo > 0 and inorb[lo - 1]:
        lo -= 1
    while hi < len(jds) - 1 and inorb[hi + 1]:
        hi += 1

    def edge(jd):  # >0 outside orb
        return abs(_wrap(_lon(planet, jd) - target)) - orb

    def diff(jd):
        return _wrap(_lon(planet, jd) - target)

    start = None if lo == 0 else _bisect(edge, jds[lo - 1], jds[lo])
    end = None if hi == len(jds) - 1 else _bisect(edge, jds[hi], jds[hi + 1])
    exact = []
    for k in range(max(lo - 1, 0), min(hi + 1, len(jds) - 1)):
        a, b = vals[k], vals[k + 1]
        if a == 0:
            exact.append(jds[k])
        elif a * b < 0 and abs(a - b) < 90:
            exact.append(_bisect(diff, jds[k], jds[k + 1]))
    # Closest approach of the pass (sample resolution): the peak even when a
    # station turns the planet back before it perfects.
    k_min = min(range(lo, hi + 1), key=lambda k: abs(vals[k]))
    return {
        "start": _iso(start) if start is not None else None,
        "exact": [_iso(j) for j in exact],
        "end": _iso(end) if end is not None else None,
        "passes": len(exact),
        # only when it never perfects in this pass (station before exact)
        "closest": None if exact else _iso(jds[k_min]),
    }


# ─────────────────────────────────────────────────────────────────────
# Aspect computation between two charts
# ─────────────────────────────────────────────────────────────────────

def _angle_diff(lon1: float, lon2: float) -> float:
    """Smallest angular separation on the ecliptic (0..180)."""
    diff = abs(lon1 - lon2) % 360
    if diff > 180:
        diff = 360 - diff
    return diff


def _signed_speed(pos: Dict) -> Optional[float]:
    sp = pos.get("speed")
    if sp is None:
        return None
    sp = abs(float(sp))
    return -sp if pos.get("retrograde") else sp


def calculate_inter_aspects(
    set_a: Dict[str, Dict],
    set_b: Dict[str, Dict],
    aspects_table: Optional[Dict[str, Tuple[float, float]]] = None,
) -> List[Dict]:
    """
    Aspects between every (transit planet from A) × (natal point from B).

    Natal points are fixed, so `phase` is "applying" when the transit planet
    is moving toward the exact angle, "separating" when moving away.
    Sorted by weight (slow planet to personal point first), then orb.
    """
    if aspects_table is None:
        aspects_table = TRANSIT_ASPECTS

    results: List[Dict] = []

    for transit_planet, t_pos in set_a.items():
        t_lon = t_pos["longitude"]
        cap = SLOW_ORB_CAP.get(transit_planet)
        v = _signed_speed(t_pos)
        for natal_planet, n_pos in set_b.items():
            # Transit North Node ↔ natal South Node is the same contact as
            # North ↔ North at the opposite angle.
            if {transit_planet, natal_planet} == {"North Node", "South Node"}:
                continue
            n_lon = n_pos["longitude"]
            angle = _angle_diff(t_lon, n_lon)

            for aspect_name, (target_angle, orb) in aspects_table.items():
                if cap is not None:
                    orb = min(orb, cap)
                actual_orb = abs(angle - target_angle)
                if actual_orb > orb:
                    continue
                exactness = 1.0 - (actual_orb / orb) if orb > 0 else 1.0
                # Which exact point the planet is near: natal ± angle.
                target = min(((n_lon + s * target_angle) % 360 for s in (1, -1)),
                             key=lambda x: abs(_wrap(t_lon - x)))
                f = _wrap(t_lon - target)
                phase = None
                if v is not None and f != 0:
                    phase = "applying" if f * v < 0 else "separating"
                weight = (PLANET_WEIGHT.get(transit_planet, 0.6)
                          * NATAL_WEIGHT.get(natal_planet, 0.6)
                          * (0.5 + 0.5 * exactness))
                results.append({
                    "transit_planet": transit_planet,
                    "natal_planet":   natal_planet,
                    "aspect":         aspect_name,
                    "angle":          round(angle, 4),
                    "orb":            round(actual_orb, 4),
                    "max_orb":        orb,
                    "exactness":      round(exactness, 3),
                    "phase":          phase,
                    "nature":         ASPECT_NATURE.get(aspect_name, "neutral"),
                    "transit_retrograde": bool(t_pos.get("retrograde", False)),
                    "transit_sign":   t_pos.get("sign"),
                    "natal_sign":     n_pos.get("sign"),
                    "natal_house":    n_pos.get("house"),
                    "weight":         round(weight, 3),
                    "_target":        target,
                })
                break  # at most one aspect type per planet pair

    results.sort(key=lambda r: (-r["weight"], r["orb"]))
    return results


def _dedupe_node_axis(aspects: List[Dict]) -> List[Dict]:
    """A transit to the natal North Node is always also a transit to the
    South Node (opposite point). Keep one per transit planet: the
    conjunction form when there is one, otherwise the North Node."""
    by_tp: Dict[str, List[Dict]] = {}
    for a in aspects:
        if a["natal_planet"] in ("North Node", "South Node"):
            by_tp.setdefault(a["transit_planet"], []).append(a)
    drop = set()
    for pair in by_tp.values():
        if len(pair) < 2:
            continue
        keep = next((a for a in pair if a["aspect"] == "Conjunction"),
                    next(a for a in pair if a["natal_planet"] == "North Node"))
        drop.update(id(a) for a in pair if a is not keep)
    return [a for a in aspects if id(a) not in drop]


def _natal_points(natal_chart: Dict, time_known: bool) -> Dict[str, Dict]:
    import natal_shape
    pts = {k: v for k, v in natal_shape.planets(natal_chart).items()
           if isinstance(v, dict) and v.get("longitude") is not None}
    if not time_known:
        # Angles need the time; the Moon moves ~13° on the birth day, more
        # than any transit orb, so its transits can't be timed honestly.
        for k in ANGLES + ("Moon",):
            pts.pop(k, None)
        pts = {k: {**v, "house": None} for k, v in pts.items()}
        return pts
    for which in ANGLES:
        if which in pts:
            continue
        ang = natal_shape.angle(natal_chart, which)
        if ang is not None:
            lon = float(ang["longitude"]) % 360
            pts[which] = {"longitude": lon, "sign": get_sign_from_longitude(lon)[0],
                          "house": None}
    return pts


def _natal_context(point: str, data: Dict, cache: Dict) -> Dict:
    """Compact facts about the natal point (no natal reading paragraphs:
    the transit card itself says what the contact means now)."""
    if point not in cache:
        dignity = None
        sign = data.get("sign")
        if sign and point not in ANGLES:
            from chart_analyzer import dignity_status
            d = dignity_status(point, sign)
            if d["status"] != "peregrine":
                dignity = {"status": d["status"], "label": d["label"]}
        house = data.get("house")
        cache[point] = {"sign": sign, "house": int(house) if house else None,
                        "dignity": dignity}
    return cache[point]


# ─────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────

def calculate_transit_chart(
    natal_chart: Dict,
    target_date: Optional[datetime] = None,
    include_minor_aspects: bool = False,
    min_weight: float = 0.0,
    time_known: bool = True,
) -> Dict:
    """
    Build a full transit-chart payload for a natal chart at a target date.

    Args:
        natal_chart:           Output of astro_calculator.calculate_natal_chart
                               (any shape natal_shape understands).
        target_date:           UTC moment to cast the transit chart for (default now).
        include_minor_aspects: If False, keeps the five major aspects only.
        min_weight:            Drop aspects whose weight < this threshold.
        time_known:            False (or natal_chart["time_known"] is False):
                               no houses, no Ascendant/MC, no natal-Moon transits.
    """
    if target_date is None:
        target_date = datetime.now(_tz.utc)
    if target_date.tzinfo is None:
        target_date = target_date.replace(tzinfo=_tz.utc)
    time_known = bool(time_known) and (natal_chart or {}).get("time_known") is not False

    natal_points = _natal_points(natal_chart or {}, time_known)
    if not natal_points:
        raise ValueError("natal_chart must include a 'planets' dict")

    jd = _date_to_julian(target_date)
    transit_positions = _positions_at(round(jd, 5))

    aspects_table = dict(TRANSIT_ASPECTS)
    if not include_minor_aspects:
        for minor in ("Semisextile", "Semisquare", "Sesquiquadrate", "Quincunx"):
            aspects_table.pop(minor, None)

    aspects = _dedupe_node_axis(
        calculate_inter_aspects(transit_positions, natal_points, aspects_table))

    if min_weight > 0:
        aspects = [a for a in aspects if a["weight"] >= min_weight]

    lang = current_lang()
    labels = NATURE_LABEL.get(lang) or NATURE_LABEL["en"]
    ctx_cache: Dict[str, Dict] = {}
    day = int(jd)  # window cache key: one search per planet/point/day
    for a in aspects:
        target = a.pop("_target")
        a["nature_label"] = labels.get(a["nature"], "")
        a["natal_context"] = _natal_context(a["natal_planet"],
                                            natal_points[a["natal_planet"]], ctx_cache)
        if a["transit_planet"] in _WINDOW_SAMPLING:
            a["window"] = _window(a["transit_planet"], round(target, 4),
                                  a.pop("max_orb"), day)
            if a["transit_planet"] in WINDOW_PHASE:
                a["phase"] = window_phase(a["window"], _iso(jd), a["phase"])
        else:
            a.pop("max_orb")
            a["window"] = None

    growth = sum(1 for a in aspects if a["nature"] == "challenging")
    summary = {
        "total_aspects": len(aspects),
        "harmonious":    sum(1 for a in aspects if a["nature"] == "harmonious"),
        "growth_points": growth,
        # Deprecated alias of growth_points, kept for app builds that still
        # read it (never shown as a word).
        "challenging":   growth,
        "neutral":       sum(1 for a in aspects if a["nature"] == "neutral"),
        "exact_now": [   # aspects within 1° orb — the "active right now" set
            {"transit": a["transit_planet"], "aspect": a["aspect"],
             "natal": a["natal_planet"], "orb": a["orb"]}
            for a in aspects if a["orb"] <= 1.0
        ],
    }

    notes = [] if time_known else [NO_TIME_NOTE.get(lang) or NO_TIME_NOTE["en"]]
    return {
        "target_date_utc":  target_date.astimezone(_tz.utc).isoformat(),
        "time_known":       time_known,
        "transit_planets":  transit_positions,
        "aspects":          aspects,
        "summary":          summary,
        "notes":            notes,
    }
