"""
Sabian Symbols — given a natal chart, return the symbol for each placement.

Each planet, plus Ascendant and MC, sits at a specific degree of the zodiac.
That degree carries a Sabian Symbol — a brief poetic image that reads like
a personalized koan.

The combination of Sun + Moon + Ascendant Sabian Symbols is often used as
a "core triplet" reading — the three images that together describe the
shape of one life.
"""

from typing import Dict, List, Optional

import natal_shape

from sabian_data import symbol_for_longitude
from planet_voices import voice as _voice
from i18n import current_lang, lower, strip_stop
import natal_i18n as nl


# Order in which we present points (most-to-least useful for a casual reader).
DEFAULT_POINT_ORDER = [
    "Sun", "Moon", "Ascendant", "Midheaven",
    "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn",
    "Uranus", "Neptune", "Pluto",
    "North Node",
]


def _get_longitude(natal_chart: Dict, key: str) -> Optional[float]:
    """Longitude of a planet / Ascendant / Midheaven in any chart shape the
    app sends (Ascendant usually sits under chart.houses.ascendant)."""
    return natal_shape.point_longitude(natal_chart, key)


def _placement_interpretation(point: str, sabian_entry: Dict) -> str:
    """Build a 2-3 sentence per-placement reading.

    Combines the planet's voice (what this point governs in a life) with
    the Sabian symbol's keyword and meaning so the user gets a concrete
    answer to "what does this image mean for MY Mars?".
    """
    lang = current_lang()
    if lang != "en":
        return _placement_i18n(lang, point, sabian_entry)
    v = _voice(point)
    keyword = (sabian_entry.get("keyword") or "").lower()

    # Pieces that combine cleanly into a flowing paragraph
    opening = (
        f"{point} is your {v['domain']} — {v['metaphor']}. "
        f"It {v['expressed']}."
    )

    # The meaning line is returned (and shown) on its own, so the paragraph
    # names the keyword only and never repeats the meaning sentence.
    bridge = f"At this degree it carries the energy of {keyword}. " if keyword else ""

    invitation = (
        f"Hold the image \"{sabian_entry.get('symbol','')}\" beside the "
        f"question of this point — \"{v['question']}\" — and notice what "
        f"surfaces. The symbol is the oracle the cosmos handed to your "
        f"{v['domain']}."
    )

    return f"{opening} {bridge}{invitation}".strip()


_ANGLES = ("Ascendant", "Midheaven")


def reading_for_natal(natal: Dict, points: Optional[List[str]] = None,
                      time_known: bool = True) -> Dict:
    """
    Walk through every requested point, look up its Sabian symbol, return
    a structured payload the front-end can render directly.

    time_known=False (or natal["time_known"] is False): the Ascendant and
    Midheaven are unknown, so they get no symbol (the 12:00 placeholder
    angles are never read). The Moon moves ~13°/day — its degree, and so its
    symbol, depends on the hour: it is kept, but flagged `uncertain`, and the
    note says its symbol is the noon degree (one of about 13 possible).
    When the Moon is also within 6.5° of a sign edge it is left out (its sign
    itself is not certain).

    Returns:
        {
          'symbols': [{'point': 'Sun', 'longitude': 198.78, 'sign': 'Libra',
                       'degree': 19, 'number': 199, 'symbol': "...",
                       'uncertain': False, ...}, ...],
          'core_triplet': [Sun, Moon, Ascendant],   # those present
          'narrative': {'intro': "...", 'core': "..."},
          'time_known': bool, 'omitted': [...], 'note': str | None,
          'sources': {'tradition': str, 'note': str},   # localized
        }
    """
    if isinstance(natal, dict) and natal.get("time_known") is False:
        time_known = False
    points = points or DEFAULT_POINT_ORDER
    omitted: List[str] = []
    symbols: List[Dict] = []
    for point in points:
        point = natal_shape.title_point(point)
        if not time_known and point in _ANGLES:
            if point not in omitted:
                omitted.append(point)
            continue
        lon = _get_longitude(natal, point)
        if lon is None:
            continue
        uncertain = False
        if not time_known and point == "Moon":
            from natal_interpreter import moon_near_sign_edge
            if moon_near_sign_edge({"longitude": lon}):
                omitted.append("Moon")
                continue
            uncertain = True
        entry = symbol_for_longitude(lon)
        # Per-placement contextual interpretation: "what this image
        # means for YOUR Sun/Moon/Mars/etc"
        placement = _placement_interpretation(point, entry)
        symbols.append({
            "point": point,
            "longitude": round(lon, 4),
            "uncertain": uncertain,
            "placement_interpretation": placement,
            **entry,
        })

    # Pull the core 3 if they're present
    by_point = {s["point"]: s for s in symbols}
    triplet = [by_point.get(p) for p in ("Sun", "Moon", "Ascendant") if p in by_point]

    narrative = _build_narrative(triplet)
    moon_uncertain = bool(by_point.get("Moon", {}).get("uncertain"))

    return {
        "symbols": symbols,
        "core_triplet": triplet,
        "narrative": narrative,
        "time_known": bool(time_known),
        "omitted": omitted,
        "note": _time_note(time_known, omitted, moon_uncertain),
        "sources": sources(),
    }


