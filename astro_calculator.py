"""
Corrected Astrological Calculations - Aligned with Professional Software
"""

import swisseph as swe
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from timezonefinder import TimezoneFinder
import pytz
import logging
import threading

from i18n import current_lang

swe.set_ephe_path(None)

SIGNS = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 
         'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']

PLANETS = {
    'Sun': swe.SUN,
    'Moon': swe.MOON,
    'Mercury': swe.MERCURY,
    'Venus': swe.VENUS,
    'Mars': swe.MARS,
    'Jupiter': swe.JUPITER,
    'Saturn': swe.SATURN,
    'Uranus': swe.URANUS,
    'Neptune': swe.NEPTUNE,
    'Pluto': swe.PLUTO,
    'North Node': swe.TRUE_NODE,
    # Chiron is not listed: it needs the asteroid file seas_18.se1, which is
    # not bundled (Swiss Ephemeris data files are AGPL / commercial licence).
    # Under the built-in Moshier ephemeris swe.calc_ut(CHIRON) fails, so it was
    # never actually computed — listing it only made screens claim it.
}

# The lunar nodes are always exactly opposite each other: that is geometry,
# not an aspect, so the pair is never listed.
NODE_AXIS = frozenset(('North Node', 'South Node'))

ASPECTS = {
    'Conjunction': (0, 8),
    'Opposition': (180, 8),
    'Trine': (120, 8),
    'Square': (90, 7),
    'Sextile': (60, 6),
    'Quincunx': (150, 3),
    'Semisextile': (30, 2),
    'Semisquare': (45, 2),
    'Sesquiquadrate': (135, 2)
}


def decimal_to_dms(decimal: float, round_seconds: bool = True,
                   limit: Optional[int] = None) -> Tuple[int, int, int]:
    """
    Convert decimal degrees to degrees, minutes, seconds (seconds rounded).

    `limit` (30 for a position inside a sign): rounding never carries the
    value up to the limit — 29°59'59.7" stays 29°59'59" instead of showing
    "30°00'" in the old sign (the longitude itself is still in that sign).
    """
    is_negative = decimal < 0
    decimal = abs(decimal)
    
    degrees = int(decimal)
    minutes_decimal = (decimal - degrees) * 60
    minutes = int(minutes_decimal)
    seconds_decimal = (minutes_decimal - minutes) * 60
    
    if round_seconds:
        seconds = round(seconds_decimal)
    else:
        seconds = int(seconds_decimal)
    
    if seconds >= 60:
        seconds -= 60
        minutes += 1
    if minutes >= 60:
        minutes -= 60
        degrees += 1
    if limit is not None and degrees >= limit:
        degrees, minutes, seconds = limit - 1, 59, 59

    return degrees, minutes, seconds


def decimal_to_dm(decimal: float, limit: Optional[int] = 30) -> Tuple[int, int]:
    """
    Convert a position inside a sign (0 ≤ x < 30) to degrees and minutes.

    Minutes are rounded, but never up to the next sign: 29°59.6' shows as
    29°59' (rounding it to "30°00'" would print a degree that belongs to the
    following sign next to this sign's name). Pass limit=None for values that
    are not positions in a sign.
    """
    degrees = int(decimal)
    minutes_decimal = (decimal - degrees) * 60
    minutes = round(minutes_decimal)

    if minutes >= 60:
        minutes = 0
        degrees += 1
    if limit is not None and degrees >= limit:
        degrees, minutes = limit - 1, 59

    return degrees, minutes


def get_sign_from_longitude(longitude: float) -> Tuple[str, float]:
    """Get zodiac sign and position within sign from ecliptic longitude."""
    longitude = longitude % 360
    sign_index = int(longitude / 30)
    degree_in_sign = longitude % 30
    return SIGNS[sign_index], degree_in_sign


# One TimezoneFinder for the whole process. Building one loads the timezone
# polygons (~1 s and tens of MB), so it must not happen per request. Created
# lazily on first use; the lock makes creation and lookups thread-safe
# (endpoints call this from worker threads, see server.py / persons_routes.py).
_TF = None
_TF_LOCK = threading.Lock()


def _timezone_finder() -> TimezoneFinder:
    global _TF
    if _TF is None:
        with _TF_LOCK:
            if _TF is None:
                _TF = TimezoneFinder()
    return _TF


def warm_timezone_finder() -> None:
    """Build the finder and run one lookup (loads the polygon data) ahead of
    the first request; server.py calls it in a worker thread at startup."""
    tf = _timezone_finder()
    with _TF_LOCK:
        tf.timezone_at(lat=41.0, lng=29.0)


def get_timezone_for_location(lat: float, lon: float, date: datetime) -> str:
    """Get timezone for given coordinates at a specific date.

    Blocking (polygon lookup; ~1 s the very first time): call it from a worker
    thread in async code (asyncio.to_thread)."""
    tf = _timezone_finder()
    with _TF_LOCK:
        tz_name = tf.timezone_at(lat=lat, lng=lon)
    
    if tz_name and (tz_name == 'Europe/Moscow' or tz_name == 'Asia/Istanbul'):
        if 36 <= lat <= 42 and 26 <= lon <= 45:
            tz_name = 'Europe/Istanbul'
    
    if tz_name:
        try:
            tz = pytz.timezone(tz_name)
            dt_to_check = date.replace(hour=12, minute=0, second=0)
            dt_with_tz = tz.localize(dt_to_check)
            offset = dt_with_tz.strftime('%z')
            
            hours = int(offset[1:3])
            minutes = int(offset[3:5])
            sign = '+' if offset[0] == '+' else '-'
            
            if minutes > 0:
                return f"UTC{sign}{hours}:{minutes:02d}"
            else:
                return f"UTC{sign}{hours}"
        except Exception as e:
            # Type only: the message can echo the place / date (personal data).
            logging.getLogger(__name__).warning("Timezone calculation error: %s", type(e).__name__)
            return "UTC+0"
    
    return "UTC+0"


