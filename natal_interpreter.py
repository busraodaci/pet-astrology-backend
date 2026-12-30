"""
Natal Interpreter — combines:
    • planet_in_sign      (HOW)
    • planet_in_house     (WHERE)
    • chart_analyzer      (configuration recognition: dignities, stelliums, partile aspects)
    • aspect_interpreter  (forthcoming — planet × planet × aspect)

into a complete reading payload the front-end can render.

Output structure:

    {
      "headlines":   [...],   # chart-level — stelliums, dignities, partile aspects
      "placements":  [        # per-planet readings
          {
            "point": "Sun",
            "sign":  "Libra",
            "house": 1,
            "longitude": ...,
            "dignity": {...},  # if non-peregrine
            "sign_text":  {...},
            "house_text": {...},
            "synthesis":  "..."  # one-line integration
          },
          ...
      ],
      "stelliums":         [...],
      "partile_aspects":   [...],
      "tight_aspects":     [...],
      "mutual_receptions": [...],
    }
"""

from typing import Dict, List, Optional

import natal_shape

from planet_in_sign  import interpret_planet_in_sign
from planet_in_house import interpret_planet_in_house
from chart_analyzer  import analyze_chart, dignity_status
from planet_voices   import voice as planet_voice
from aspect_interpretations import annotate_aspect_list
from i18n import current_lang
import natal_i18n as nl
import natal_story as ns
from pet_lens import (
    adapt_headlines as pet_adapt_headlines,
    pet_house_area,
)


# ─── Format normalization ────────────────────────────────────────────
# The natal chart can arrive in two shapes:
#   • backend canonical: {planets: {'Sun': {...}}, aspects: [{planet1, planet2, aspect, orb}]}
#   • frontend variant:  {planets: {'sun': {...}}, aspects: [{planets: [a, b], type: '...', orb}]}
# We normalize once at the entry point so the rest of the interpreter only
# deals with one shape.

def _title_planet(name: str) -> str:
    """'sun' → 'Sun', 'north_node' → 'North Node', 'Sun' → 'Sun'."""
    if not isinstance(name, str):
        return name
    return ' '.join(part.capitalize() for part in name.replace('_', ' ').split())


def _normalize_chart(chart: Dict) -> Dict:
    """Accept chart in backend OR frontend format; return canonical
    (title-case planet and aspect names, no Node-axis 'aspect')."""
    if not chart:
        return {}
    result = dict(chart)
    result["planets"] = natal_shape.planets(chart)
    result["aspects"] = natal_shape.aspects(chart)
    return result


def moon_near_sign_edge(data: Dict, margin: float = 6.5) -> bool:
    """True if the position is within `margin`° of a sign boundary."""
    pos = None
    lon = data.get("longitude")
    if isinstance(lon, (int, float)):
        pos = float(lon) % 30
    else:
        deg = data.get("degree")
        if isinstance(deg, (int, float)):
            pos = float(deg) + float(data.get("minutes") or 0) / 60 + float(data.get("seconds") or 0) / 3600
    return pos is not None and (pos < margin or pos >= 30 - margin)


# Traditional (Ptolemaic) sign rulers — the chart ruler is the ruler of the
# Ascendant sign (Lilly, Christian Astrology; modern authors such as Hand
# keep the traditional ruler for this role).
TRADITIONAL_RULER = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
    "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Mars",
    "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn",
    "Pisces": "Jupiter",
}