_NOTES = {
    "en": {"angles": "No birth time, so the Ascendant and Midheaven — and their symbols — can't be known; they are left out.",
           "moon_out": "The Moon was near a sign edge that day, so even its sign depends on the hour: its symbol is left out rather than guessed.",
           "moon_noon": "The Moon moves about 13° a day, so its symbol here is for the noon degree — one of several possible images for that day."},
    "tr": {"angles": "Doğum saati olmadığı için Yükselen ve Tepe Noktası — ve onların sembolleri — bilinemez; okumaya alınmadılar.",
           "moon_out": "Ay o gün bir burç sınırına yakındı; burcu bile saate bağlı. Bu yüzden sembolünü tahmin etmek yerine okumaya almadık.",
           "moon_noon": "Ay günde yaklaşık 13° ilerler; buradaki sembol öğle saatindeki dereceye aittir — o gün için mümkün olan birkaç imgeden biri."},
    "ru": {"angles": "Время рождения неизвестно, поэтому Асцендент и MC — и их символы — определить нельзя; они не включены.",
           "moon_out": "В тот день Луна была у границы знака, так что от часа зависит даже её знак: мы не угадываем её символ, а оставляем его в стороне.",
           "moon_noon": "Луна проходит около 13° в сутки, поэтому её символ здесь дан для полуденного градуса — это лишь один из нескольких возможных образов того дня."},
    "zh": {"angles": "没有出生时间，无法确定上升点和天顶及其符号，因此不纳入解读。",
           "moon_out": "那天月亮靠近星座交界处，连它所在的星座都取决于出生时刻，所以我们不猜测它的符号，暂不纳入。",
           "moon_noon": "月亮每天大约移动13°，这里给出的是正午度数的符号——只是那一天几个可能画面中的一个。"},
    "cs": {"angles": "Bez času narození nelze určit Ascendent a Medium coeli (MC) — ani jejich symboly; proto ve výkladu nejsou.",
           "moon_out": "Měsíc byl ten den blízko hranice znamení, takže na hodině závisí i jeho znamení: jeho symbol raději vynecháváme, než abychom hádali.",
           "moon_noon": "Měsíc urazí asi 13° za den, a tak je tu jeho symbol uveden pro polední stupeň — jeden z několika možných obrazů toho dne."},
    "hi": {"angles": "जन्म-समय न होने से लग्न और मध्याकाश (MC) — और उनके प्रतीक — जाने नहीं जा सकते; इसलिए इन्हें शामिल नहीं किया गया।",
           "moon_out": "उस दिन चंद्रमा राशि की सीमा के पास था, इसलिए उसकी राशि भी जन्म के घंटे पर निर्भर है: अनुमान लगाने के बजाय उसका प्रतीक छोड़ दिया गया है।",
           "moon_noon": "चंद्रमा दिन में लगभग 13° चलता है, इसलिए यहाँ उसका प्रतीक दोपहर के अंश का है — उस दिन की कई संभावित छवियों में से एक।"},
}


