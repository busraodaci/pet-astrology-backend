"""
Chart Analyzer — astrological pattern recognition over a natal chart.

Astrology is a network, not a list. The MOST important features of a chart
are usually configurations:

    • essential dignities — a planet in its own sign / exalted / fall / detriment
    • stelliums           — 3+ planets in same sign or same house
    • partile aspects     — exact within 1° (the "loud" aspects)
    • mutual receptions   — two planets each in the other's sign

This module computes those, and returns a "Chart Headlines" summary that
the front-end can show ABOVE the per-placement detail. It answers:
"what is most astrologically significant here?"

Pure Python, no external deps.
"""

from collections import Counter
from typing import Dict, List, Optional

from i18n import current_lang, lower
import natal_i18n as nl


# ─── Essential dignities (Traditional + Modern) ─────────────────────
# DOMICILE: planet rules the sign (its "home")
# EXALTATION: planet's energy is amplified
# FALL: opposite of exaltation — energy struggles
# DETRIMENT: opposite of domicile — energy is uncomfortable

DOMICILE = {
    "Sun":     ["Leo"],
    "Moon":    ["Cancer"],
    "Mercury": ["Gemini", "Virgo"],
    "Venus":   ["Taurus", "Libra"],
    "Mars":    ["Aries", "Scorpio"],          # Scorpio = traditional rulership
    "Jupiter": ["Sagittarius", "Pisces"],     # Pisces = traditional rulership
    "Saturn":  ["Capricorn", "Aquarius"],     # Aquarius = traditional rulership
    "Uranus":  ["Aquarius"],                  # modern
    "Neptune": ["Pisces"],                    # modern
    "Pluto":   ["Scorpio"],                   # modern
}

EXALTATION = {
    "Sun":     ["Aries"],
    "Moon":    ["Taurus"],
    "Mercury": ["Virgo"],
    "Venus":   ["Pisces"],
    "Mars":    ["Capricorn"],
    "Jupiter": ["Cancer"],
    "Saturn":  ["Libra"],
}

# Fall = opposite of exaltation
FALL = {
    "Sun":     ["Libra"],
    "Moon":    ["Scorpio"],
    "Mercury": ["Pisces"],
    "Venus":   ["Virgo"],
    "Mars":    ["Cancer"],
    "Jupiter": ["Capricorn"],
    "Saturn":  ["Aries"],
}

# Detriment = opposite of domicile
DETRIMENT = {
    "Sun":     ["Aquarius"],
    "Moon":    ["Capricorn"],
    "Mercury": ["Sagittarius", "Pisces"],
    "Venus":   ["Aries", "Scorpio"],
    "Mars":    ["Libra", "Taurus"],
    "Jupiter": ["Gemini", "Virgo"],
    "Saturn":  ["Cancer", "Leo"],
}


