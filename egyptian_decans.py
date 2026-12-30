"""
Egyptian Decans — calculator + reading builder.

Given a natal chart (Sun, Moon, Ascendant longitudes), returns each
point's decan: the 10° slice of the ecliptic that point falls into.

The 36 decans are Egyptian (star groups of the night-hour star clocks,
Neugebauer & Parker); their planetary rulers are the later Hellenistic
Chaldean order. Reading the Sun, Moon and Ascendant decans together as a
"face combination" is this app's own method, and the intro says so
("In this reading, built on the 36 Egyptian decans…"); it is not presented
as ancient Egyptian doctrine.

Pure Python — no external dependencies.

Public API:
    decan_for_longitude(longitude)            → full decan dict
    decan_reading(natal_chart, time_known=True) → Sun + Moon + Asc decans
    face_combination_narrative(decans)         → 3-paragraph synthesis
"""

from typing import Dict, List, Optional

import natal_shape

from i18n import current_lang
import natal_i18n as nl

from egyptian_data import (
    DECANS,
    chaldean_ruler_for_decan,
    decan_index_for_longitude,
    get_decan_by_number,
)


# ─── Single-point lookup ─────────────────────────────────────────────

def decan_for_longitude(longitude: float) -> Dict:
    """Return the full decan dict for an ecliptic longitude (0..360)."""
    n = decan_index_for_longitude(longitude)
    decan = dict(get_decan_by_number(n))
    decan["ruler"] = chaldean_ruler_for_decan(n)
    decan["longitude"] = longitude % 360
    return decan


# ─── Multi-point reading (Sun / Moon / Ascendant) ────────────────────

def _get_longitude(natal_chart: Dict, key: str) -> Optional[float]:
    """Longitude of a planet / Ascendant / Midheaven in any chart shape the
    app sends (Ascendant usually sits under chart.houses.ascendant)."""
    return natal_shape.point_longitude(natal_chart, key)


def decan_reading(natal_chart: Dict, time_known: bool = True) -> Dict:
    """
    Build the user's "face combination" from a natal chart.

    time_known=False (or the chart itself says time_known: False): the
    Ascendant is unknown, so no Ascendant decan; the Moon moves ~13°/day, so
    its decan is left out when the Moon sits within 6.5° of a sign edge (it
    may have been in the neighbouring sign, so in another decan). `omitted`
    lists what was left out and `note` says why, in the request language.
    """
    if isinstance(natal_chart, dict) and natal_chart.get("time_known") is False:
        time_known = False
    sun_lon = _get_longitude(natal_chart, "Sun")
    moon_lon = _get_longitude(natal_chart, "Moon")
    asc_lon = _get_longitude(natal_chart, "Ascendant") if time_known else None

    omitted: List[str] = []
    moon_uncertain = False
    if not time_known:
        omitted.append("ascendant")
        if moon_lon is not None:
            from natal_interpreter import moon_near_sign_edge
            moon_data = natal_shape.planets(natal_chart).get("Moon") or {}
            moon_uncertain = moon_near_sign_edge(moon_data)
            if moon_uncertain:
                moon_lon = None
                omitted.append("moon")

    sun = decan_for_longitude(sun_lon) if sun_lon is not None else None
    moon = decan_for_longitude(moon_lon) if moon_lon is not None else None
    asc = decan_for_longitude(asc_lon) if asc_lon is not None else None

    return {
        "sun": sun,
        "moon": moon,
        "ascendant": asc,
        "time_known": bool(time_known),
        "moon_uncertain": moon_uncertain,
        "omitted": omitted,
        "note": _time_note(omitted),
        "narrative": face_combination_narrative({
            "sun": sun, "moon": moon, "ascendant": asc,
        }),
        "sources": sources(),
    }