def chart_ruler(planets: Dict, asc_sign: str, time_known: bool = True) -> Optional[Dict]:
    """{planet, ascendant_sign, sign, house, text} for the chart ruler, or None."""
    ruler = TRADITIONAL_RULER.get(asc_sign or "")
    data = planets.get(ruler) if ruler else None
    if not (ruler and isinstance(data, dict) and data.get("sign")):
        return None
    sign = data["sign"]
    house = data.get("house") if time_known else None
    house = int(house) if isinstance(house, (int, str)) and str(house).isdigit() else None
    lang = current_lang()
    image = ns.STORY.get(lang, ns.STORY["en"])["image"].get(sign, "")
    if lang != "en":
        area = nl.house_area(lang, house) if house else None
        house_part = nl.t(lang, "ruler_house", n=nl.house_n(lang, house), area=area) if (house and area) else ""
        text = nl.t(lang, "ruler", ruler=nl.planet(lang, ruler), asc=nl.sign(lang, asc_sign),
                    asc_in=nl.sign_in(lang, asc_sign), sign=nl.sign(lang, sign),
                    sign_in=nl.sign_in(lang, sign), house_part=house_part, image=image)
    else:
        area = _HOUSE_AREA.get(house) if house else None
        house_part = f" in the {ns.ordinal_en(house)} house ({area})" if (house and area) else ""
        text = (f"Your Ascendant is in {asc_sign}, and {asc_sign}'s traditional ruler is {ruler}, "
                f"so {ruler} holds the steering wheel of your chart. Yours is in {sign}{house_part}: "
                f"{image}. Whatever you read about this {ruler}, read it twice, because it colours "
                f"everything else.")
    return {"planet": ruler, "ascendant_sign": asc_sign, "sign": sign,
            "house": house, "text": text}


# Order of presentation (most personally significant first)
DEFAULT_ORDER = [
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn",
    "Uranus", "Neptune", "Pluto",
    "North Node", "South Node",
    "Ascendant", "Midheaven",
]


_HOUSE_AREA = {
    1:  "self and first impression",
    2:  "resources, body and value",
    3:  "voice, learning and the daily mind",
    4:  "home, family and inner foundation",
    5:  "creativity, romance and play",
    6:  "work, wellbeing and daily rhythm",
    7:  "partnership and one-to-one others",
    8:  "depth, intimacy and shared resources",
    9:  "meaning, journey and higher learning",
    10: "career, public role and vocation",
    11: "community, friends and the future",
    12: "inner life, dissolution and what is hidden",
}


def _synthesise(planet: str, sign: str, house: int,
                sign_entry: Dict, house_entry: Dict,
                dignity: Optional[Dict] = None,
                subject_kind: str = "human") -> str:
    """The placement in one paragraph (natal_story.py, TEMPLATE_PROPOSALS §5).

    Human: placement + image → room of life (time known) → quiet question →
    one noticing for this ISO week. Pet: placement + image → what the owner
    may see → one thing to try tonight (never feelings, anger or fighting).
    """
    lang = current_lang()
    lang = lang if lang in ns.STORY else "en"
    S = ns.STORY[lang]
    tpl = S["tpl"]
    pet = subject_kind == "pet"
    pname = planet if lang == "en" else nl.planet(lang, planet)
    kw = dict(planet=pname, sign=(sign if lang == "en" else nl.sign(lang, sign)),
              sign_in=nl.sign_in(lang, sign) if lang != "en" else f"in {sign}",
              dignity=S["dignity"].get(_dignity_key(planet, sign, dignity), ""))
    if pet:
        gloss = S["pet_gloss"].get(planet)
        image = S["pet_image"].get(sign, "")
    else:
        gloss = S["gloss"].get(planet)
        image = S["image"].get(sign, "")
    if not gloss:
        v = planet_voice(planet) if lang == "en" else (nl.voice(lang, planet) or {})
        gloss = v.get("domain") or pname
    parts = [tpl["intro_pet" if pet else "intro"].format(gloss=gloss, image=image, **kw)]

    if house:
        if lang == "en":
            area = pet_house_area(house, _HOUSE_AREA.get(int(house), "")) if pet else _HOUSE_AREA.get(int(house), "")
        else:
            area = nl.house_area(lang, house, pet=pet)
        if area:
            parts.append(tpl["house_pet" if pet else "house"].format(
                n=nl.house_n(lang, house), nth=ns.ordinal_en(int(house)), area=area,
                # cs/hi helpers: house_in "ve 4. domě" / "चौथे भाव में", n_ord "चौथे" / "4."
                house_in=nl.house_in(lang, house) if lang != "en" else "",
                n_ord=nl.house_ordinal(lang, house) if lang != "en" else str(int(house)),
                room=S["room"].get(int(house), "")))

    if pet:
        lines = ns.pet_lines(lang, planet, sign)
        if lines:
            parts.append(lines[0])
            parts.append(tpl["try"].format(x=lines[1]))
    else:
        v = planet_voice(planet) if lang == "en" else (nl.voice(lang, planet) or {})
        if v.get("question") and planet in S["gloss"]:
            parts.append(tpl["question"].format(question=v["question"]))
        pool = S["notice"].get(planet)
        if pool:
            parts.append(pool[ns.week_index(len(pool), planet)])
    return ("" if lang == "zh" else " ").join(p.strip() for p in parts if p)