def _dignity_status_en(planet: str, sign: str) -> Dict:
    """
    Return dignity info for a (planet, sign) pair.

    Status values: 'domicile', 'exaltation', 'fall', 'detriment', 'peregrine'.
    'peregrine' = no essential dignity (the default state).
    """
    if sign in DOMICILE.get(planet, []):
        return {
            "status": "domicile",
            "label":  f"{planet} at home in {sign}",
            "note":   (
                f"{planet} rules {sign}. The energy here is at full strength, "
                f"natively expressed, comfortable in its own room."
            ),
            "strength": +5,
        }
    if sign in EXALTATION.get(planet, []):
        return {
            "status": "exaltation",
            "label":  f"{planet} exalted in {sign}",
            "note":   (
                f"{planet}'s energy is amplified and refined here — sometimes "
                f"more intensely than even in its own sign."
            ),
            "strength": +4,
        }
    if sign in FALL.get(planet, []) and sign in DETRIMENT.get(planet, []):
        # Mercury in Pisces: detriment (opposite Virgo/Gemini) AND fall
        # (opposite its exaltation in Virgo) — the classic double debility.
        return {
            "status": "detriment",
            "also": ["fall"],
            "label":  f"{planet} in detriment and fall in {sign}",
            "note":   (
                f"{planet} is both opposite its home and opposite its exaltation "
                f"here. Its usual way of working doesn't come ready-made: it "
                f"grows through conscious practice, and what is learned this way "
                f"is often unusually original."
            ),
            "strength": -6,
        }
    if sign in FALL.get(planet, []):
        return {
            "status": "fall",
            "label":  f"{planet} in fall in {sign}",
            "note":   (
                f"{planet}'s energy meets resistance in {sign}. Not weakness "
                f"— invitation to consciously cultivate what doesn't come native."
            ),
            "strength": -4,
        }
    if sign in DETRIMENT.get(planet, []):
        return {
            "status": "detriment",
            "label":  f"{planet} in detriment in {sign}",
            "note":   (
                f"{planet} sits opposite its home. Expression takes more "
                f"effort here; mastery is earned rather than given."
            ),
            "strength": -5,
        }
    return {
        "status": "peregrine",
        "label":  None,
        "note":   None,
        "strength": 0,
    }


_DIGNITY_KEYS = {"domicile": "domicile", "exaltation": "exalt", "fall": "fall", "detriment": "detr"}
_DIGNITY_CACHE: Dict = {}


def dignity_status(planet: str, sign: str) -> Dict:
    """Dignity info for (planet, sign); label/note in the request language."""
    lang = current_lang()
    key = (planet, sign, lang)
    hit = _DIGNITY_CACHE.get(key)
    if hit is None:
        info = _dignity_status_en(planet, sign)
        k = _DIGNITY_KEYS.get(info["status"])
        if info.get("also"):
            k = "detr_fall"
        if lang != "en" and k:
            kw = dict(planet=nl.planet(lang, planet), sign=nl.sign(lang, sign),
                      sign_in=nl.sign_in(lang, sign))
            info = {**info, "label": nl.t(lang, k + "_label", **kw),
                    "note": nl.t(lang, k + "_note", **kw)}
        _DIGNITY_CACHE[key] = hit = info
    return dict(hit)


# ─── Stellium detection ─────────────────────────────────────────────

# Stellium members: the personal and social planets. The outer planets stay
# in a sign for 7–30 years (shared by a whole generation) and the nodes and
# angles are points, not planets, so they never make a stellium on their
# own; outer planets in the same sign / house are reported as `with`.
GENERATIONAL_PLANETS = {"Uranus", "Neptune", "Pluto"}
NON_PLANET_POINTS = {"North Node", "South Node", "Ascendant", "Midheaven", "Chiron"}
STELLIUM_PLANETS = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")


def _planet_house(planet_data: Dict) -> Optional[int]:
    """Pull house number out of a planet entry, supporting different shapes."""
    if not isinstance(planet_data, dict):
        return None
    h = planet_data.get("house")
    if isinstance(h, int):
        return h
    if isinstance(h, str) and h.isdigit():
        return int(h)
    return None