def calculate_julian_day(date: datetime, timezone_offset: float = 0) -> float:
    """Calculate Julian Day for given datetime."""
    utc_date = date - timedelta(hours=timezone_offset)
    
    jd = swe.julday(
        utc_date.year,
        utc_date.month,
        utc_date.day,
        utc_date.hour + utc_date.minute / 60.0 + utc_date.second / 3600.0
    )
    return jd


HOUSE_SYSTEM_NAMES = {'P': 'Placidus', 'O': 'Porphyry', 'W': 'Whole Sign'}


def calculate_houses(jd: float, lat: float, lon: float, house_system: str = 'P') -> Dict:
    """
    Calculate house cusps and angles.

    swe.houses() returns cusps as a 12-element tuple (0-11).
    cusps[0] = House 1, cusps[1] = House 2, etc.

    Placidus (the default) is undefined inside the polar circles (about
    |latitude| > 66.5°, depending on date): some ecliptic degrees never rise.
    swe.houses then raises; we fall back to Porphyry (each quadrant between
    the true Ascendant and MC trisected), the usual choice of desktop
    software, and report it in `house_system`.
    """
    used = house_system
    try:
        cusps, ascmc = swe.houses(jd, lat, lon, house_system.encode())
    except swe.Error:
        used = 'O'
        cusps, ascmc = swe.houses(jd, lat, lon, b'O')

    ascendant_lon = ascmc[0]
    mc_lon = ascmc[1]

    asc_sign, asc_degree = get_sign_from_longitude(ascendant_lon)
    mc_sign, mc_degree = get_sign_from_longitude(mc_lon)

    asc_deg, asc_min = decimal_to_dm(asc_degree)
    mc_deg, mc_min = decimal_to_dm(mc_degree)

    house_data = {}
    # cusps array: index 0 = House 1, index 1 = House 2, etc.
    for i in range(12):
        cusp_lon = cusps[i]
        sign, degree = get_sign_from_longitude(cusp_lon)
        deg, mins = decimal_to_dm(degree)
        house_data[f"House_{i+1}"] = {
            "sign": sign,
            "degree": deg,
            "minutes": mins,
            "longitude": cusp_lon
        }

    return {
        "houses": house_data,
        "ascendant": {
            "sign": asc_sign,
            "degree": asc_deg,
            "minutes": asc_min,
            "longitude": ascendant_lon
        },
        "midheaven": {
            "sign": mc_sign,
            "degree": mc_deg,
            "minutes": mc_min,
            "longitude": mc_lon
        },
        "house_system": HOUSE_SYSTEM_NAMES.get(used, used),
    }


# Shown with the reading when Placidus had to be replaced (polar latitudes).
HOUSE_SYSTEM_NOTE = {
    "en": ("Born above the polar circle: Placidus houses can't be drawn at this "
           "latitude (some degrees of the zodiac never rise there), so this chart "
           "uses Porphyry houses. The Ascendant and Midheaven are exact; the "
           "house cusps in between follow the Porphyry method."),
    "tr": ("Doğum yeri kutup dairesinin ötesinde: bu enlemde Placidus evleri "
           "çizilemez (burçların bazı dereceleri orada hiç doğmaz), bu yüzden "
           "harita Porphyry ev sistemiyle hesaplandı. Yükselen ve Tepe Noktası "
           "kesindir; aradaki ev başlangıçları Porphyry yöntemine göredir."),
    "ru": ("Место рождения — за полярным кругом: на этой широте дома по Плациду "
           "построить нельзя (некоторые градусы зодиака там никогда не восходят), "
           "поэтому в карте используется система домов Порфирия. Асцендент и MC "
           "точные; промежуточные куспиды домов рассчитаны по методу Порфирия."),
    "zh": ("出生地位于极圈以内：在这个纬度无法使用普拉西度宫位制"
           "（黄道上有些度数在那里永远不会升起），因此本星盘改用波菲力宫位制。"
           "上升点和天顶是精确的；其余宫头按波菲力法划分。"),
    "cs": ("Místo narození leží za polárním kruhem: v této zeměpisné šířce nelze "
           "domy podle Placida vykreslit (některé stupně zvěrokruhu tam nikdy "
           "nevycházejí), proto tento horoskop používá domy podle Porfyria (Porphyry). "
           "Ascendent a Medium coeli jsou přesné; hrany domů mezi nimi se řídí "
           "Porfyriovou metodou."),
    "hi": ("जन्म स्थान ध्रुवीय वृत्त से ऊपर है: इस अक्षांश पर प्लेसिडस भाव नहीं "
           "बनाए जा सकते (राशिचक्र के कुछ अंश वहाँ कभी उदित नहीं होते), इसलिए "
           "इस कुंडली में पोर्फिरी (Porphyry) भाव पद्धति इस्तेमाल की गई है। लग्न और मध्याकाश "
           "सटीक हैं; इनके बीच की भाव संधियाँ पोर्फिरी पद्धति से निकाली गई हैं।"),
}