def _dignity_key(planet: str, sign: str, dignity: Optional[Dict]) -> Optional[str]:
    if not dignity:
        return None
    from chart_analyzer import _dignity_status_en
    d = _dignity_status_en(planet, sign)
    if d.get("also"):
        return "detr_fall"
    return {"domicile": "domicile", "exaltation": "exalt", "detriment": "detr",
            "fall": "fall"}.get(d["status"])


def interpret_natal(chart: Dict, points: Optional[List[str]] = None,
                    subject_kind: str = "human", time_known: bool = True) -> Dict:
    """
    Build the full natal interpretation payload.

    Args:
        chart:  output of calculate_natal_chart (must have .planets dict
                with sign + house populated, and .aspects list). Accepts
                both backend canonical and frontend (lowercase keys + planets
                list) format.
        points: optional subset of points to interpret. Defaults to all
                personal + social + outer + nodes.
        subject_kind: 'human' (default) or 'pet' — switches narrative
                voice + house-area phrasing to be appropriate for an animal.
    """
    subject_kind = (subject_kind or "human").lower()
    if subject_kind not in ("human", "pet"):
        subject_kind = "human"
    if isinstance(chart, dict) and chart.get("time_known") is False:
        time_known = False
    chart   = _normalize_chart(chart)
    planets = dict(chart.get("planets") or {})

    # Ascendant / Midheaven readings (human charts with a known time): the
    # angles usually travel in chart.houses, not in chart.planets.
    angles: Dict[str, Dict] = {}
    if time_known:
        for name in ("Ascendant", "Midheaven"):
            ang = planets.get(name) if isinstance(planets.get(name), dict) else natal_shape.angle(chart, name)
            if isinstance(ang, dict) and (ang.get("sign") or ang.get("longitude") is not None):
                ang = dict(ang)
                if not ang.get("sign") and ang.get("longitude") is not None:
                    from astro_calculator import get_sign_from_longitude
                    ang["sign"] = get_sign_from_longitude(float(ang["longitude"]))[0]
                ang.pop("house", None)
                angles[name] = ang
        if subject_kind == "human":
            planets.update(angles)

    # If no explicit points list given, iterate the default order PLUS
    # any extra planets present in the chart (so we never silently drop
    # something the natal chart includes — e.g. South Node).
    if points is None:
        chart_points = list(planets.keys())
        ordered = [p for p in DEFAULT_ORDER if p in planets]
        extras  = [p for p in chart_points if p not in ordered]
        points  = ordered + extras

    placements: List[Dict] = []
    # Without a birth time (usual for pets) houses, Ascendant and Midheaven
    # can't be known, and the Moon may be in either of two signs that day.
    no_time = (not time_known)
    if no_time:
        points = [p for p in points if p not in ("Ascendant", "Midheaven")]

    for point in points:
        data = planets.get(point)
        if not isinstance(data, dict):
            continue

        sign  = data.get("sign")
        house = None if (no_time or point in ("Ascendant", "Midheaven")) else data.get("house")
        # Only skip if sign is missing — house is optional. We still
        # render a sign-only reading when the house couldn't be computed.
        if not sign:
            continue

        # The two reading axes — house may be missing for nodes / asc / mc
        sign_entry  = interpret_planet_in_sign(point, sign)
        house_entry = interpret_planet_in_house(point, int(house)) if house else None

        # Dignity (only show if non-peregrine)
        d_info = dignity_status(point, sign)
        dignity = None
        if d_info["status"] != "peregrine":
            dignity = {
                "status":   d_info["status"],
                "label":    d_info["label"],
                "note":     d_info["note"],
                "strength": d_info["strength"],
            }

        # Position metadata (for the card header)
        degree = data.get("degree")
        minutes = data.get("minutes")
        retrograde = bool(data.get("retrograde", False))

        uncertain = False
        if no_time and point == "Moon":
            # The Moon moves ~13°/day: within 6.5° of a sign edge it may have
            # been in the neighbouring sign at the (unknown) time of birth.
            # Position in sign = degree + minutes/60 (+ seconds/3600), or the
            # longitude when given. Same rule in the app.
            uncertain = moon_near_sign_edge(data)

        placements.append({
            "point":       point,
            "uncertain":   uncertain,
            "sign":        sign,
            "house":       int(house) if house else None,
            "degree":      degree,
            "minutes":     minutes,
            "retrograde":  retrograde,
            "longitude":   data.get("longitude"),
            "dignity":     dignity,
            # Pets (N1): the sign / house tables speak to a person ("you hold
            # others' emotions"), so they are left out; the pet reading is
            # the synthesis (pet gloss + image + what the owner may see).
            "sign_text":   None if subject_kind == "pet" else sign_entry,
            "house_text":  None if subject_kind == "pet" else house_entry,
            "synthesis":   _synthesise(point, sign, int(house) if house else 0,
                                       sign_entry, house_entry or {}, dignity,
                                       subject_kind=subject_kind),
        })

    # Chart-level analysis (headlines, stelliums, dignities collection,
    # partile aspects, mutual receptions). Pass the normalized chart so
    # planet keys match the dignity table and aspect parser.
    moon = planets.get("Moon") if isinstance(planets.get("Moon"), dict) else {}
    moon_uncertain = bool(no_time and moon and (moon.get("uncertain") or moon_near_sign_edge(moon)))
    chart_for_analysis = chart
    if no_time:
        # Without a time the Moon's degree can be ~6.5° off: its aspects and
        # orbs are not reliable, so none are listed; houses are unknown.
        chart_for_analysis = dict(chart)
        chart_for_analysis["aspects"] = [a for a in chart.get("aspects") or []
                                         if "Moon" not in (a.get("planet1"), a.get("planet2"))]
        if moon_uncertain:
            chart_for_analysis["planets"] = {**planets, "Moon": {**moon, "uncertain": True}}
    analysis = analyze_chart(chart_for_analysis, time_known=not no_time)

    # Attach bespoke interpretation to every aspect — partile and tight.
    # Each aspect now carries an `interpretation: {title, meaning, keywords}`
    # field the frontend can render directly.
    partile = annotate_aspect_list(analysis["partile_aspects"])
    tight   = annotate_aspect_list(analysis["tight_aspects"])

    headlines = list(analysis["headlines"])
    ruler = None
    asc = angles.get("Ascendant")
    if time_known and subject_kind == "human" and asc and asc.get("sign"):
        ruler = chart_ruler(planets, asc["sign"], time_known=True)
        if ruler:
            headlines.insert(0, ruler["text"])
    if subject_kind == "pet" and current_lang() == "en":
        headlines = pet_adapt_headlines(headlines)

    # Polar births: Placidus was replaced (astro_calculator.calculate_houses).
    from astro_calculator import house_system_note
    houses = chart.get("houses") if isinstance(chart.get("houses"), dict) else {}
    hs = chart.get("house_system") or houses.get("house_system")
    hs_note = None if no_time else house_system_note(hs)
    if hs_note:
        headlines = [hs_note] + list(headlines)

    from astro_calculator import time_unknown_note, moon_uncertain_note
    time_note = time_unknown_note() if (no_time and subject_kind == "human") else None
    moon_note = None
    if moon_uncertain and moon.get("longitude") is not None and moon.get("sign"):
        moon_note = moon_uncertain_note(moon)

    return {
        "subject_kind":      subject_kind,
        "time_known":        not no_time,
        "time_note":         time_note,
        "moon_note":         moon_note,
        "chart_ruler":       ruler,
        "house_system":      None if no_time else (hs or None),
        "house_system_note": hs_note,
        "headlines":         headlines,
        "placements":        placements,
        "stelliums":         analysis["stelliums"],
        "partile_aspects":   partile,
        "tight_aspects":     tight,
        "mutual_receptions": analysis["mutual_receptions"],
        "dignities":         analysis["dignities"],
    }