def detect_stelliums(chart: Dict, threshold: int = 3, time_known: bool = True) -> Dict:
    """
    Sign stelliums (3+ of Sun…Saturn in one sign) and house stelliums (same,
    only when the birth time is known). Uranus/Neptune/Pluto in the same
    place are listed under `with`; nodes and angles are ignored.

    Returns:
        {
          'sign_stelliums':  [{'sign': 'Scorpio', 'planets': [...], 'count': 3, 'with': ['Pluto']}],
          'house_stelliums': [{'house': 2, 'planets': [...], 'count': 3, 'with': []}],
        }
    """
    planets = (chart or {}).get("planets") or {}

    sign_buckets: Dict[str, List[str]] = {}
    house_buckets: Dict[int, List[str]] = {}
    sign_outer: Dict[str, List[str]] = {}
    house_outer: Dict[int, List[str]] = {}

    for name, data in planets.items():
        if not isinstance(data, dict) or name in NON_PLANET_POINTS:
            continue
        if name not in STELLIUM_PLANETS and name not in GENERATIONAL_PLANETS:
            continue
        if name == "Moon" and data.get("uncertain"):
            continue   # sign not certain without a birth time
        sign = data.get("sign")
        house = _planet_house(data) if time_known else None
        target_s, target_h = (sign_outer, house_outer) if name in GENERATIONAL_PLANETS \
            else (sign_buckets, house_buckets)
        if sign:
            target_s.setdefault(sign, []).append(name)
        if house:
            target_h.setdefault(house, []).append(name)

    sign_stelliums = [
        {"sign": s, "planets": members, "count": len(members), "with": sign_outer.get(s, [])}
        for s, members in sign_buckets.items()
        if len(members) >= threshold
    ]
    house_stelliums = [
        {"house": h, "planets": members, "count": len(members), "with": house_outer.get(h, [])}
        for h, members in house_buckets.items()
        if len(members) >= threshold
    ]

    # Biggest first; ties in a fixed order so the reading is deterministic.
    sign_stelliums.sort(key=lambda s: (-s["count"], s["sign"]))
    house_stelliums.sort(key=lambda s: (-s["count"], s["house"]))

    return {
        "sign_stelliums":  sign_stelliums,
        "house_stelliums": house_stelliums,
    }


# ─── Partile / tight aspect detection ───────────────────────────────

MAJOR_ASPECTS = ("Conjunction", "Opposition", "Trine", "Square", "Sextile")


def _dedupe_node_axis(aspects: List[Dict]) -> List[Dict]:
    """A planet aspecting the North Node also aspects the South Node (same
    axis, supplementary angle): keep the North Node contact only, or the
    South Node contact when the North Node one isn't in the list."""
    with_nn = {(a.get("planet1") if a.get("planet2") == "North Node" else a.get("planet2"))
               for a in aspects if "North Node" in (a.get("planet1"), a.get("planet2"))}
    out = []
    for a in aspects:
        pair = (a.get("planet1"), a.get("planet2"))
        if "South Node" in pair:
            other = pair[1] if pair[0] == "South Node" else pair[0]
            if other in with_nn:
                continue
        out.append(a)
    return out


def detect_partile_aspects(aspects: List[Dict], partile_orb: float = 1.0,
                            tight_orb: float = 2.0) -> Dict:
    """
    Categorise an aspect list by exactness (node-axis duplicates removed).

    'partile' = within partile_orb (default 1°) — these are LOUD aspects
                  that tend to dominate the personality.
    'tight'   = within tight_orb (default 2°) — strong but not partile.
    """
    partile = []
    tight = []
    for a in _dedupe_node_axis(aspects or []):
        orb = float(a.get("orb", 99))
        if orb < partile_orb:
            partile.append(a)
        elif orb < tight_orb:
            tight.append(a)
    partile.sort(key=lambda a: (a["orb"], a.get("planet1", ""), a.get("planet2", "")))
    tight.sort(key=lambda a: (a["orb"], a.get("planet1", ""), a.get("planet2", "")))
    return {"partile": partile, "tight": tight}


# ─── Mutual reception ───────────────────────────────────────────────