def house_system_note(house_system: str, lang: Optional[str] = None) -> Optional[str]:
    """Localized note when the chart is not in Placidus; None otherwise."""
    if not house_system or house_system == 'Placidus':
        return None
    lang = lang or current_lang()
    return HOUSE_SYSTEM_NOTE.get(lang) or HOUSE_SYSTEM_NOTE["en"]


def calculate_planet_position(planet_id: int, jd: float) -> Dict:
    """Calculate position of a single planet with proper rounding."""
    calc_flags = swe.FLG_MOSEPH | swe.FLG_SPEED
    result, flags = swe.calc_ut(jd, planet_id, calc_flags)

    longitude = result[0]
    latitude = result[1]
    distance = result[2]
    speed_lon = result[3]

    sign, degree_in_sign = get_sign_from_longitude(longitude)
    deg, mins, secs = decimal_to_dms(degree_in_sign, limit=30)

    try:
        eq_flags = swe.FLG_MOSEPH | swe.FLG_SPEED | swe.FLG_EQUATORIAL
        eq_result, _ = swe.calc_ut(jd, planet_id, eq_flags)
        declination = eq_result[1]
        dec_deg, dec_min, dec_sec = decimal_to_dms(abs(declination))
        declination_direction = "N" if declination >= 0 else "S"
        declination_str = f"{dec_deg:02d}°{dec_min:02d}'{dec_sec:02d}\" {declination_direction}"
    except Exception:
        dec_deg, dec_min, _ = decimal_to_dms(abs(latitude))
        declination_direction = "N" if latitude >= 0 else "S"
        declination_str = f"{dec_deg:02d}°{dec_min:02d}' {declination_direction}"

    is_retrograde = speed_lon < 0
    speed_abs = abs(speed_lon)
    speed_deg, speed_min, speed_sec = decimal_to_dms(speed_abs)
    speed_str = f"{speed_deg:02d}°{speed_min:02d}'{speed_sec:02d}\""
    if is_retrograde:
        speed_str = f"-{speed_str}"

    return {
        "sign": sign,
        "degree": deg,
        "minutes": mins,
        "seconds": secs,
        "longitude": longitude,
        "speed": speed_abs,
        "speed_formatted": speed_str,
        "retrograde": is_retrograde,
        "latitude": latitude,
        "declination": declination_str
    }


def get_house_for_planet(planet_lon: float, house_cusps: Dict) -> int:
    """Determine which house a planet is in."""
    cusps_list = [(int(h.split('_')[1]), house_cusps['houses'][h]['longitude']) 
                  for h in house_cusps['houses']]
    cusps_list.sort(key=lambda x: x[0])
    
    if len(cusps_list) < 2:
        return 1
    
    for i in range(len(cusps_list)):
        current_house = cusps_list[i][0]
        current_cusp = cusps_list[i][1]
        next_cusp = cusps_list[(i + 1) % len(cusps_list)][1]
        
        if next_cusp < current_cusp:
            next_cusp += 360
            test_lon = planet_lon if planet_lon >= current_cusp else planet_lon + 360
        else:
            test_lon = planet_lon
        
        if current_cusp <= test_lon < next_cusp:
            return current_house
    
    return 1


def _signed_speed(pos: Dict) -> Optional[float]:
    """Longitude speed in °/day with its sign (positions store |speed| + retrograde)."""
    sp = pos.get('speed')
    if sp is None:
        return None
    sp = abs(float(sp))
    return -sp if pos.get('retrograde') else sp


def is_applying(pos1: Dict, pos2: Dict, aspect_angle: float) -> Optional[bool]:
    """True if the aspect is tightening (applying), False if separating,
    None when a speed is unknown.

    d = lon1 - lon2 folded into (-180, 180]; separation = |d|,
    orb = | |d| - aspect_angle |. d|d|/dt = sign(d)·(v1 - v2), and the orb
    shrinks when that rate has the opposite sign of (|d| - aspect_angle).
    """
    v1, v2 = _signed_speed(pos1), _signed_speed(pos2)
    if v1 is None or v2 is None:
        return None
    d = (pos1['longitude'] - pos2['longitude']) % 360
    if d > 180:
        d -= 360
    sep = abs(d)
    rel = v1 - v2
    d_sep = rel if d >= 0 else -rel
    if aspect_angle == 0:
        return d_sep < 0
    if aspect_angle == 180:
        return d_sep > 0
    if sep == aspect_angle or rel == 0:
        return False
    d_orb = d_sep if sep > aspect_angle else -d_sep
    return d_orb < 0


def calculate_aspects(planet_positions: Dict) -> List[Dict]:
    """Calculate aspects between planets (natal chart).

    `applying` comes from the two bodies' daily motion (True = still
    tightening, False = separating); `phase` says the same in words. The
    North/South Node opposition is geometry, not an aspect, and is skipped.
    """
    aspects_list = []
    planet_names = list(planet_positions.keys())

    for i, planet1 in enumerate(planet_names):
        for planet2 in planet_names[i+1:]:
            if frozenset((planet1, planet2)) == NODE_AXIS:
                continue
            lon1 = planet_positions[planet1]['longitude']
            lon2 = planet_positions[planet2]['longitude']

            angle = abs(lon1 - lon2)
            if angle > 180:
                angle = 360 - angle

            for aspect_name, (aspect_angle, orb) in ASPECTS.items():
                if abs(angle - aspect_angle) <= orb:
                    actual_orb = abs(angle - aspect_angle)
                    applying = is_applying(planet_positions[planet1],
                                           planet_positions[planet2], aspect_angle)
                    aspects_list.append({
                        "planet1": planet1,
                        "planet2": planet2,
                        "aspect": aspect_name,
                        "angle": aspect_angle,
                        "orb": round(actual_orb, 2),
                        "applying": bool(applying),
                        "phase": None if applying is None
                                 else ("applying" if applying else "separating"),
                    })
                    break

    return aspects_list