# Reference for the decan names and the ruler scheme (localized).
_SOURCES = {
    "en": {"decan_names": "Decan names: E. A. Wallis Budge, The Gods of the Egyptians (1904)",
           "rulers": "Decan rulers: Chaldean order (Hellenistic tradition)"},
    "tr": {"decan_names": "Dekan adları: E. A. Wallis Budge, The Gods of the Egyptians (1904)",
           "rulers": "Dekan yöneticileri: Keldani sırası (Helenistik gelenek)"},
    "ru": {"decan_names": "Названия деканов: Э. А. Уоллис Бадж, «Боги египтян» (The Gods of the Egyptians, 1904)",
           "rulers": "Управители деканов: халдейский порядок (эллинистическая традиция)"},
    "zh": {"decan_names": "十度区间名称：E. A. 沃利斯·巴奇，《埃及众神》（The Gods of the Egyptians，1904年）",
           "rulers": "十度区间守护星：迦勒底序（希腊化时期传统）"},
    "cs": {"decan_names": "Názvy dekád: E. A. Wallis Budge, Bohové Egypťanů (1904)",
           "rulers": "Vládci dekád: chaldejské pořadí (helénistická tradice)"},
    "hi": {"decan_names": "द्रेष्काणों के नाम: E. A. Wallis Budge, The Gods of the Egyptians (1904)",
           "rulers": "द्रेष्काण-स्वामी: कैल्डियन क्रम (हेलेनिस्टिक परंपरा)"},
}


def sources() -> Dict[str, str]:
    return dict(_SOURCES.get(current_lang()) or _SOURCES["en"])


_NOTES = {
    "en": {
        "ascendant": "No birth time, so the Ascendant decan can't be known and is left out.",
        "moon": "The Moon was close to a sign edge that day, so its decan depends on the birth time and is left out rather than guessed.",
    },
    "tr": {
        "ascendant": "Doğum saati olmadığı için Yükselen dekanı bilinemez; bu yüzden okumaya alınmadı.",
        "moon": "Ay o gün bir burç sınırına yakındı; dekanı doğum saatine bağlı olduğu için tahmin etmek yerine okumaya almadık.",
    },
    "ru": {
        "ascendant": "Время рождения неизвестно, поэтому декан Асцендента определить нельзя — он не включён.",
        "moon": "В тот день Луна была близко к границе знака: её декан зависит от времени рождения, поэтому мы не угадываем его, а оставляем в стороне.",
    },
    "zh": {
        "ascendant": "没有出生时间，无法确定上升十度区间，因此不纳入解读。",
        "moon": "那天月亮靠近星座交界处，它的十度区间取决于出生时间，所以我们不做猜测，暂不纳入。",
    },    "cs": {
        "ascendant": "Bez času narození nelze určit dekádu Ascendentu, a proto ve výkladu není.",
        "moon": "Měsíc byl ten den blízko hranice znamení: jeho dekáda závisí na čase narození, a tak ji raději vynecháváme, než abychom hádali.",
    },
    "hi": {
        "ascendant": "जन्म-समय न होने से लग्न का द्रेष्काण जाना नहीं जा सकता, इसलिए इसे शामिल नहीं किया गया।",
        "moon": "उस दिन चंद्रमा राशि की सीमा के पास था; उसका द्रेष्काण जन्म-समय पर निर्भर करता है, इसलिए अनुमान लगाने के बजाय उसे छोड़ दिया गया है।",
    },
}


def _time_note(omitted: List[str]) -> Optional[str]:
    if not omitted:
        return None
    t = _NOTES.get(current_lang()) or _NOTES["en"]
    return " ".join(t[k] for k in omitted)


# ─── Face-combination narrative ──────────────────────────────────────

