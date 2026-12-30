"""
One reader for the natal-chart payloads clients send back to the server.

The app posts charts in several shapes:

  • the /astrology/natal-chart response `chart` (what most pages send):
        {"planets": {"Sun": {...}, ...},
         "houses": {"houses": {...}, "ascendant": {...}, "midheaven": {...}},
         "aspects": [{"planet1", "planet2", "aspect", ...}]}
  • a flattened chart with top-level "ascendant" / "midheaven"
  • the natal page's display model: lower-case planet keys
        ("sun", "north_node"), "ascendantData" / "midheavenData", aspects as
        {"planets": ["sun", "moon"], "type": "square"}
  • a planets dict that carries the angles itself ("Ascendant", "MC")
  • a planets list: [{"name": "Sun", "longitude": ...}, ...]

Everything that reads a natal payload goes through these helpers so a field
is never silently missed because of the shape.
"""

from typing import Any, Dict, List, Optional

_ANGLE_ALIASES = {
    "ascendant": ("ascendant", "asc", "ascendantdata", "ascendant_data"),
    "midheaven": ("midheaven", "mc", "medium coeli", "midheavendata", "midheaven_data"),
}

ASPECT_NAMES = ("Conjunction", "Opposition", "Trine", "Square", "Sextile",
                "Quincunx", "Semisextile", "Semisquare", "Sesquiquadrate")
_ASPECT_BY_KEY = {a.lower(): a for a in ASPECT_NAMES}
_ASPECT_BY_KEY.update({"semi-sextile": "Semisextile", "semi-square": "Semisquare",
                       "sesquisquare": "Sesquiquadrate", "inconjunct": "Quincunx"})


def title_point(name: Any) -> Any:
    """'sun' → 'Sun', 'north_node' → 'North Node', 'mc' → 'Midheaven'."""
    if not isinstance(name, str):
        return name
    key = name.replace("_", " ").strip().lower()
    for canon, aliases in _ANGLE_ALIASES.items():
        if key in aliases:
            return canon.capitalize()
    return " ".join(part.capitalize() for part in key.split())


def aspect_name(name: Any) -> Any:
    """'square' / 'SQUARE' / 'Square' → 'Square' (unknown names title-cased)."""
    if not isinstance(name, str):
        return name
    key = name.strip().lower()
    return _ASPECT_BY_KEY.get(key) or key.capitalize()


def planets(natal: Optional[Dict]) -> Dict[str, Dict]:
    """The planets as {'Sun': {...}, 'North Node': {...}} whatever the shape."""
    if not isinstance(natal, dict):
        return {}
    raw = natal.get("planets") or {}
    out: Dict[str, Dict] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, dict):
                out[title_point(k)] = v
    elif isinstance(raw, list):
        for v in raw:
            if isinstance(v, dict) and isinstance(v.get("name") or v.get("planet"), str):
                out[title_point(v.get("name") or v.get("planet"))] = v
    return out


def _lon(entry: Any) -> Optional[float]:
    if isinstance(entry, dict) and entry.get("longitude") is not None:
        try:
            return float(entry["longitude"]) % 360
        except (TypeError, ValueError):
            return None
    return None


def angle(natal: Optional[Dict], which: str) -> Optional[Dict]:
    """The Ascendant / Midheaven entry ({sign, degree, longitude, ...}) or None."""
    if not isinstance(natal, dict):
        return None
    which = which.lower()
    aliases = _ANGLE_ALIASES[which]
    houses = natal.get("houses") if isinstance(natal.get("houses"), dict) else {}
    candidates = [natal.get(k) for k in natal if isinstance(k, str) and k.lower() in aliases]
    candidates += [houses.get(k) for k in houses if isinstance(k, str) and k.lower() in aliases]
    pl = planets(natal)
    candidates.append(pl.get(which.capitalize()))
    for c in candidates:
        if _lon(c) is not None:
            return c
    return None


def point_longitude(natal: Optional[Dict], key: str) -> Optional[float]:
    """Ecliptic longitude of a planet or angle, or None if the chart lacks it."""
    canon = title_point(key)
    if canon in ("Ascendant", "Midheaven"):
        return _lon(angle(natal, canon))
    return _lon(planets(natal).get(canon))


NODE_AXIS = frozenset(("North Node", "South Node"))


def aspects(natal: Optional[Dict]) -> List[Dict]:
    """Aspects as {'planet1','planet2','aspect','orb', ...} with canonical
    names; the North/South Node opposition (always exact) is dropped."""
    if not isinstance(natal, dict):
        return []
    out: List[Dict] = []
    for a in natal.get("aspects") or []:
        if not isinstance(a, dict):
            continue
        if isinstance(a.get("planets"), (list, tuple)) and len(a["planets"]) >= 2:
            item = {"planet1": a["planets"][0], "planet2": a["planets"][1],
                    "aspect": a.get("type") or a.get("aspect", ""), "orb": a.get("orb", 0)}
            for extra in ("applying", "phase", "angle"):
                if extra in a:
                    item[extra] = a[extra]
        else:
            item = dict(a)
            if "aspect" not in item and "type" in item:
                item["aspect"] = item["type"]
        item["planet1"] = title_point(item.get("planet1"))
        item["planet2"] = title_point(item.get("planet2"))
        item["aspect"] = aspect_name(item.get("aspect", ""))
        if frozenset((item["planet1"], item["planet2"])) == NODE_AXIS:
            continue
        out.append(item)
    return out