# ─── Unknown birth time ──────────────────────────────────────────────
# Without a time the chart is cast for local noon: planets are right to
# within half a day of motion, but houses, Ascendant and Midheaven are
# unknown, and the Moon (≈13°/day) may have been in the neighbouring sign
# when it lies within 6.5° of a sign edge.
MOON_EDGE_MARGIN = 6.5
SUN_EDGE_MARGIN = 0.5   # the Sun moves ~1°/day: ±0.5° over half a day

TIME_UNKNOWN_NOTE = {
    "en": ("Birth time not known: this chart is cast for local noon. Planet "
           "signs are reliable; houses, the Ascendant and the Midheaven are "
           "left out because they change every few minutes."),
    "tr": ("Doğum saati bilinmiyor: bu harita yerel öğle saatine göre çizildi. "
           "Gezegenlerin burçları güvenilir; evler, Yükselen ve Tepe Noktası "
           "birkaç dakikada bir değiştiği için dahil edilmedi."),
    "ru": ("Время рождения неизвестно: карта построена на местный полдень. "
           "Знаки планет надёжны; дома, Асцендент и MC не показаны, потому что "
           "они меняются каждые несколько минут."),
    "zh": ("出生时间未知：本星盘按当地正午起盘。行星所在星座是可靠的；"
           "宫位、上升点和天顶每隔几分钟就会变化，因此不予显示。"),
    "cs": ("Čas narození není známý: horoskop je sestavený na místní poledne. "
           "Znamení planet jsou spolehlivá; domy, Ascendent a Medium coeli jsou "
           "vynechané, protože se mění každých pár minut."),
    "hi": ("जन्म समय पता नहीं है: यह कुंडली स्थानीय दोपहर 12 बजे के लिए बनाई गई है। "
           "ग्रहों की राशियाँ भरोसेमंद हैं; भाव, लग्न और मध्याकाश हर कुछ मिनट में "
           "बदल जाते हैं, इसलिए उन्हें शामिल नहीं किया गया है।"),
}

MOON_UNCERTAIN_NOTE = {
    "en": ("The Moon is close to a sign edge: without a birth time it may "
           "have been in {other} instead of {sign}. Read both and see which "
           "fits."),
    "tr": ("Ay bir burç sınırına yakın: doğum saati olmadan {sign} yerine "
           "{other} burcunda da olabilir. İkisini de oku, hangisi sana "
           "uyuyor bak."),
    "ru": ("Луна близко к границе знака: без времени рождения она могла быть "
           "не в знаке {sign}, а в знаке {other}. Прочитай оба варианта и "
           "посмотри, какой тебе ближе."),
    "zh": ("月亮靠近星座交界：没有出生时间时，它也可能落在{other}而不是{sign}。"
           "两种解读都读一读，看看哪一种更像你。"),
    # cs: {sign}/{other} are filled with the locative phrase ("ve Lvu", "v Raku")
    # by moon_uncertain_note(), so the template needs no case change.
    "cs": ("Měsíc je blízko hranice znamení: bez času narození mohl být také "
           "{other}, a ne {sign}. Přečti si obě varianty a podívej se, která ti "
           "sedí víc."),
    "hi": ("चंद्रमा राशि की सीमा के पास है: जन्म समय के बिना यह {sign} राशि के "
           "बजाय {other} राशि में भी हो सकता था। दोनों को पढ़ें और देखें कि कौन-सी "
           "आपसे ज़्यादा मेल खाती है।"),
}


def near_sign_edge(longitude: float, margin: float) -> bool:
    """True if `longitude` lies within `margin`° of a sign boundary."""
    pos = float(longitude) % 30
    return pos < margin or pos >= 30 - margin


