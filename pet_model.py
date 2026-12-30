"""
Pet model — ONE set of rules for every pet reading and score.

Decided 2026-12-29: pets use
  1. species / breed temperament as facts (the 1–5 ratings in the breed tables),
  2. Western astrology limited to what a pet's birth data can support,
  3. the Chinese zodiac year animal and element.
Every screen (natal page recommendations, quick check, full synastry) calls
compatibility() / breed_sign_fit() from here, so the same inputs always give
the same answer, and nothing is hand-maintained that could contradict it.

What we can know about a pet
  • exact birth DAY known  → Sun sign (two signs if the Sun changes sign that
    day) and Moon sign (only if the Moon stays in one sign all day)
  • only MONTH known       → the two possible Sun signs, no Moon
  • birth TIME is never assumed → no Ascendant, no houses
  • Chinese year: from the Lunar New Year date (computed astronomically);
    if the birth date could fall either side of it, both animals are listed

Compatibility (0–100) = weighted average of the components that are known;
missing components' weights are shared out proportionally:
    sun_element   35  owner Sun element vs pet Sun element(s)
    moon_element  15  owner Moon vs pet Moon (only when both are certain)
    chinese       25  owner year animal vs pet year animal (+ element cycle)
    lifestyle     25  owner's Sun-element lifestyle vs the breed temperament
The raw 0–100 value is returned as `raw_score`; `score` is the shared
harmony index 60–100 and `band` its key (scoring.py — one scale for every
compatibility score in the app; ≥90 soulmates, ≥80 natural, ≥70 growing,
else learning). `level` (excellent/good/moderate) is kept for older builds
and derived from the band.
"""

from __future__ import annotations

import hashlib
import math
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import swisseph as swe

import scoring

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
ELEMENT = {s: ("Fire", "Earth", "Air", "Water")[i % 4] for i, s in enumerate(SIGNS)}

# Same table the app has always used (pet_synastry.ELEMENT_COMPATIBILITY):
# complementary elements 1.0, same element 0.9, mixed 0.5–0.6.
_EL_PAIR = {
    ("Air", "Air"): 0.9, ("Air", "Earth"): 0.6, ("Air", "Fire"): 1.0, ("Air", "Water"): 0.6,
    ("Earth", "Earth"): 0.9, ("Earth", "Fire"): 0.6, ("Earth", "Water"): 1.0,
    ("Fire", "Fire"): 0.9, ("Fire", "Water"): 0.5, ("Water", "Water"): 0.9,
}


def element_harmony(a: str, b: str) -> float:
    """0–100 harmony between two elements (order doesn't matter)."""
    return 100 * _EL_PAIR[tuple(sorted((a, b)))]


# ─── Lifestyle profiles (what each owner element tends to offer a pet) ─
# Same 1–5 scales as the breed tables. Chosen so each element describes a
# recognisable household: Fire active/outdoorsy, Earth calm/routine,
# Air social/busy, Water close/affectionate/home-centred.
LIFESTYLE = {
    "Fire":  {"energy_level": 5, "playfulness": 5, "social_with_strangers": 4, "independence": 3, "affection": 3},
    "Earth": {"energy_level": 2, "playfulness": 3, "social_with_strangers": 3, "independence": 3, "affection": 4},
    "Air":   {"energy_level": 4, "playfulness": 4, "social_with_strangers": 5, "independence": 4, "affection": 3},
    "Water": {"energy_level": 2, "playfulness": 3, "social_with_strangers": 2, "independence": 2, "affection": 5},
}
_SCALES = list(LIFESTYLE["Fire"].keys())


def _ratings(breed: Dict) -> Tuple[float, ...]:
    """The temperament ratings the model uses, as a hashable cache key."""
    return tuple(float(breed.get(k, 3)) for k in _SCALES)


@lru_cache(maxsize=4096)
def _lifestyle_fit(owner_element: str, ratings: Tuple[float, ...]) -> float:
    prof = LIFESTYLE[owner_element]
    diffs = [abs(prof[k] - r) for k, r in zip(_SCALES, ratings)]
    return round(100 * (1 - (sum(diffs) / len(diffs)) / 4), 1)