# Attribution shown with every reading (the image wording is our own).
_SOURCES = {
    "en": {"tradition": "Sabian Symbols — received by Marc Edmund Jones and Elsie Wheeler, San Diego, 1925",
           "note": "Image summaries and interpretations are the app's own wording."},
    "tr": {"tradition": "Sabian Sembolleri — Marc Edmund Jones ve Elsie Wheeler tarafından alındı, San Diego, 1925",
           "note": "İmge özetleri ve yorumlar uygulamanın kendi ifadesidir."},
    "ru": {"tradition": "Сабианские символы — получены Марком Эдмундом Джонсом и Элси Уилер, Сан-Диего, 1925",
           "note": "Краткие описания образов и толкования написаны авторами приложения."},
    "zh": {"tradition": "萨比恩符号——由马克·埃德蒙·琼斯与埃尔茜·惠勒接收，圣迭戈，1925年",
           "note": "画面概述与解读均为本应用自己的文字。"},
    "cs": {"tradition": "Sabiánské symboly — přijali Marc Edmund Jones a Elsie Wheelerová, San Diego, 1925",
           "note": "Shrnutí obrazů a výklady jsou vlastními slovy aplikace."},
    "hi": {"tradition": "सेबियन प्रतीक — Marc Edmund Jones और Elsie Wheeler द्वारा प्राप्त, सैन डिएगो, 1925",
           "note": "छवियों के सार और व्याख्याएँ ऐप के अपने शब्दों में हैं।"},
}


def sources() -> Dict[str, str]:
    return dict(_SOURCES.get(current_lang()) or _SOURCES["en"])


def _time_note(time_known: bool, omitted: List[str], moon_uncertain: bool) -> Optional[str]:
    if time_known:
        return None
    t = _NOTES.get(current_lang()) or _NOTES["en"]
    parts = []
    if any(p in _ANGLES for p in omitted):
        parts.append(t["angles"])
    if "Moon" in omitted:
        parts.append(t["moon_out"])
    elif moon_uncertain:
        parts.append(t["moon_noon"])
    return ("" if current_lang() == "zh" else " ").join(parts) or None


def _build_narrative(triplet: List[Dict]) -> Dict:
    """Three-symbol koan summary."""
    lang = current_lang()
    if lang != "en":
        return _narrative_i18n(lang, triplet)
    intro = (
        "Each degree of the zodiac carries its own Sabian Symbol — a brief "
        "poetic image from the set received by Marc Edmund Jones and Elsie "
        "Wheeler in 1925, summarised here in our own words. They read like "
        "personalised koans: each one is meant to be sat with rather than decoded."
    )

    if not triplet:
        return {"intro": intro, "core": ""}

    parts = []
    for s in triplet:
        if not s:
            continue
        parts.append(
            f"Your {s['point']} ({s['sign']} {s['degree']}°) — "
            f"\"{s['symbol']}\""
        )
    core = " · ".join(parts)

    if len(parts) == 3:
        closing = (
            "Three images. Together they sketch the shape of one life: "
            "what you are here to do (Sun), what you privately need (Moon), "
            "and how you arrive in any room (Ascendant). Sit with the "
            "image that startles you most — that is usually the one that "
            "knows you best."
        )
        core = f"{core}\n\n{closing}"

    return {"intro": intro, "core": core}