def neighbour_sign(longitude: float) -> str:
    """The sign on the near side of the closest sign boundary."""
    idx = int((longitude % 360) // 30)
    pos = longitude % 30
    return SIGNS[(idx - 1) % 12] if pos < 15 else SIGNS[(idx + 1) % 12]


def moon_uncertain_note(moon: Dict, lang: Optional[str] = None) -> str:
    from natal_i18n import sign as _sign, sign_in as _sign_in
    lang = lang or current_lang()
    tpl = MOON_UNCERTAIN_NOTE.get(lang) or MOON_UNCERTAIN_NOTE["en"]
    # Czech needs the locative ("ve Lvu"), which sign_in() builds.
    name = _sign_in if lang == "cs" else _sign
    return tpl.format(sign=name(lang, moon["sign"]),
                      other=name(lang, neighbour_sign(moon["longitude"])))


def time_unknown_note(lang: Optional[str] = None) -> str:
    lang = lang or current_lang()
    return TIME_UNKNOWN_NOTE.get(lang) or TIME_UNKNOWN_NOTE["en"]


def _parse_time(birth_time) -> Optional[Tuple[int, int]]:
    """'HH:MM' → (h, m); None / '' / 'unknown' → None (time not known)."""
    if birth_time is None:
        return None
    t = str(birth_time).strip()
    if not t or t.lower() in ("unknown", "none", "null"):
        return None
    hour, minute = map(int, t.split(':')[:2])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("birth_time out of range")
    return hour, minute


# ─── Local mean time before standard time ───────────────────────────
# Before a place adopted standard (zone) time, clocks showed local mean
# time: UT + longitude/15 h. The tz database gives such dates the LMT of the
# zone's reference city (Berlin +0:53:28 for all of Germany), which is wrong
# for any other town — Ulm (10°E) was at +0:40, so Einstein's 11:30 LMT would
# be cast 13 minutes off. Births before the zone's first transition are
# therefore re-timed with the birthplace's own longitude.
_LMT_CHECK_BEFORE_YEAR = 1985   # every zone had standard time by then


def _zone_first_standard_utc(lat: float, lon: float):
    """UTC datetime of the zone's first switch away from LMT, or None."""
    return _zone_first_standard_utc_cached(round(lat, 3), round(lon, 3))


from functools import lru_cache  # noqa: E402


@lru_cache(maxsize=4096)
def _zone_first_standard_utc_cached(lat: float, lon: float):
    tf = _timezone_finder()
    with _TF_LOCK:
        name = tf.timezone_at(lat=lat, lng=lon)
    if not name:
        return None
    try:
        tz = pytz.timezone(name)
    except Exception:
        return None
    trans = getattr(tz, "_utc_transition_times", None)
    info = getattr(tz, "_transition_info", None)
    if not trans or not info or len(trans) < 2 or info[0][2] != "LMT":
        return None
    return trans[1]


def lmt_offset_hours(longitude: float) -> float:
    """Local mean time offset from UT in hours (east positive)."""
    return longitude / 15.0


def effective_timezone_offset(birth_local: datetime, latitude: float, longitude: float,
                              timezone_offset: float) -> Tuple[float, str]:
    """(offset in hours, 'LMT' | 'standard') actually used for the chart."""
    if birth_local.year >= _LMT_CHECK_BEFORE_YEAR:
        return timezone_offset, "standard"
    first = _zone_first_standard_utc(latitude, longitude)
    if first is None:
        return timezone_offset, "standard"
    lmt = lmt_offset_hours(longitude)
    if birth_local - timedelta(hours=lmt) < first:
        return lmt, "LMT"
    return timezone_offset, "standard"


def calculate_natal_chart(
    birth_date: datetime,
    birth_time: Optional[str] = None,
    latitude: float = 0.0,
    longitude: float = 0.0,
    timezone_offset: float = 0
) -> Dict:
    """Calculate a natal chart with Swiss Ephemeris (Moshier).

    `birth_time` None / "" means the time is unknown: the chart is cast for
    local noon, `time_known` is False, and houses / Ascendant / Midheaven are
    left out (None). The Moon then carries `uncertain: True` when it lies
    within 6.5° of a sign edge (position from degrees + minutes).
    """
    hm = _parse_time(birth_time)
    time_known = hm is not None
    hour, minute = hm if time_known else (12, 0)
    birth_datetime = birth_date.replace(hour=hour, minute=minute, second=0, microsecond=0)

    tz_used, time_standard = effective_timezone_offset(
        birth_datetime, latitude, longitude, timezone_offset)
    jd = calculate_julian_day(birth_datetime, tz_used)
    house_data = calculate_houses(jd, latitude, longitude) if time_known else None

    planet_positions = {}
    north_node_data = None

    for planet_name, planet_id in PLANETS.items():
        planet_pos = calculate_planet_position(planet_id, jd)
        if house_data:
            planet_pos['house'] = get_house_for_planet(planet_pos['longitude'], house_data)
        planet_positions[planet_name] = planet_pos
        if planet_name == 'North Node':
            north_node_data = planet_pos

    if north_node_data:
        # The South Node is the point opposite the North Node: it moves with
        # it, so speed and direction are the North Node's (the true node is
        # usually retrograde but turns direct for short spells).
        south_node_lon = (north_node_data['longitude'] + 180) % 360
        sign, degree_in_sign = get_sign_from_longitude(south_node_lon)
        deg, mins, secs = decimal_to_dms(degree_in_sign, limit=30)

        planet_positions['South Node'] = {
            "sign": sign,
            "degree": deg,
            "minutes": mins,
            "seconds": secs,
            "longitude": south_node_lon,
            "speed": north_node_data['speed'],
            "speed_formatted": north_node_data['speed_formatted'],
            "retrograde": north_node_data['retrograde'],
            "latitude": -north_node_data['latitude'],
            "declination": north_node_data['declination'].replace('N', 'TEMP').replace('S', 'N').replace('TEMP', 'S'),
        }
        if house_data:
            planet_positions['South Node']['house'] = get_house_for_planet(south_node_lon, house_data)

    moon = planet_positions['Moon']
    moon_uncertain = (not time_known) and near_sign_edge(moon['longitude'], MOON_EDGE_MARGIN)
    if not time_known:
        moon['uncertain'] = moon_uncertain
        sun = planet_positions['Sun']
        sun['uncertain'] = near_sign_edge(sun['longitude'], SUN_EDGE_MARGIN)

    aspects = calculate_aspects(planet_positions)
    if not time_known:
        # The Moon's degree can be off by up to ~6.5° either way: its aspects
        # (and their orbs) are not reliable without a time.
        for a in aspects:
            if 'Moon' in (a['planet1'], a['planet2']):
                a['uncertain'] = True

    hs = house_data.get("house_system", "Placidus") if house_data else None
    result = {
        "time_known": time_known,
        "sun_sign": planet_positions['Sun']['sign'],
        "moon_sign": moon['sign'],
        "moon_uncertain": moon_uncertain,
        "ascendant_sign": house_data['ascendant']['sign'] if house_data else None,
        "planets": planet_positions,
        "houses": house_data,
        "aspects": aspects,
        "house_system": hs,
        "house_system_note": house_system_note(hs) if hs else None,
        "time_standard": time_standard,
        "timezone_offset_used": round(tz_used, 4),
        "calculation_date": datetime.now().isoformat()
    }
    if not time_known:
        result["time_note"] = time_unknown_note()
        result["moon_note"] = moon_uncertain_note(moon) if moon_uncertain else None
    return result


# ─── Synastry ────────────────────────────────────────────────────────
# Cross-chart orbs are tighter than natal ones: with two charts there are
# ~4× as many pairs, and wide contacts are noise. Majors 6° (7° when a Sun
# or Moon is involved; the sextile 4° / 5°), minor aspects only on request (2°), one node (the
# North Node: the South Node contact is the same axis), and the angles only
# when both birth times are known.
SYNASTRY_MAJORS = {"Conjunction": 0, "Opposition": 180, "Trine": 120,
                   "Square": 90, "Sextile": 60}
SYNASTRY_MINORS = {"Quincunx": 150, "Semisextile": 30, "Semisquare": 45,
                   "Sesquiquadrate": 135}
SYNASTRY_MAJOR_ORB = 6.0
SYNASTRY_LUMINARY_ORB = 7.0
SYNASTRY_MINOR_ORB = 2.0
LUMINARIES = frozenset(("Sun", "Moon"))
GENERATIONAL = frozenset(("Uranus", "Neptune", "Pluto"))
PERSONAL_POINTS = frozenset(("Sun", "Moon", "Mercury", "Venus", "Mars",
                             "Ascendant", "Midheaven"))


# The sextile, the weakest Ptolemaic aspect, gets a smaller orb than the
# other majors, as in most orb tables of the synastry and natal literature
# (e.g. Sakoian & Acker, The Astrologer's Handbook; Hand, Horoscope Symbols,
# on orbs scaled to aspect strength): 4°, 5° with a light. A Moon–Moon
# sextile at 5.4° is no longer listed as a bond.
SYNASTRY_SEXTILE_ORB = 4.0
SYNASTRY_SEXTILE_LUMINARY_ORB = 5.0


def synastry_orb_limit(p1: str, p2: str, aspect: str) -> float:
    if aspect in SYNASTRY_MINORS:
        return SYNASTRY_MINOR_ORB
    light = p1 in LUMINARIES or p2 in LUMINARIES
    if aspect == "Sextile":
        return SYNASTRY_SEXTILE_LUMINARY_ORB if light else SYNASTRY_SEXTILE_ORB
    return SYNASTRY_LUMINARY_ORB if light else SYNASTRY_MAJOR_ORB


def _synastry_points(chart: Dict, with_angles: bool) -> Dict[str, Dict]:
    pts = {k: v for k, v in (chart.get('planets') or {}).items()
           if k != 'South Node' and isinstance(v, dict) and v.get('longitude') is not None}
    houses = chart.get('houses') or {}
    if with_angles and houses:
        for key, name in (('ascendant', 'Ascendant'), ('midheaven', 'Midheaven')):
            ang = houses.get(key)
            if ang and ang.get('longitude') is not None:
                pts[name] = {"longitude": ang['longitude'], "sign": ang.get('sign')}
    return pts


def _time_known(chart: Dict) -> bool:
    return chart.get('time_known') is not False and bool(chart.get('houses'))


def calculate_synastry(
    chart1: Dict,
    chart2: Dict,
    relationship_type: str = "pet_owner",
    include_minor_aspects: bool = False,
) -> Dict:
    """Cross-chart aspects, harmony index and relationship-specific texts.

    Each aspect carries `interpretation` (the relationship lens: romantic,
    friendship, family, work or pet_owner) and `aspect_interpretation`
    (what this planet pair means between two people). Aspects of a Moon
    whose sign is uncertain (no birth time) are flagged `uncertain` and
    count half in the score.
    """
    import synastry_i18n as si
    rtype = si.normalize_type(relationship_type)
    both_times = _time_known(chart1) and _time_known(chart2)
    pts1 = _synastry_points(chart1, both_times)
    pts2 = _synastry_points(chart2, both_times)
    table = dict(SYNASTRY_MAJORS)
    if include_minor_aspects:
        table.update(SYNASTRY_MINORS)

    lang = current_lang()
    synastry_aspects = []
    unk1 = chart1.get('time_known') is False
    unk2 = chart2.get('time_known') is False
    for p1, d1 in pts1.items():
        for p2, d2 in pts2.items():
            # Outer planet to outer planet is a generation-to-generation
            # contact shared by everyone born in those years: not personal.
            if p1 in GENERATIONAL and p2 in GENERATIONAL:
                continue
            angle = abs(d1['longitude'] - d2['longitude']) % 360
            if angle > 180:
                angle = 360 - angle
            for aspect_name, aspect_angle in table.items():
                limit = synastry_orb_limit(p1, p2, aspect_name)
                actual_orb = abs(angle - aspect_angle)
                if actual_orb <= limit:
                    a = {
                        "person1_planet": p1,
                        "person2_planet": p2,
                        "aspect": aspect_name,
                        "orb": round(actual_orb, 2),
                        "max_orb": limit,
                    }
                    # Without a birth time the Moon's degree can be ~6.5° off.
                    if (p1 == 'Moon' and unk1) or (p2 == 'Moon' and unk2):
                        a["uncertain"] = True
                    a["weight"] = round(synastry_aspect_weight(a), 3)
                    a["interpretation"] = si.interpretation(lang, rtype, p1, p2, aspect_name)
                    a["aspect_interpretation"] = si.pair_reading(lang, rtype, p1, p2, aspect_name)
                    synastry_aspects.append(a)
                    break

    # Most meaningful first: personal-point contacts and tight orbs.
    synastry_aspects.sort(key=lambda a: (-abs(a["weight"]), a["orb"]))

    recommendations = si.recommendations(lang, rtype, synastry_aspects, chart1, chart2)

    import scoring
    h = scoring.harmony(synastry_raw_score(synastry_aspects, timed=both_times))
    centre, scale = synastry_curve(both_times)
    weights = [synastry_aspect_weight(a) for a in synastry_aspects]
    flow = sum(1 for w in weights if w > 0)
    growth = sum(1 for w in weights if w < 0)
    total = round(sum(weights), 1)
    return {
        "synastry_aspects": synastry_aspects,
        # counts for the summary (growth, never "challenging")
        "summary": {"total": len(synastry_aspects), "flow": flow,
                    "growth_points": growth, "neutral": len(weights) - flow - growth},
        # Same shape as the pet explanation, so the app's Why? shows numbers that add up.
        "explanation": {
            "components": [{"key": "aspects", "score": total, "weight": 100,
                            "contribution": total}],
            "weighted_average": total,
            "stretch": {"formula": "raw = 50 + 50 * tanh((total - centre) / scale)",
                        "centre": centre, "scale": scale,
                        "input": total, "raw_score": h["raw_score"]},
            "display": {"formula": "score = round(60 + 0.4 * raw)", "floor": 60, "span": 40,
                        "raw_score": h["raw_score"], "score": h["score"]},
            "band": {"key": h["band"]},
        },
        # harmony index 60–100 (scoring.py); raw_score keeps the 0–100 model value
        "compatibility_score": h["score"],
        "raw_score": h["raw_score"],
        "band": h["band"],
        "score_scale": h["score_scale"],
        "model_version": h["model_version"],
        "relationship_type": rtype,
        "angles_included": both_times,
        "recommendations": recommendations
    }


def get_synastry_interpretation(planet1: str, planet2: str, aspect: str,
                                relationship_type: str = "pet_owner") -> str:
    """Relationship-lens sentence for one synastry aspect (request language)."""
    import synastry_i18n as si
    return si.interpretation(current_lang(), si.normalize_type(relationship_type),
                             planet1, planet2, aspect)


def get_compatibility_recommendations(synastry_aspects: List[Dict], chart1: Dict, chart2: Dict,
                                      relationship_type: str = "pet_owner") -> Dict:
    """Strengths / growth points / practices for the relationship type."""
    import synastry_i18n as si
    return si.recommendations(current_lang(), si.normalize_type(relationship_type),
                              synastry_aspects, chart1, chart2)


# ─── Synastry score model ────────────────────────────────────────────
# Personal planets / angles outweigh outer planets in synastry.
PLANET_IMPORTANCE = {
    'Sun': 1.0, 'Moon': 1.0,
    'Mercury': 0.65, 'Venus': 0.95, 'Mars': 0.85,
    'Jupiter': 0.55, 'Saturn': 0.75,
    'Uranus': 0.40, 'Neptune': 0.40, 'Pluto': 0.55,
    'North Node': 0.65, 'South Node': 0.55, 'Chiron': 0.55,
    'Ascendant': 0.85, 'Midheaven': 0.65,
}

# Base aspect weights — signed. Conjunction handled by _conjunction_base.
ASPECT_BASE = {
    'Trine':           8.0,
    'Sextile':         5.0,
    'Square':         -6.0,
    'Opposition':     -4.0,    # often workable, less harsh than square
    'Quincunx':       -3.0,
    'Semisextile':     1.5,
    'Semisquare':     -2.0,
    'Sesquiquadrate': -2.0,
}

# Iconic synastry signatures get extra weight because they are what
# produces felt connection in real life.
AMPLIFIERS = {
    frozenset(('Sun',   'Moon')):  1.8,
    frozenset(('Moon',  'Moon')):  1.7,
    frozenset(('Venus', 'Mars')):  1.6,
    frozenset(('Sun',   'Venus')): 1.4,
    frozenset(('Venus', 'Moon')):  1.5,
    frozenset(('Sun',   'Sun')):   1.3,
    frozenset(('Sun',   'Ascendant')): 1.4,
    frozenset(('Moon',  'Ascendant')): 1.3,
    frozenset(('Venus', 'Ascendant')): 1.3,
    frozenset(('Sun',   'Midheaven')): 1.2,
    frozenset(('Saturn', 'Sun')):  1.2,   # binding, serious
    frozenset(('Saturn', 'Moon')): 1.2,
    frozenset(('Saturn', 'Venus')): 1.1,
}

MALEFICS = frozenset(('Mars', 'Saturn', 'Pluto'))
BINDING = frozenset(('Saturn', 'Pluto'))
OUTER_MIXED = frozenset(('Uranus', 'Neptune'))


def _conjunction_base(p1: str, p2: str) -> float:
    """Conjunctions take the colour of the planets that meet.

    Two malefics: friction. Saturn or Pluto with anything else: a binding,
    serious contact — loyalty and weight more than ease, so close to neutral
    (Hand, Planets in Composite; Sakoian & Acker). Mars: heat and drive,
    positive but not the easiest. Uranus / Neptune: excitement or idealism,
    mildly positive. Otherwise (luminaries, Mercury, Venus, Jupiter, nodes,
    angles) a conjunction is the strongest bond."""
    pair = {p1, p2}
    if p1 in MALEFICS and p2 in MALEFICS:
        return -3.5
    if pair & BINDING:
        return 0.5
    if 'Mars' in pair:
        return 4.0
    if pair & OUTER_MIXED:
        return 2.5
    return 6.5


def synastry_aspect_weight(a: Dict) -> float:
    """Signed contribution of one cross-chart aspect to the total."""
    p1 = a.get('person1_planet') or a.get('planet1')
    p2 = a.get('person2_planet') or a.get('planet2')
    asp = a.get('aspect')
    if not (p1 and p2 and asp):
        return 0.0
    limit = float(a.get('max_orb') or synastry_orb_limit(p1, p2, asp))
    orb = float(a.get('orb', limit))
    if asp == 'Conjunction':
        base = _conjunction_base(p1, p2)
    else:
        base = ASPECT_BASE.get(asp, 0.0)
        # Saturn / Pluto flowing aspects stabilise more than they delight.
        if base > 0 and ({p1, p2} & BINDING):
            base *= 0.6
    if base == 0.0:
        return 0.0
    # Tightness: 1.0 at orb 0, 0 at the orb limit, quadratic falloff.
    tightness = max(0.0, (1.0 - orb / limit)) ** 2 if limit > 0 else 0.0
    importance = (PLANET_IMPORTANCE.get(p1, 0.5) * PLANET_IMPORTANCE.get(p2, 0.5)) ** 0.5
    amp = AMPLIFIERS.get(frozenset((p1, p2)), 1.0)
    w = base * tightness * importance * amp
    if a.get('uncertain'):
        w *= 0.5
    return w


def synastry_total(aspects: List[Dict]) -> float:
    """Signed synastry total from a list of cross-chart aspects (unbounded;
    synastry_raw_score maps it to 0–100, scoring.display to 60–100).

    A weighted-aspect model in the tradition of the synastry literature
    (Davison, Sakoian & Acker, Hand):

      • each aspect type carries a signed weight — flowing aspects positive,
        hard aspects negative; conjunctions depend on the planets that meet
        (Saturn / Pluto contacts are binding, near neutral);
      • orb tightness: weight × (1 − orb/orb limit)² so loose aspects fade;
      • planet importance: personal planets and angles outweigh outer planets;
      • classic bond signatures (Sun–Moon, Moon–Moon, Venus–Mars …) are
        amplified;
      • the total maps sigmoidally to raw 0..100 (synastry_raw_score), then
        to the shared 60–100 harmony index (scoring.py).
    """
    return sum(synastry_aspect_weight(a) for a in (aspects or []))


# Raw human-synastry score 0–100: raw = 50 + 50·tanh((total − CENTER) / SCALE).
# Re-calibrated 2026-12-29 for the synastry orbs above (majors 6°/7°, no
# minors, one node, Saturn/Pluto conjunctions binding) on 2,000 random pairs
# (births 1950–2009, random time and place; outer–outer contacts skipped):
# median total 16.1, sd 14.0 → CENTER 17.1 / SCALE 26.6.
# Re-calibrated 2026-12-30 for the tighter sextile (4°/5°) on 2,000 random
# pairs (same recipe, seed 20261229): median total 11.9, sd 13.7. CENTER 13.0 /
# SCALE 26.2 keep the harmony-index bands at
# 14 % learning / 37 % growing / 34 % natural / 15 % soulmates.
SYNASTRY_CENTER = 13.0
SYNASTRY_SCALE = 26.2
# F4: when EITHER birth time is unknown there are no angle contacts and an
# unknown Moon counts half, so totals run lower (median 7.0 vs 12.7) and the
# timed constants gave such pairs ~3 % soulmates. Own constants, fitted by
# scripts/calibrate_synastry.py (2,000 pairs, seed 20261230, half one-time /
# half no-time unknown) to the same 14 / 37 / 34 / 15 % band split. The
# reading still carries the time note: the score is less certain, not lower.
SYNASTRY_CENTER_UNTIMED = 7.4
SYNASTRY_SCALE_UNTIMED = 19.2


def synastry_curve(timed: bool = True) -> tuple:
    return ((SYNASTRY_CENTER, SYNASTRY_SCALE) if timed
            else (SYNASTRY_CENTER_UNTIMED, SYNASTRY_SCALE_UNTIMED))


def synastry_raw_score(aspects: List[Dict], timed: bool = True) -> float:
    """Raw 0–100 synastry score (monotonic in synastry_total). `timed`:
    both birth times known (angles in play); else the untimed curve."""
    import math
    total = synastry_total(aspects)
    c, s = synastry_curve(timed)
    return round(50 + 50 * math.tanh((total - c) / s), 1)


def calculate_compatibility_score(aspects: List[Dict]) -> int:
    """Displayed compatibility (harmony index 60–100, see scoring.py)."""
    import scoring
    return scoring.display(synastry_raw_score(aspects))