def detect_mutual_receptions(chart: Dict) -> List[Dict]:
    """
    Two planets are in mutual reception when each is in the other's sign of
    rulership. (e.g. Mars in Libra + Venus in Aries.)
    These planets 'help' each other — they exchange domain.
    """
    planets = (chart or {}).get("planets") or {}
    placements = {p: data.get("sign") for p, data in planets.items()
                  if isinstance(data, dict)}

    receptions: List[Dict] = []
    seen = set()
    for p1, sign1 in placements.items():
        if not sign1:
            continue
        for p2, sign2 in placements.items():
            if p1 == p2 or not sign2:
                continue
            key = tuple(sorted((p1, p2)))
            if key in seen:
                continue
            # Does p1 sit in p2's domicile AND p2 sit in p1's domicile?
            # Different signs only: Mars and Pluto both in Scorpio share a
            # sign, they don't exchange one.
            if sign1 != sign2 and sign1 in DOMICILE.get(p2, []) and sign2 in DOMICILE.get(p1, []):
                lang = current_lang()
                if lang != "en":
                    details = nl.t(lang, "reception_details",
                                   p1=nl.planet(lang, p1), p2=nl.planet(lang, p2),
                                   s1=nl.sign(lang, sign1), s2=nl.sign(lang, sign2),
                                   s1_in=nl.sign_in(lang, sign1), s2_in=nl.sign_in(lang, sign2))
                    note = nl.t(lang, "reception_note")
                else:
                    details = (f"{p1} in {sign1} (ruled by {p2}) "
                               f"+ {p2} in {sign2} (ruled by {p1})")
                    note = ("Mutual reception: each planet sits in the other's home. "
                            "They behave as if linked — supporting each other across "
                            "the chart even without an aspect.")
                receptions.append({"pair": list(key), "details": details, "note": note})
                seen.add(key)
    return receptions


# ─── Top-level chart analysis ───────────────────────────────────────

def analyze_chart(chart: Dict, time_known: bool = True) -> Dict:
    """
    Build the "Chart Headlines" — the most astrologically significant
    features of a natal chart. Designed to be rendered ABOVE the
    per-placement detail.

    Returns:
        {
          'dignities':       list of planets with non-peregrine status,
          'stelliums':       sign + house stelliums,
          'partile_aspects': aspects within 1°,
          'tight_aspects':   aspects within 2°,
          'mutual_receptions': list of receptions,
          'headlines':       short text summaries (front-end ready),
        }
    """
    planets = (chart or {}).get("planets") or {}
    aspects = (chart or {}).get("aspects") or []

    # Per-planet dignity status (only return non-peregrine)
    dignities = []
    for name, data in planets.items():
        if not isinstance(data, dict):
            continue
        sign = data.get("sign")
        if not sign:
            continue
        info = dignity_status(name, sign)
        if info["status"] != "peregrine":
            dignities.append({
                "planet": name,
                "sign":   sign,
                **info,
            })

    stell = detect_stelliums(chart, time_known=time_known)
    partile_info = detect_partile_aspects(aspects)
    receptions = detect_mutual_receptions(chart)

    # Build human-readable headlines
    headlines: List[str] = []
    # "Dominates" is said only of major aspects that involve a light or a
    # personal planet: an exact Uranus–Neptune conjunction is shared by a whole
    # generation and dominates no individual chart (still listed in
    # partile_aspects).
    loud = [a for a in partile_info["partile"] if a.get("aspect") in MAJOR_ASPECTS
            and {a.get("planet1") or a.get("transit_planet"),
                 a.get("planet2") or a.get("natal_planet")} & PERSONAL_POINTS]

    lang = current_lang()
    if lang != "en":
        headlines = _headlines_i18n(lang, stell, dignities, loud, receptions)
    else:
        # Stellium headlines (most concentrated themes)
        for s in stell["sign_stelliums"]:
            headlines.append(
                f"Stellium in {s['sign']}: {', '.join(s['planets'])}{_with_outer('en', s.get('with'))} — "
                f"this sign is the chart's loudest theme."
            )
        for h in stell["house_stelliums"]:
            headlines.append(
                f"Stellium in House {h['house']}: {', '.join(h['planets'])}{_with_outer('en', h.get('with'))} — "
                f"the life area of {_house_keyword(h['house'])} "
                f"carries unusual weight."
            )
        # Dignity headlines (strongest planets first)
        strong = [d for d in dignities if d["strength"] >= 4]
        strong.sort(key=lambda d: -d["strength"])
        for d in strong[:5]:
            headlines.append(d["label"])
        # Partile aspects (the loudest aspects)
        for a in loud[:5]:
            p1 = a.get("planet1") or a.get("transit_planet")
            p2 = a.get("planet2") or a.get("natal_planet")
            asp = a.get("aspect", "")
            headlines.append(
                f"Partile {p1} {asp.lower()} {p2} (orb {a.get('orb')}°) — "
                f"this aspect is so close it dominates."
            )
        # Mutual receptions
        for r in receptions:
            headlines.append(f"Mutual reception: {r['details']}")

    return {
        "dignities":         dignities,
        "stelliums":         stell,
        "partile_aspects":   partile_info["partile"],
        "tight_aspects":     partile_info["tight"],
        "mutual_receptions": receptions,
        "headlines":         headlines,
    }