# ─── TR / RU / ZH / CS / HI ────────────────────────────────────────────────────
_T = {
    "tr": {
        "opening": "{planet} senin {domain} alanın — {metaphor}. Bu yerleşimde {planet} {expressed}.",
        "bridge_kw": "Bu derecede {keyword} enerjisini taşır.",
        "invitation": "“{symbol}” imgesini bu noktanın sorusunun yanına koy — “{question}” — ve neyin yüzeye çıktığını fark et. Bu sembol, evrenin senin {domain} alanına uzattığı kehanettir.",
        "intro": "Zodyakın her derecesinin kendi Sabian Sembolü vardır: 1925'te Marc Edmund Jones ve Elsie Wheeler'ın aktardığı imgelerden biri; burada kendi sözlerimizle kısaca özetlenmiş, şiirsel bir resim. Kişisel bir koan gibi okunurlar; her biri çözülmek için değil, üzerinde durup hissedilmek için vardır.",
        "core_item": "{planet} ({sign} {degree}°) — “{symbol}”",
        "closing": "Üç imge. Birlikte tek bir hayatın biçimini çizerler: burada ne yapmak için olduğun (Güneş), içten içe neye ihtiyaç duyduğun (Ay) ve herhangi bir odaya nasıl girdiğin (Yükselen). Seni en çok şaşırtan imgeyle kal — genellikle seni en iyi tanıyan odur.",
    },
    "ru": {
        "opening": "{planet} — это твоя сфера «{domain}», {metaphor}. Здесь {planet} {expressed}.",
        "bridge_kw": "На этом градусе {planet_short} несёт энергию «{keyword}».",
        "invitation": "Положи образ «{symbol}» рядом с вопросом этой точки — «{question}» — и заметь, что поднимется на поверхность. Этот символ — оракул, который космос вручил твоей сфере «{domain}».",
        "intro": "У каждого градуса зодиака есть свой сабианский символ — короткий поэтический образ, из набора, полученного Марком Эдмундом Джонсом и Элси Уилер в 1925 году; здесь он кратко пересказан нашими словами. Они читаются как личные коаны: с каждым нужно побыть, а не расшифровывать его.",
        "core_item": "{planet} ({sign} {degree}°) — «{symbol}»",
        "closing": "Три образа. Вместе они очерчивают форму одной жизни: ради чего ты здесь (Солнце), в чём ты втайне нуждаешься (Луна) и как ты входишь в любую комнату (Асцендент). Побудь с тем образом, который удивляет тебя сильнее всего, — обычно именно он знает тебя лучше всех.",
    },
    "zh": {
        "opening": "{planet}代表你的{domain}——{metaphor}。在这里，{planet}{expressed}。",
        "bridge_kw": "在这个度数上，它带着“{keyword}”的能量。",
        "invitation": "把“{symbol}”这个画面放在这个点的问题旁边——“{question}”——留意浮现出来的东西。这个符号，是宇宙交给你的{domain}的神谕。",
        "intro": "黄道上的每一度都有自己的萨比恩符号——出自1925年马克·埃德蒙·琼斯与埃尔茜·惠勒接收的那套符号，是一个简短而富有诗意的画面，这里用我们自己的话加以概括。它们读起来像专属于你的公案：每一个都需要你静静与之相处，而不是去破解。",
        "core_item": "你的{planet}（{sign} {degree}°）——“{symbol}”",
        "closing": "三个画面，一同勾勒出一个人生的形状：你来此要做什么（太阳）、你私下需要什么（月亮），以及你如何走进任何一个房间（上升点）。和最让你惊讶的那个画面待在一起——它通常是最懂你的那一个。",
    },    # cs: planet as nominative subject; domain inside „…“ (no case change).
    "cs": {
        "opening": "{planet} představuje tvou oblast „{domain}“ — {metaphor}. V tomto postavení {planet} {expressed}.",
        "bridge_kw": "Na tomto stupni nese {planet_short} energii „{keyword}“.",
        "invitation": "Polož obraz „{symbol}“ vedle otázky tohoto bodu — „{question}“ — a všimni si, co vyplouvá na povrch. Tento symbol je orákulum, které vesmír svěřil tvé oblasti „{domain}“.",
        "intro": "Každý stupeň zvěrokruhu má svůj sabiánský symbol — krátký básnický obraz ze souboru, který v roce 1925 přijali Marc Edmund Jones a Elsie Wheelerová; tady ho shrnujeme vlastními slovy. Čtou se jako osobní kóany: s každým je dobré chvíli pobýt, ne ho luštit.",
        "core_item": "{planet} ({sign} {degree}°) — „{symbol}“",
        "closing": "Tři obrazy. Společně načrtávají tvar jednoho života: proč jsi tady (Slunce), co ve skrytu potřebuješ (Měsíc) a jak vstupuješ do jakékoli místnosti (Ascendent). Pobuď s obrazem, který tě nejvíc překvapí — obvykle je to ten, který tě zná nejlépe.",
    },
    # hi: names before postpositions / inside “…”; sentences end with "।".
    "hi": {
        "opening": "{planet} आपके जीवन में “{domain}” का क्षेत्र है — {metaphor}। यहाँ {planet} {expressed}।",
        "bridge_kw": "इस अंश पर {planet_short} “{keyword}” की ऊर्जा लिए हुए है।",
        "invitation": "“{symbol}” छवि को इस बिंदु के प्रश्न — “{question}” — के साथ रखें और देखें कि भीतर क्या उभरता है। यह प्रतीक वह दैववाणी है, जो ब्रह्मांड ने आपके “{domain}” के क्षेत्र को सौंपी है।",
        "intro": "राशिचक्र के हर अंश का अपना सेबियन प्रतीक है — एक छोटी काव्यात्मक छवि, उस संग्रह से जिसे 1925 में मार्क एडमंड जोन्स और एल्सी व्हीलर ने प्राप्त किया था; यहाँ उसे हमारे अपने शब्दों में संक्षेप में कहा गया है। ये निजी कोआन की तरह पढ़े जाते हैं: हर एक के साथ ठहरना है, उसे सुलझाना नहीं।",
        "core_item": "{planet} ({sign} राशि, {degree}°) — “{symbol}”",
        "closing": "तीन छवियाँ। साथ मिलकर ये एक जीवन का आकार खींचती हैं: आप यहाँ किसलिए हैं (सूर्य), भीतर से आपको क्या चाहिए (चंद्रमा), और किसी भी कमरे में आपका आगमन कैसा होता है (लग्न)। जो छवि आपको सबसे ज़्यादा चौंकाए, उसके साथ ठहरें — अक्सर वही आपको सबसे अच्छी तरह जानती है।",
    },
}