def lifestyle_fit(owner_element: str, breed: Dict) -> float:
    """0–100: how well a breed's temperament matches an owner element's lifestyle."""
    return _lifestyle_fit(owner_element, _ratings(breed))


@lru_cache(maxsize=1024)
def _breed_element(ratings: Tuple[float, ...]) -> str:
    return max(("Fire", "Earth", "Air", "Water"), key=lambda e: _lifestyle_fit(e, ratings))


def breed_element(breed: Dict) -> str:
    """The breed's *temperament element*: the element whose household lifestyle
    fits the breed's ratings best (ties: Fire, Earth, Air, Water). This is a
    fact about the breed, never the pet's Sun element."""
    return _breed_element(_ratings(breed))


def breed_sign_fit(sign: str, breed: Dict) -> float:
    """Date-independent fit of an owner Sun sign with a breed (used for
    'compatible signs' and natal-page breed recommendations)."""
    el = ELEMENT[sign]
    return round(0.6 * lifestyle_fit(el, breed) + 0.4 * element_harmony(el, breed_element(breed)), 1)


@lru_cache(maxsize=1024)
def _ranked_signs(ratings: Tuple[float, ...]) -> Tuple[str, ...]:
    el = _breed_element(ratings)
    fit = {s: round(0.6 * _lifestyle_fit(ELEMENT[s], ratings)
                    + 0.4 * element_harmony(ELEMENT[s], el), 1) for s in SIGNS}
    return tuple(sorted(SIGNS, key=lambda s: (-fit[s], SIGNS.index(s))))


def ranked_signs(breed: Dict) -> List[str]:
    """All 12 owner Sun signs, best fit first (cached per temperament)."""
    return list(_ranked_signs(_ratings(breed)))


def derived_signs(breed: Dict) -> Tuple[List[str], List[str]]:
    """(top 4 compatible owner signs, bottom 3 growth signs) — derived, never hand-written."""
    ranked = _ranked_signs(_ratings(breed))
    return list(ranked[:4]), list(ranked[-3:])


def growth_signs(breed: Dict, exclude=()) -> List[str]:
    """The 3 owner Sun signs that learn most from this breed, never one of
    `exclude` (the pet's own possible Sun signs: a pet is never told its own
    sign is a 'growth' owner sign)."""
    ranked = [s for s in _ranked_signs(_ratings(breed)) if s not in set(exclude)]
    return ranked[-3:]


def best_breeds_for_sign(sign: str, breeds: Dict[str, Dict], n: int = 3,
                         exclude: Tuple[str, ...] = ()) -> List[str]:
    """Breeds that fit an owner sign best; never one that lists the sign as challenging."""
    ok = [(name, b) for name, b in breeds.items()
          if name not in exclude and sign not in derived_signs(b)[1]]
    ok.sort(key=lambda nb: (-breed_sign_fit(sign, nb[1]), nb[0]))
    return [name for name, _ in ok[:n]]


# ─── Western: Sun and Moon from what is known ────────────────────────
def _jd(d: date, hour_utc: float) -> float:
    return swe.julday(d.year, d.month, d.day, hour_utc)


def _lon(jd: float, body: int) -> float:
    return swe.calc_ut(jd, body)[0][0] % 360


