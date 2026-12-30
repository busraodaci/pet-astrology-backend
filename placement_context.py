"""
placement_context — single source of truth for "what this placement means".

Combines planet_in_sign + planet_in_house + chart_analyzer.dignity_status
so that Transit, Synastry, Natal, and any future feature can all surface
the SAME interpretation when they refer to a placement.

Usage:
    ctx = placement_context("Sun", "Libra", 1)
    # returns {
    #   'sign_text':   {title, text, keywords},
    #   'house_text':  {title, text, keywords},
    #   'dignity':     None or {status, label, note, strength},
    #   'voice':       {domain, metaphor, question, expressed},
    # }
"""

from typing import Dict, Optional

from planet_in_sign  import interpret_planet_in_sign
from planet_in_house import interpret_planet_in_house
from chart_analyzer  import dignity_status
from planet_voices   import voice as planet_voice
from i18n            import current_lang
import natal_i18n as nl


def _voice(planet: str) -> Dict:
    """Planet voice in the request language (English fallback)."""
    lang = current_lang()
    if lang != "en":
        v = nl.voice(lang, planet)
        if v:
            return dict(v)
    return planet_voice(planet)


def placement_context(planet: str, sign: Optional[str] = None,
                      house: Optional[int] = None) -> Dict:
    """
    Return the full interpretation context for a placement.

    Any field not provided is omitted gracefully — e.g. asking for context
    of just (planet, sign) without a house still returns sign_text + dignity.
    """
    result: Dict = {
        "voice": _voice(planet),
    }

    if sign:
        result["sign_text"] = interpret_planet_in_sign(planet, sign)
        d = dignity_status(planet, sign)
        if d["status"] != "peregrine":
            result["dignity"] = {
                "status":   d["status"],
                "label":    d["label"],
                "note":     d["note"],
                "strength": d["strength"],
            }
        else:
            result["dignity"] = None

    if house is not None:
        result["house_text"] = interpret_planet_in_house(planet, int(house))

    return result


def enrich_aspect_with_natal_context(
    aspect: Dict,
    natal_planets: Dict,
    natal_role: str = "natal_planet",
) -> Dict:
    """
    For Transit Chart aspects: attach the natal planet's full placement
    context to each aspect so the front-end can render "this transit hits
    your natal X (in sign Y, house Z, dignity W)".

    Args:
        aspect:        an aspect dict (must have a key naming the natal
                       planet — default 'natal_planet').
        natal_planets: chart.planets dict — { 'Sun': {sign, house, ...}, ... }.
        natal_role:    which key in `aspect` references the natal planet.

    Returns the same aspect dict with `natal_context` attached.
    """
    nplanet = aspect.get(natal_role)
    if not nplanet:
        return aspect
    n_data = natal_planets.get(nplanet) or {}
    n_sign = n_data.get("sign")
    n_house = n_data.get("house")
    aspect["natal_context"] = placement_context(nplanet, n_sign, n_house)
    return aspect


def compact_context(planet: str, sign: Optional[str] = None,
                    house: Optional[int] = None) -> Dict:
    """Facts only — {sign, house, dignity: {status, label} | None}.

    For cards about two charts or about a transit: the natal single-chart
    paragraphs ("your Moon in Leo needs …") describe one person's inner
    life and must not be reused there (and repeating them per aspect only
    bloats the payload)."""
    out: Dict = {"sign": sign, "house": int(house) if isinstance(house, int) else None,
                 "dignity": None}
    if sign:
        d = dignity_status(planet, sign)
        if d["status"] != "peregrine":
            out["dignity"] = {"status": d["status"], "label": d["label"]}
    return out


def enrich_synastry_aspect_with_contexts(
    aspect: Dict,
    chart1_planets: Dict,
    chart2_planets: Dict,
) -> Dict:
    """
    For Synastry Chart aspects: attach both persons' placement facts
    (sign, house, dignity label) — no natal paragraphs, see compact_context.
    Angles (Ascendant / Midheaven) carry their sign only.
    """
    for key, planets in (("person1", chart1_planets), ("person2", chart2_planets)):
        p = aspect.get(f"{key}_planet")
        if not p:
            continue
        d = planets.get(p) or {}
        aspect[f"{key}_context"] = compact_context(p, d.get("sign"), d.get("house"))
    return aspect