def _placement_i18n(lang: str, point: str, e: Dict) -> str:
    t = _T[lang]
    v = nl.voice(lang, point) or {"domain": nl.planet(lang, point), "metaphor": "",
                                  "expressed": "", "question": ""}
    pname = nl.planet(lang, point)
    if lang in ("cs", "hi"):
        # The templates add their own full stop ("." / "।"): no doubled stops.
        v = {**v, "metaphor": strip_stop(v.get("metaphor", "")),
             "expressed": strip_stop(v.get("expressed", ""))}
    keyword = e.get("keyword") or ""
    if lang != "zh":
        keyword = lower(lang, keyword)
    parts = [t["opening"].format(planet=pname, **v)]
    if keyword:   # meaning is shown on its own line (no repeat)
        parts.append(t["bridge_kw"].format(keyword=keyword, planet_short=pname))
    symbol = e.get("symbol", "")
    if lang in ("cs", "hi"):
        symbol = strip_stop(symbol)   # quoted mid-sentence: no stop inside „…“ / “…”
    parts.append(t["invitation"].format(symbol=symbol, question=v["question"],
                                        domain=v["domain"]))
    return ("" if lang == "zh" else " ").join(parts)


def _narrative_i18n(lang: str, triplet: List[Dict]) -> Dict:
    t = _T[lang]
    items = [t["core_item"].format(planet=nl.planet(lang, s["point"]), sign=nl.sign(lang, s["sign"]),
                                   degree=s["degree"], symbol=s["symbol"])
             for s in triplet if s]
    core = " · ".join(items)
    if len(items) == 3:
        core = f"{core}\n\n{t['closing']}"
    return {"intro": t["intro"], "core": core}