def _slot_paragraph(slot: str, decan: Dict) -> str:
    """Render the per-slot paragraph (Sun / Moon / Ascendant)."""
    if not decan:
        return ""
    lang = current_lang()
    if lang != "en":
        t = _T[lang]
        return t["slot"].format(
            prefix=t[slot + "_prefix"], name=decan["face"], egyptian=decan["egyptian_name"],
            sign=nl.sign(lang, decan["sign"]),
            # Hindi: ordinal word ("पहला द्रेष्काण"), not "1वाँ".
            position=(nl.HI_ORD_DIRECT.get(int(decan["position"]), decan["position"])
                      if lang == "hi" else decan["position"]),
            ruler=nl.planet(lang, decan["ruler"]), role=t[slot + "_role"], theme=decan["theme"])

    if slot == "sun":
        prefix = "Your Sun decan is"
        role = (
            "This is the face of your essential self — the part of you that the world "
            "sees in daylight, the role you are here to play."
        )
    elif slot == "moon":
        prefix = "Your Moon decan is"
        role = (
            "This is the face of your inner life — the texture of your emotional weather, "
            "the part that is most yourself in private."
        )
    else:  # ascendant
        prefix = "Your Ascendant decan is"
        role = (
            "This is the face you put forward at first contact — the energy strangers "
            "feel when they meet you before they know you."
        )

    name = decan["face"]
    egyptian = decan["egyptian_name"]
    sign = decan["sign"]
    position = decan["position"]
    ruler = decan["ruler"]

    return (
        f"{prefix} {name} ({egyptian}) — {sign} decan {position}, "
        f"ruled by {_the(ruler)}. {role} {decan['theme']}"
    )


def _the(body: str) -> str:
    """English article for the lights: 'ruled by the Moon', 'ruled by Mars'."""
    return f"the {body}" if body in ("Sun", "Moon") else body


def face_combination_narrative(decans: Dict[str, Optional[Dict]]) -> Dict:
    """
    A 3-paragraph synthesis of Sun + Moon + Ascendant decans.

    Returns a dict of paragraphs the front-end can render with separators.
    """
    sun = decans.get("sun")
    moon = decans.get("moon")
    asc = decans.get("ascendant")

    lang = current_lang()
    if lang != "en":
        intro = _T[lang]["intro"] if asc else (_T[lang]["intro_two"] if moon else _T[lang]["intro_one"])
        return {"intro": intro, "sun": _slot_paragraph("sun", sun),
                "moon": _slot_paragraph("moon", moon),
                "ascendant": _slot_paragraph("ascendant", asc),
                "synthesis": _synthesis_i18n(lang, sun, moon, asc)}
    paragraphs = {
        "intro": (
            "In this reading, built on the 36 Egyptian decans, you carry three "
            "faces: one in the Sun (who you are essentially), one in the Moon "
            "(who you are inwardly) and one on the Ascendant (who you appear to "
            "be). Read together, they are your signature in one of the oldest "
            "ways of reading the night sky."
        ) if asc else (
            "In this reading, built on the 36 Egyptian decans, you carry faces in "
            "the sky: one in the Sun (who you are essentially) and one in the Moon "
            "(who you are inwardly). A third, on the Ascendant, needs an exact birth time, so "
            "this reading works with the two faces that are known."
        ) if moon else (
            "In this reading, built on the 36 Egyptian decans, you carry faces in "
            "the sky. Without a birth time only one is certain here: the face in the Sun (who you "
            "are essentially). The Moon and Ascendant faces depend on the hour, "
            "so this reading stays with the face that is known."
        ),
        "sun": _slot_paragraph("sun", sun),
        "moon": _slot_paragraph("moon", moon),
        "ascendant": _slot_paragraph("ascendant", asc),
        "synthesis": _build_synthesis(sun, moon, asc),
    }
    return paragraphs


def _build_synthesis(sun: Optional[Dict], moon: Optional[Dict], asc: Optional[Dict]) -> str:
    """A short integrative sentence weaving the three faces together."""
    parts = []
    if sun:
        parts.append(sun["face"])    # already includes "The"
    if moon:
        parts.append(moon["face"])
    if asc:
        parts.append(asc["face"])

    if not parts:
        return ""

    if len(parts) == 1:
        return f"You walk as {parts[0]}."
    if len(parts) == 2:
        return (
            f"You are at once {parts[0]} and {parts[1]} — two faces "
            f"meeting in one life."
        )

    return (
        f"You are {parts[0]} on the surface, {parts[1]} in private, and "
        f"{parts[2]} when first met. Three faces, one walker. Notice where "
        f"they agree and where they pull at each other — both are honest."
    )