def _sign(lon: float) -> str:
    return SIGNS[int(lon // 30) % 12]


def _day_signs(d: date, body: int, tz_offset: float) -> List[str]:
    """Signs a body occupies during the local calendar day (1 or 2)."""
    start = _jd(d, 0 - tz_offset)
    end = start + 23.99 / 24
    a, b = _sign(_lon(start, body)), _sign(_lon(end, body))
    return [a] if a == b else [a, b]


def western(birth_year: int, birth_month: int, birth_day: Optional[int],
            tz_offset: float = 0.0) -> Dict:
    """{'sun_signs': [...], 'sun_certain': bool, 'moon_signs': [...], 'moon_certain': bool}."""
    if birth_day:
        d = date(birth_year, birth_month, birth_day)
        sun = _day_signs(d, swe.SUN, tz_offset)
        moon = _day_signs(d, swe.MOON, tz_offset)
        return {"sun_signs": sun, "sun_certain": len(sun) == 1,
                "moon_signs": moon, "moon_certain": len(moon) == 1}
    first = date(birth_year, birth_month, 1)
    last = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    sun = sun_window(first, last, tz_offset)
    return {"sun_signs": sun, "sun_certain": len(sun) == 1, "moon_signs": [], "moon_certain": False}


def sun_window(start: date, end: date, tz_offset: float = 0.0) -> List[str]:
    return list(_sun_window(start, end, float(tz_offset or 0.0)))


@lru_cache(maxsize=2048)
def _sun_window(start: date, end: date, tz_offset: float) -> Tuple[str, ...]:
    """Every sign the Sun occupies between local 00:00 on `start` and 23:59 on
    `end` (windows up to ~4 months). Two ephemeris calls: the Sun moves
    forward through the zodiac, so the signs in between are implied."""
    a = int(_lon(_jd(start, 0 - tz_offset), swe.SUN) // 30)
    b = int(_lon(_jd(end, 0 - tz_offset) + 23.99 / 24, swe.SUN) // 30)
    n = (b - a) % 12
    return tuple(SIGNS[(a + i) % 12] for i in range(n + 1))


def chinese_window(start: date, end: date) -> Dict:
    """Chinese year(s) a date window can fall in → {'signs': [...], 'certain': bool}."""
    cands = []
    for d in (start, end):
        c = chinese_year(d)
        if c not in cands:
            cands.append(c)
    return {"signs": cands, "certain": len(cands) == 1}


# ─── Chinese zodiac ──────────────────────────────────────────────────
ANIMALS = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake",
           "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"]
CN_ELEMENTS = ["Metal", "Metal", "Water", "Water", "Wood", "Wood", "Fire", "Fire", "Earth", "Earth"]
_GENERATES = {"Wood": "Fire", "Fire": "Earth", "Earth": "Metal", "Metal": "Water", "Water": "Wood"}
_CONTROLS = {"Wood": "Earth", "Earth": "Water", "Water": "Fire", "Fire": "Metal", "Metal": "Wood"}


def _elongation(jd: float) -> float:
    return (_lon(jd, swe.MOON) - _lon(jd, swe.SUN)) % 360


def _next_new_moon(jd: float) -> float:
    """First Sun–Moon conjunction after jd (bisection, ~1 minute precision)."""
    step = 0.5
    prev = _elongation(jd)
    t = jd
    while True:
        t2 = t + step
        cur = _elongation(t2)
        if cur < prev:                       # wrapped through 0°
            lo, hi = t, t2
            for _ in range(30):
                mid = (lo + hi) / 2
                if _elongation(mid) < 180:
                    hi = mid
                else:
                    lo = mid
            return hi
        t, prev = t2, cur


def _beijing_date(jd: float) -> date:
    y, m, d, _ = swe.revjul(jd + 8 / 24)
    return date(y, m, d)


def _solstice_day(year: int) -> date:
    """Beijing calendar date of the December solstice of `year`."""
    jd = swe.solcross_ut(270.0, swe.julday(year, 12, 1, 0), swe.FLG_SWIEPH)
    return _beijing_date(jd)


def _month11_start(year: int) -> float:
    """New moon starting lunar month 11: the last new moon whose Beijing date
    is on or before the December-solstice day of `year`."""
    sday = _solstice_day(year)
    nm = _next_new_moon(swe.julday(year, 11, 1, 0) - 30)
    while True:
        nxt = _next_new_moon(nm + 1)
        if _beijing_date(nxt) > sday:
            return nm
        nm = nxt


def _has_zhongqi(start: date, end: date) -> bool:
    """Does a principal term (Sun at a multiple of 30°) fall on a Beijing day
    in [start, end)? Lunar months last 29–30 days and principal terms are
    30.4–31.4 days apart, so there is at most one."""
    jd0 = swe.julday(start.year, start.month, start.day, 0) - 8 / 24   # Beijing midnight
    lon = _lon(jd0, swe.SUN)
    target = (lon // 30 + 1) * 30 % 360
    jd = swe.solcross_ut(target, jd0, swe.FLG_SWIEPH)
    return _beijing_date(jd) < end


@lru_cache(maxsize=512)
def lunar_new_year(year: int) -> date:
    """Lunar New Year (Beijing calendar date) for a Gregorian year.

    Modern rule (GB/T 33661-2017), by Beijing calendar days: the month that
    contains the December solstice is month 11. If 13 new moons start between
    one month 11 and the next (a leap "sui"), the first month with no
    principal term (zhongqi) is the leap month. New Year is the second month
    after month 11, or the third when the leap falls right after month 11 or
    month 12 — e.g. leap 11th month of 2033, so New Year 2034 is 19 February
    (not 20 January)."""
    a = _month11_start(year - 1)
    b = _month11_start(year)
    starts = [a]
    while True:
        nxt = _next_new_moon(starts[-1] + 1)
        if nxt > b - 1:                           # reached the next month 11
            break
        starts.append(nxt)
    starts.append(b)                              # months = consecutive pairs
    idx = 2
    if len(starts) - 1 == 13:                     # leap sui
        days = [_beijing_date(j) for j in starts[:4]]
        for i in (1, 2):                          # leap 11th or leap 12th month?
            if not _has_zhongqi(days[i], days[i + 1]):
                idx = 3
                break
    return _beijing_date(starts[idx])


def chinese_year(d: date) -> Dict:
    """{'animal', 'element', 'year'} for the Chinese year containing date d."""
    cy = d.year if d >= lunar_new_year(d.year) else d.year - 1
    return {"animal": ANIMALS[(cy - 4) % 12], "element": CN_ELEMENTS[cy % 10], "year": cy}


def chinese_for(birth_year: int, birth_month: Optional[int], birth_day: Optional[int]) -> Dict:
    """Chinese sign(s) for possibly incomplete birth data.
    → {'signs': [{'animal','element','year'}, ...], 'certain': bool}"""
    if birth_month and birth_day:
        return {"signs": [chinese_year(date(birth_year, birth_month, birth_day))], "certain": True}
    if birth_month:
        first = date(birth_year, birth_month, 1)
        last = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        cands = []
        for d in (first, last):
            c = chinese_year(d)
            if c not in cands:
                cands.append(c)
        return {"signs": cands, "certain": len(cands) == 1}
    cands = [chinese_year(date(birth_year, 1, 1)), chinese_year(date(birth_year, 12, 31))]
    if cands[0] == cands[1]:
        cands = cands[:1]
    return {"signs": cands, "certain": len(cands) == 1}


def chinese_relation(a: str, b: str) -> str:
    """Relation between two year animals: harmony | trine | same | harm | clash | neutral."""
    i, j = ANIMALS.index(a), ANIMALS.index(b)
    if i == j:
        return "same"
    if (i + j) % 12 == 1:
        return "harmony"          # Six Harmonies (Liu He)
    if abs(i - j) in (4, 8):
        return "trine"            # Three Harmonies (San He)
    if abs(i - j) == 6:
        return "clash"            # Six Clashes (Liu Chong)
    if (i + j) % 12 == 7:
        return "harm"             # Six Harms (Liu Hai)
    return "neutral"


_REL_SCORE = {"harmony": 100, "trine": 90, "same": 75, "neutral": 65, "harm": 45, "clash": 30}


def element_cycle(a: str, b: str) -> str:
    """Five-element relation: same | generating | controlling."""
    if a == b:
        return "same"
    if _GENERATES[a] == b or _GENERATES[b] == a:
        return "generating"
    return "controlling"


_CYCLE_ADJ = {"same": 3, "generating": 5, "controlling": -5}


def chinese_score(owner: Dict, pet: Dict) -> Tuple[float, str, str]:
    rel = chinese_relation(owner["animal"], pet["animal"])
    cyc = element_cycle(owner["element"], pet["element"])
    return max(0.0, min(100.0, _REL_SCORE[rel] + _CYCLE_ADJ[cyc])), rel, cyc


# ─── The one compatibility function ─────────────────────────────────
# Centring of the weighted pet score (see compatibility()).
PET_CENTRE = 73.8
PET_SCALE = 14.4
# Breed-only answers (no birth data at all) are capped at raw 63.7 = display
# 85 (round(60 + 0.4 × 63.7) = 85; 63.75 would round to 86). The index middle
# is 80: breed temperament alone may say "natural", never "soulmates".
BREED_ONLY_RAW_CAP = 63.7
WEIGHTS = {"sun_element": 35, "moon_element": 15, "chinese": 25, "lifestyle": 25}
# The core of the model: Sun element, Chinese zodiac and breed lifestyle.
# The Moon pair is a bonus that is usually missing (needs an exact pet birth
# day and the owner's Moon), so it never counts as "missing".
CORE = ("sun_element", "chinese", "lifestyle")
_CORE_W = sum(WEIGHTS[k] for k in CORE)


def known_share(used) -> float:
    """Share of the core weight the reading actually knows (0.29 breed only,
    0.59 year known but no month, 1.0 with Sun + year)."""
    return min(1.0, sum(WEIGHTS[k] for k in CORE if k in used) / _CORE_W)


def level(display_score: float) -> str:
    """Legacy level for a DISPLAY score (60–100): excellent | good | moderate."""
    return scoring.legacy_level(scoring.band(display_score))


def compatibility(*, breed: Dict, owner_sun: str, pet_suns: List[str],
                  owner_moon: Optional[str] = None, pet_moon: Optional[str] = None,
                  owner_chinese: Optional[Dict] = None,
                  pet_chinese: Optional[List[Dict]] = None) -> Dict:
    """Score + transparent breakdown. Unknown components are left out and
    their weight is shared out; uncertain pet signs are averaged."""
    parts: Dict[str, Dict] = {}
    o_el = ELEMENT[owner_sun]

    if pet_suns:
        vals = [element_harmony(o_el, ELEMENT[s]) for s in pet_suns]
        parts["sun_element"] = {"score": round(sum(vals) / len(vals), 1),
                                "owner": o_el, "pet": [ELEMENT[s] for s in pet_suns]}
    if owner_moon and pet_moon:
        parts["moon_element"] = {"score": element_harmony(ELEMENT[owner_moon], ELEMENT[pet_moon]),
                                 "owner": ELEMENT[owner_moon], "pet": [ELEMENT[pet_moon]]}
    if owner_chinese and pet_chinese:
        scored = [chinese_score(owner_chinese, p) for p in pet_chinese]
        parts["chinese"] = {"score": round(sum(s for s, _, _ in scored) / len(scored), 1),
                            "owner": owner_chinese,
                            "pet": pet_chinese,
                            "relation": [r for _, r, _ in scored],
                            "element_cycle": [c for _, _, c in scored]}
    parts["lifestyle"] = {"score": lifestyle_fit(o_el, breed), "owner": o_el}

    total_w = sum(WEIGHTS[k] for k in parts)
    weighted = round(sum(parts[k]["score"] * WEIGHTS[k] for k in parts) / total_w, 1)
    # The weighted average lives in ~47–98 (no component is ever very low), so
    # centre it like human synastry: calibrated on 2,000 random owner/pet
    # inputs (median 73.8, 85th pct 81.7) → bands ≈15/35/35/15.
    # D5: with core components missing, the evidence is thinner, so the score
    # is pulled toward the centre in proportion. Breed-only pets (share 0.29)
    # land at 69–90 over all breeds × owner signs (was 61–99), so lifestyle
    # alone never outranks a pet with real birth data. Full data: share 1.
    share = known_share(parts)
    adjusted = round(PET_CENTRE + (weighted - PET_CENTRE) * share, 2)
    raw = round(50 + 50 * math.tanh((adjusted - PET_CENTRE) / PET_SCALE), 1)
    breed_only = list(parts) == ["lifestyle"]
    uncapped = raw
    if breed_only:
        # F7: with nothing but the breed known the index stays in the middle
        # (≤ 85, natural at most), never a "soulmates" 90 from lifestyle alone.
        raw = min(raw, BREED_ONLY_RAW_CAP)
    for k in parts:
        parts[k]["weight"] = round(100 * WEIGHTS[k] / total_w, 1)
    h = scoring.harmony(raw)
    return {"score": h["score"], "raw_score": raw, "weighted_score": weighted, "band": h["band"], "level": h["level"],
            "score_scale": h["score_scale"], "model_version": h["model_version"],
            "components": parts, "used": list(parts.keys()),
            "breed_only": breed_only,
            "explanation": explanation(parts, total_w, weighted, raw, h, share, adjusted,
                                       uncapped=uncapped)}


def explanation(parts: Dict[str, Dict], total_w: float, weighted: float, raw: float, h: Dict,
                share: float = 1.0, adjusted: Optional[float] = None,
                uncapped: Optional[float] = None) -> Dict:
    """Every step from the components to the number on screen, so the app can
    show a breakdown that adds up:
        weighted = Σ score × weight / 100
        adjusted = 73.8 + (weighted − 73.8) × share             (share of the core known)
        raw      = 50 + 50 · tanh((adjusted − 73.8) / 14.4)    (centring / stretch)
        raw      = min(raw, 63.7)            breed only: stretch.cap (≤ 85 shown)
        display  = round(60 + 0.4 · raw)                       (harmony index 60–100)"""
    comps = []
    for k, c in parts.items():
        w = WEIGHTS[k] / total_w
        comps.append({"key": k, "score": c["score"], "weight": round(100 * w, 2),
                      "contribution": round(c["score"] * w, 2)})
    return {
        "components": comps,
        "weighted_average": weighted,
        "certainty": {"formula": "adjusted = centre + (weighted - centre) * share",
                      "share": round(share, 4), "input": weighted,
                      "adjusted": weighted if adjusted is None else adjusted,
                      "basis": "breed_only" if list(parts) == ["lifestyle"] else
                               ("full" if share >= 1 else "partial")},
        "stretch": {"formula": "raw = 50 + 50 * tanh((adjusted - centre) / scale)",
                    "centre": PET_CENTRE, "scale": PET_SCALE,
                    "input": weighted if adjusted is None else adjusted, "raw_score": raw,
                    # Breed-only cap (F7): raw_score = min(uncapped, raw_max).
                    **({"cap": {"formula": "raw = min(raw, raw_max)", "raw_max": BREED_ONLY_RAW_CAP,
                                "uncapped": uncapped, "applied": uncapped > raw}}
                       if list(parts) == ["lifestyle"] and uncapped is not None else {})},
        "display": {"formula": "score = round(60 + 0.4 * raw)",
                    "floor": scoring.FLOOR, "span": scoring.SPAN,
                    "raw_score": raw, "score": h["score"]},
        "band": {"key": h["band"],
                 "thresholds": {"soulmates": 90, "natural": 80, "growing": 70, "learning": 60}},
    }


def stable_index(n: int, *key_parts) -> int:
    """Deterministic index 0..n-1 for a key (same key → same index, any language)."""
    h = hashlib.sha1("|".join(str(k) for k in key_parts).encode()).hexdigest()
    return int(h, 16) % n if n else 0


def stable_pick(options: List, *key_parts) -> object:
    """Deterministic choice: the same key always picks the same option."""
    if not options:
        return None
    h = hashlib.sha1("|".join(str(k) for k in key_parts).encode()).hexdigest()
    return options[int(h, 16) % len(options)]