# ─── House keywords (for headlines) ─────────────────────────────────

_HOUSE_KEYWORDS = {
    1:  "self / first impression",
    2:  "resources / values / body",
    3:  "communication / siblings / local life",
    4:  "home / roots / inner foundation",
    5:  "creativity / play / children",
    6:  "work / wellbeing / daily routine",
    7:  "partnership / one-to-one others",
    8:  "shared resources / depth / transformation",
    9:  "meaning / travel / higher learning",
    10: "career / public role / vocation",
    11: "community / friendships / future",
    12: "inner life / dissolution / hidden depths",
}


def _house_keyword(house: int) -> str:
    suffix = "th" if 10 <= house % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(house % 10, "th")
    return _HOUSE_KEYWORDS.get(house, f"{house}{suffix} house themes")


PERSONAL_POINTS = {"Sun", "Moon", "Mercury", "Venus", "Mars"}

_WITH = {"en": " (with {p})", "tr": " ({p} eşliğinde)", "ru": " (а также {p})", "zh": "（另有{p}）",
         "cs": " (a také {p})", "hi": " (साथ में {p})"}


def _with_outer(lang: str, outer) -> str:
    """' (with Uranus, Neptune)': the generational planets sharing a stellium."""
    if not outer:
        return ""
    p = ", ".join(outer) if lang == "en" else nl.join_planets(lang, outer)
    return _WITH.get(lang, _WITH["en"]).format(p=p)


def _orb(lang: str, orb):
    """Orb for display: decimal comma in Czech (0,3°)."""
    return str(orb).replace(".", ",") if lang == "cs" and orb is not None else orb


def _headlines_i18n(lang, stell, dignities, loud, receptions) -> List[str]:
    """analyze_chart headlines from natal_i18n templates (same order as English)."""
    out: List[str] = []
    for st in stell["sign_stelliums"]:
        out.append(nl.t(lang, "stellium_sign", sign=nl.sign(lang, st["sign"]),
                        sign_in=nl.sign_in(lang, st["sign"]),
                        planets=nl.join_planets(lang, st["planets"]) + _with_outer(lang, st.get("with"))))
    for h in stell["house_stelliums"]:
        out.append(nl.t(lang, "stellium_house", n=nl.house_n(lang, h["house"]),
                        planets=nl.join_planets(lang, h["planets"]) + _with_outer(lang, h.get("with")),
                        area=nl.house_area(lang, h["house"]) or ""))
    strong = sorted([d for d in dignities if d["strength"] >= 4], key=lambda d: -d["strength"])
    out.extend(d["label"] for d in strong[:5])
    for a in loud[:5]:
        p1 = a.get("planet1") or a.get("transit_planet")
        p2 = a.get("planet2") or a.get("natal_planet")
        out.append(nl.t(lang, "partile", p1=nl.planet(lang, p1), p2=nl.planet(lang, p2),
                        aspect=lower(lang, nl.aspect(lang, a.get("aspect", ""))) if lang != "zh"
                        else nl.aspect(lang, a.get("aspect", "")),
                        orb=_orb(lang, a.get("orb"))))
    out.extend(nl.T[lang]["reception_prefix"] + r["details"] for r in receptions)
    return out