# ─── TR / RU / ZH / CS / HI ────────────────────────────────────────────────────
_T = {
    "tr": {
        "intro_one": "36 Mısır dekanı üzerine kurulu bu okumada gökyüzünde yüzler taşırsın. Doğum saati olmadan burada yalnızca biri kesindir: Güneş'teki yüz (özünde kim olduğun). Ay ve Yükselen yüzleri saate bağlıdır; bu yüzden bu okuma bilinen yüzle kalır.",
        "intro_two": "36 Mısır dekanı üzerine kurulu bu okumada gökyüzünde yüzler taşırsın: biri Güneş'te (özünde kim olduğun), biri Ay'da (içinde kim olduğun). Üçüncüsü, Yükselen'deki yüz, kesin bir doğum saati gerektirir; bu yüzden bu okuma bilinen iki yüzle yapılır.",
        "slot": "{prefix} {name} ({egyptian}) — {sign} burcunun {position}. dekanı, yöneticisi {ruler}. {role} {theme}",
        "sun_prefix": "Güneş dekanın:", "moon_prefix": "Ay dekanın:", "ascendant_prefix": "Yükselen dekanın:",
        "sun_role": "Bu, öz benliğinin yüzü — dünyanın seni gün ışığında gördüğü yanın, burada oynamaya geldiğin rol.",
        "moon_role": "Bu, iç dünyanın yüzü — duygusal hava durumunun dokusu, yalnızken en çok kendin olduğun yanın.",
        "ascendant_role": "Bu, ilk karşılaşmada öne koyduğun yüz — yabancıların seni tanımadan önce hissettiği enerji.",
        "intro": "36 Mısır dekanı üzerine kurulu bu okumada üç yüz taşırsın: biri Güneş'te (özünde kim olduğun), biri Ay'da (içinde kim olduğun) ve biri Yükselen'de (nasıl göründüğün). Birlikte okunduklarında, gece gökyüzünü okumanın en eski yollarından birindeki imzanı oluştururlar.",
        "one": "{a} olarak yürürsün.",
        "two": "Aynı anda hem {a} hem {b}sin — tek bir hayatta buluşan iki yüz.",
        "three": "Yüzeyde {a}, iç dünyanda {b}, ilk tanışmada ise {c}. Üç yüz, tek bir yolcu. Nerede uyuştuklarını, nerede birbirini çektiklerini fark et — ikisi de dürüst.",
    },
    "ru": {
        "intro_one": "В этом прочтении, построенном на 36 египетских деканах, у тебя есть лики на небе. Без времени рождения здесь точно известен только один — лик в Солнце (кто ты по сути). Лики Луны и Асцендента зависят от часа, поэтому это прочтение опирается на известный лик.",
        "intro_two": "В этом прочтении, построенном на 36 египетских деканах, у тебя есть лики на небе: в Солнце (кто ты по сути) и в Луне (кто ты внутри). Третий, на Асценденте, требует точного времени рождения, поэтому это прочтение опирается на два известных лика.",
        "slot": "{prefix} {name} ({egyptian}) — {position}-й декан знака {sign}, управитель — {ruler}. {role} {theme}",
        "sun_prefix": "Твой солнечный декан —", "moon_prefix": "Твой лунный декан —", "ascendant_prefix": "Декан твоего Асцендента —",
        "sun_role": "Это лик твоего сущностного «я» — та часть тебя, которую мир видит при свете дня, роль, ради которой ты здесь.",
        "moon_role": "Это лик твоей внутренней жизни — фактура твоей эмоциональной погоды, та часть, что больше всего «ты» наедине с собой.",
        "ascendant_role": "Это лик, который ты показываешь при первой встрече, — энергия, которую чувствуют незнакомцы, ещё не зная тебя.",
        "intro": "В этом прочтении, построенном на 36 египетских деканах, у тебя три лика: в Солнце (кто ты по сути), в Луне (кто ты внутри) и на Асценденте (каким ты кажешься). Вместе они — твоя подпись в одном из древнейших способов читать ночное небо.",
        "one": "Ты идёшь по жизни как {a}.",
        "two": "Ты одновременно {a} и {b} — два лика, встретившиеся в одной жизни.",
        "three": "Снаружи ты — {a}, наедине с собой — {b}, а при первой встрече — {c}. Три лика, один путник. Заметь, где они согласны и где тянут в разные стороны, — честно и то, и другое.",
    },
    "zh": {
        "intro_one": "这份解读以三十六个埃及十度区间为基础，你在天空中有几张面孔。没有出生时间，这里只有一张是确定的：太阳中的面孔（本质上的你）。月亮和上升的面孔取决于出生时刻，所以这份解读只依据已知的这一张。",
        "intro_two": "这份解读以三十六个埃及十度区间为基础，你在天空中有几张面孔：一张在太阳（本质上的你），一张在月亮（内在的你）。第三张在上升点，需要准确的出生时间，所以这份解读以已知的两张面孔为基础。",
        "slot": "{prefix}{name}（{egyptian}）——{sign}第{position}个十度区间，守护星为{ruler}。{role}{theme}",
        "sun_prefix": "你的太阳十度区间是", "moon_prefix": "你的月亮十度区间是", "ascendant_prefix": "你的上升十度区间是",
        "sun_role": "这是你本质自我的面孔——世界在白昼中看到的你，你来此要扮演的角色。",
        "moon_role": "这是你内在生活的面孔——你情绪天气的质地，你独处时最像自己的那一面。",
        "ascendant_role": "这是你在初次接触时呈现的面孔——陌生人在认识你之前就感受到的能量。",
        "intro": "这份解读以三十六个埃及十度区间为基础，你有三张面孔：一张在太阳（本质上的你），一张在月亮（内在的你），一张在上升点（你看起来的样子）。合在一起读，它们就是你在最古老的读夜空方式之一中的印记。",
        "one": "你以{a}的姿态行走于世。",
        "two": "你同时是{a}与{b}——两张面孔在同一个人生中相遇。",
        "three": "表面上你是{a}，私下里是{b}，初次见面时则是{c}。三张面孔，一个行者。留意它们在哪里一致、又在哪里彼此拉扯——两者都是真实的。",
    },    # cs: decan = "dekáda" (glossary); faces are nominative titles ("Průkopník"),
    # only after "jsi", "jako" or a colon. Gender-neutral towards the user.
    "cs": {
        "intro_one": "V tomto výkladu, postaveném na 36 egyptských dekádách, neseš na obloze tváře. Bez času narození je tu jistá jen jedna: tvář ve Slunci (kým jsi ve své podstatě). Tváře Měsíce a Ascendentu závisí na hodině, a tak tento výklad zůstává u tváře, která je známá.",
        "intro_two": "V tomto výkladu, postaveném na 36 egyptských dekádách, neseš na obloze tváře: jednu ve Slunci (kým jsi ve své podstatě) a jednu v Měsíci (kým jsi uvnitř). Třetí, na Ascendentu, vyžaduje přesný čas narození, a tak tento výklad pracuje se dvěma známými tvářemi.",
        "slot": "{prefix} {name} ({egyptian}) — {position}. dekáda znamení {sign}, vládce: {ruler}. {role} {theme}",
        "sun_prefix": "Tvoje sluneční dekáda:", "moon_prefix": "Tvoje měsíční dekáda:", "ascendant_prefix": "Dekáda tvého Ascendentu:",
        "sun_role": "To je tvář tvého pravého já — ta část tebe, kterou svět vidí za denního světla, role, kterou tu máš hrát.",
        "moon_role": "To je tvář tvého vnitřního života — textura tvého citového počasí, ta část tebe, která je nejvíc tebou, když jsi o samotě.",
        "ascendant_role": "To je tvář, kterou ukazuješ při prvním setkání — energie, kterou cítí cizí lidé, ještě než tě poznají.",
        "intro": "V tomto výkladu, postaveném na 36 egyptských dekádách, neseš tři tváře: jednu ve Slunci (kým jsi ve své podstatě), jednu v Měsíci (kým jsi uvnitř) a jednu na Ascendentu (jak působíš navenek). Společně tvoří tvůj podpis v jednom z nejstarších způsobů, jak číst noční oblohu.",
        "one": "Životem kráčíš jako {a}.",
        "two": "Jsi zároveň {a} i {b} — dvě tváře, které se potkávají v jednom životě.",
        "three": "Navenek jsi {a}, v soukromí {b} a při prvním setkání {c}. Tři tváře, jedna cesta. Všimni si, kde se shodují a kde táhnou každá jinam — obojí je upřímné.",
    },
    # hi: decan = "द्रेष्काण" (glossary); {position} is the ordinal word (पहला/दूसरा/तीसरा).
    "hi": {
        "intro_one": "36 मिस्री द्रेष्काणों पर आधारित इस रीडिंग में आकाश में आपके चेहरे हैं। जन्म-समय के बिना यहाँ केवल एक निश्चित है: सूर्य वाला चेहरा (मूल रूप से आप कौन हैं)। चंद्रमा और लग्न के चेहरे जन्म के घंटे पर निर्भर करते हैं, इसलिए यह रीडिंग उसी चेहरे के साथ रहती है जो ज्ञात है।",
        "intro_two": "36 मिस्री द्रेष्काणों पर आधारित इस रीडिंग में आकाश में आपके चेहरे हैं: एक सूर्य में (मूल रूप से आप कौन हैं) और एक चंद्रमा में (भीतर से आप कौन हैं)। तीसरे, लग्न वाले चेहरे के लिए जन्म का सटीक समय चाहिए, इसलिए यह रीडिंग उन दो चेहरों के साथ चलती है जो ज्ञात हैं।",
        "slot": "{prefix} {name} ({egyptian}) — {sign} राशि का {position} द्रेष्काण, स्वामी: {ruler}। {role} {theme}",
        "sun_prefix": "आपका सूर्य द्रेष्काण:", "moon_prefix": "आपका चंद्र द्रेष्काण:", "ascendant_prefix": "आपका लग्न द्रेष्काण:",
        "sun_role": "यह आपके मूल स्वरूप का चेहरा है — आपका वह हिस्सा जिसे दुनिया दिन के उजाले में देखती है, वह भूमिका जिसे निभाने के लिए आप यहाँ हैं।",
        "moon_role": "यह आपके भीतरी जीवन का चेहरा है — आपके भावनात्मक मौसम की बनावट, आपका वह हिस्सा जो अकेले में सबसे ज़्यादा आप जैसा होता है।",
        "ascendant_role": "यह वह चेहरा है जो पहली मुलाक़ात में सामने आता है — वह ऊर्जा, जिसे अनजान लोग आपको जानने से पहले ही महसूस कर लेते हैं।",
        "intro": "36 मिस्री द्रेष्काणों पर आधारित इस रीडिंग में आपके तीन चेहरे हैं: एक सूर्य में (मूल रूप से आप कौन हैं), एक चंद्रमा में (भीतर से आप कौन हैं) और एक लग्न पर (आपकी बाहरी छवि)। साथ पढ़ने पर ये रात के आकाश को पढ़ने के सबसे पुराने तरीक़ों में से एक में आपका हस्ताक्षर बनते हैं।",
        "one": "जीवन में आपका रूप है: {a}।",
        "two": "आप एक साथ {a} भी हैं और {b} भी — एक ही जीवन में मिलते दो चेहरे।",
        "three": "बाहर से आप {a} हैं, अकेले में {b}, और पहली मुलाक़ात में {c}। तीन चेहरे, एक राह। ग़ौर करें कि वे कहाँ एक सुर में हैं और कहाँ अलग-अलग दिशाओं में खींचते हैं — दोनों ही सच्चे हैं।",
    },
}


def _synthesis_i18n(lang, sun, moon, asc) -> str:
    faces = [d["face"] for d in (sun, moon, asc) if d]
    t = _T[lang]
    if not faces:
        return ""
    if len(faces) == 1:
        return t["one"].format(a=faces[0])
    if len(faces) == 2:
        return t["two"].format(a=faces[0], b=faces[1])
    return t["three"].format(a=faces[0], b=faces[1], c=faces[2])
