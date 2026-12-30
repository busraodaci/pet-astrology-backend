"""
Daily pet card — a small, free, deterministic idea for today.

    card(pet, local date, tz_offset, lang) →
        today's Moon sign + element (Swiss Ephemeris, local noon)
        vs the pet's Sun element(s) — or, if the Sun sign isn't known, the
        breed's temperament element — and the breed's energy rating (1–5)
        → a mood key (cuddly | zoomies | curious | rest | explore | playful)
        + card v2 slots (TEMPLATE_PROPOSALS §3): a sky line true to today's
          Moon, what you may notice, one 2-minute action (play, enrichment,
          calm time, walk variation — never health, medical or food advice),
          an occasional Moon-phase clause and callback templates for the
          phone. Variants walk a per-pet shuffled deck (_walk), so lines
          don't repeat within their pool and nothing is stored.

Same pet data + same local date → the same card in every language (the
choice of mood, action and line never depends on the language). No storage,
no reading pass. Texts are written per language below (TR "sen", RU "ты",
CS "ty", HI "आप", without gendered forms for the reader, ZH 你). The
lines carry no placeholders, so CS/HI refer to the pet with neutral wording
(CS "mazlíček", HI "उसे/उसके" + infinitives) in shared entries and with
kočka/pes only in species-specific ones.
"""

from __future__ import annotations

import hashlib
import random
from datetime import date
from typing import Dict, List, Optional

import swisseph as swe

import pet_i18n as pi
import pet_model as pm
from i18n import SUPPORTED
from natal_i18n import sign_in

MOODS = ("cuddly", "zoomies", "curious", "rest", "explore", "playful")

# Moon element → (mood when it matches the pet's element, mood when it contrasts)
_BY_MOON = {"Fire": ("zoomies", "playful"), "Earth": ("rest", "cuddly"),
            "Air": ("curious", "explore"), "Water": ("cuddly", "rest")}
# Breed energy shifts the mood (energetic breeds rarely want a whole quiet day).
_HIGH = {"rest": "explore", "cuddly": "playful"}
_LOW = {"zoomies": "playful", "explore": "curious"}


def ingress_hour(d: date, tz_offset: float = 0.0) -> Optional[float]:
    """Local clock hour (0–24) at which the Moon enters a new sign during the
    local day, or None. The Moon spends ~2.3 days per sign, so there is at
    most one ingress per day; bisection to ~1 minute (12 Swiss Ephemeris calls)."""
    start = pm._jd(d, 0 - tz_offset)
    a = int(pm._lon(start, swe.MOON) // 30)
    if int(pm._lon(start + 23.99 / 24, swe.MOON) // 30) == a:
        return None
    lo, hi = 0.0, 23.99
    while hi - lo > 1 / 60:
        mid = (lo + hi) / 2
        if int(pm._lon(start + mid / 24, swe.MOON) // 30) == a:
            lo = mid
        else:
            hi = mid
    return hi


def moon_today(d: date, tz_offset: float = 0.0) -> Dict:
    """Moon sign at local noon, every sign it visits during the local day and,
    if it changes sign, the local hour of the ingress."""
    noon = pm._sign(pm._lon(pm._jd(d, 12 - tz_offset), swe.MOON))
    signs = pm._day_signs(d, swe.MOON, tz_offset)
    return {"sign": noon, "element": pm.ELEMENT[noon], "signs_today": signs,
            "ingress_hour": ingress_hour(d, tz_offset) if len(signs) > 1 else None}


def mood_for(moon_el: str, pet_els: List[str], energy: int) -> str:
    harmony = sum(pm.element_harmony(moon_el, e) for e in pet_els) / len(pet_els)
    mood = _BY_MOON[moon_el][0 if harmony >= 90 else 1]
    if energy >= 4:
        mood = _HIGH.get(mood, mood)
    elif energy <= 2:
        mood = _LOW.get(mood, mood)
    return mood


# ─── Texts ──────────────────────────────────────────────────────────
LABEL = {
    "cuddly": {"en": "Cuddle mood", "tr": "Sarılma modu", "ru": "Настроение понежиться", "zh": "黏人模式", "cs": "Mazlivá nálada", "hi": "दुलार का मूड"},
    "zoomies": {"en": "Zoomies", "tr": "Çılgın koşu", "ru": "Тыгыдык", "zh": "跑酷模式", "cs": "Bláznivé běhání", "hi": "धमाचौकड़ी"},
    "curious": {"en": "Curious", "tr": "Meraklı", "ru": "Любопытство", "zh": "好奇模式", "cs": "Zvědavost", "hi": "जिज्ञासा"},
    "rest": {"en": "Rest & recharge", "tr": "Dinlen ve toparlan", "ru": "Отдых и перезарядка", "zh": "休息充电", "cs": "Odpočinek a dobití sil", "hi": "आराम और ताज़गी"},
    "explore": {"en": "Explorer", "tr": "Kâşif", "ru": "Исследователь", "zh": "探险模式", "cs": "Objevování", "hi": "खोजबीन"},
    "playful": {"en": "Playful", "tr": "Oyuncu", "ru": "Игривое настроение", "zh": "玩耍模式", "cs": "Hravá nálada", "hi": "खेलने का मूड"},
}

# ─── Card v2 slots (docs/content/TEMPLATE_PROPOSALS.md §3) ──────────
# Plain statements, no narrator and no pet "voice". Lines never contain a
# name, a placeholder or a pet word form, so they read naturally in every
# language and need no agreement with the animal in TR/RU.

# S2 sky line: two variants per Moon sign, true of the real Moon. Cancer
# (domicile) and Taurus (exaltation) carry their dignity in both variants.
SKY = {
    "Aries": [
        {"en": "Moon in Aries today: first-to-the-door energy.",
         "tr": "Ay bugün Koç burcunda: kapıya ilk koşanın enerjisi.",
         "ru": "Луна сегодня в Овне: кто первый у двери.",
         "zh": "今天月亮在白羊座：抢先冲到门口的劲头。",
         "cs": "Měsíc je dnes v Beranu: energie toho, kdo je první u dveří.",
         "hi": "आज चंद्रमा मेष राशि में है: सबसे पहले दरवाज़े तक दौड़ने वाली ऊर्जा।"},
        {"en": "The Moon is in Aries today, quick and bright.",
         "tr": "Ay bugün Koç burcunda; hızlı ve parlak.",
         "ru": "Луна сегодня в Овне — быстрая и яркая.",
         "zh": "今天月亮在白羊座，轻快又明亮。",
         "cs": "Měsíc je dnes v Beranu – rychlý a jasný.",
         "hi": "आज चंद्रमा मेष राशि में है — तेज़ और चमकीला।"},
    ],
    "Taurus": [
        {"en": "The Moon is in Taurus today, where tradition says it is most at ease.",
         "tr": "Ay bugün Boğa burcunda; geleneğe göre en rahat olduğu yerde.",
         "ru": "Луна сегодня в Тельце, где, по традиции, ей спокойнее всего.",
         "zh": "今天月亮在金牛座，传统上这是它最自在的位置。",
         "cs": "Měsíc je dnes v Býku, kde se podle tradice cítí nejlépe.",
         "hi": "आज चंद्रमा वृषभ राशि में है, जहाँ परंपरा के अनुसार वह सबसे सहज रहता है।"},
        {"en": "Moon in Taurus, its sign of exaltation: slow, warm, close to the ground.",
         "tr": "Ay bugün yüceldiği burç Boğa'da: ağır, sıcak, toprağa yakın.",
         "ru": "Луна в Тельце, знаке своей экзальтации: медленно, тепло, ближе к земле.",
         "zh": "月亮在入旺的金牛座：慢一点，暖一点，贴近地面。",
         "cs": "Měsíc v Býku, ve znamení své exaltace: pomalu, teple, blízko země.",
         "hi": "चंद्रमा अपनी उच्च राशि वृषभ में है: धीमा, गर्मजोशी भरा, ज़मीन के क़रीब।"},
    ],
    "Gemini": [
        {"en": "Moon in Gemini today: ears up, nose busy.",
         "tr": "Ay bugün İkizler burcunda: kulaklar dikik, burun iş başında.",
         "ru": "Луна сегодня в Близнецах: уши торчком, нос за работой.",
         "zh": "今天月亮在双子座：耳朵竖起，鼻子忙个不停。",
         "cs": "Měsíc je dnes v Blížencích: uši nastražené, čumák v plném nasazení.",
         "hi": "आज चंद्रमा मिथुन राशि में है: कान खड़े, नाक व्यस्त।"},
        {"en": "The Moon is in Gemini today, quick and curious.",
         "tr": "Ay bugün İkizler burcunda; hızlı ve meraklı.",
         "ru": "Луна сегодня в Близнецах — быстрая и любопытная.",
         "zh": "今天月亮在双子座，灵活又好奇。",
         "cs": "Měsíc je dnes v Blížencích – hbitý a zvědavý.",
         "hi": "आज चंद्रमा मिथुन राशि में है — फुर्तीला और जिज्ञासु।"},
    ],
    "Cancer": [
        {"en": "The Moon is in Cancer, its home sign, today.",
         "tr": "Ay bugün kendi burcu Yengeç'te.",
         "ru": "Луна сегодня в Раке, своём собственном знаке.",
         "zh": "今天月亮回到它守护的巨蟹座。",
         "cs": "Měsíc je dnes v Raku, ve svém vlastním znamení.",
         "hi": "आज चंद्रमा अपनी ही राशि कर्क में है।"},
        {"en": "Moon in Cancer, the sign it rules: a day that pulls towards home.",
         "tr": "Ay yönettiği burç Yengeç'te: eve doğru çeken bir gün.",
         "ru": "Луна в Раке, знаке, которым она управляет: день тянет к дому.",
         "zh": "月亮在入庙的巨蟹座：今天的一切都往家里靠。",
         "cs": "Měsíc v Raku, ve znamení, kterému vládne: den, který táhne domů.",
         "hi": "चंद्रमा कर्क में है, उस राशि में जिसका वह स्वामी है: आज का दिन घर की ओर खींचता है।"},
    ],
    "Leo": [
        {"en": "Moon in Leo today: a day for being admired.",
         "tr": "Ay bugün Aslan burcunda: hayranlık toplama günü.",
         "ru": "Луна сегодня во Льве: день, чтобы покрасоваться.",
         "zh": "今天月亮在狮子座：适合被欣赏的一天。",
         "cs": "Měsíc je dnes ve Lvu: den na sklízení obdivu.",
         "hi": "आज चंद्रमा सिंह राशि में है: तारीफ़ बटोरने का दिन।"},
        {"en": "The Moon is in Leo today, warm and showy.",
         "tr": "Ay bugün Aslan burcunda; sıcak ve gösterişli.",
         "ru": "Луна сегодня во Льве — тёплая и яркая.",
         "zh": "今天月亮在狮子座，温暖又爱表现。",
         "cs": "Měsíc je dnes ve Lvu – hřejivý a okázalý.",
         "hi": "आज चंद्रमा सिंह राशि में है — गर्मजोशी भरा और रौनक़ पसंद।"},
    ],
    "Virgo": [
        {"en": "Moon in Virgo today: small things, noticed closely.",
         "tr": "Ay bugün Başak burcunda: küçük şeyler yakından fark ediliyor.",
         "ru": "Луна сегодня в Деве: мелочи, замеченные вблизи.",
         "zh": "今天月亮在处女座：小细节，看得格外清楚。",
         "cs": "Měsíc je dnes v Panně: drobnosti pozorované zblízka.",
         "hi": "आज चंद्रमा कन्या राशि में है: छोटी-छोटी चीज़ें, बारीकी से देखी हुई।"},
        {"en": "The Moon is in Virgo today, tidy and attentive.",
         "tr": "Ay bugün Başak burcunda; derli toplu ve dikkatli.",
         "ru": "Луна сегодня в Деве — аккуратная и внимательная.",
         "zh": "今天月亮在处女座，细致又专注。",
         "cs": "Měsíc je dnes v Panně – pečlivý a pozorný.",
         "hi": "आज चंद्रमा कन्या राशि में है — सलीकेदार और चौकस।"},
    ],
    "Libra": [
        {"en": "Moon in Libra today: a day for good company.",
         "tr": "Ay bugün Terazi burcunda: güzel bir arkadaşlık günü.",
         "ru": "Луна сегодня в Весах: день хорошей компании.",
         "zh": "今天月亮在天秤座：适合好好相伴的一天。",
         "cs": "Měsíc je dnes ve Vahách: den pro dobrou společnost.",
         "hi": "आज चंद्रमा तुला राशि में है: अच्छी संगत का दिन।"},
        {"en": "The Moon is in Libra today, easy and sociable.",
         "tr": "Ay bugün Terazi burcunda; rahat ve sosyal.",
         "ru": "Луна сегодня в Весах — лёгкая и общительная.",
         "zh": "今天月亮在天秤座，随和又爱社交。",
         "cs": "Měsíc je dnes ve Vahách – pohodový a společenský.",
         "hi": "आज चंद्रमा तुला राशि में है — सहज और मिलनसार।"},
    ],
    "Scorpio": [
        {"en": "Moon in Scorpio today: a day for hide-and-seek.",
         "tr": "Ay bugün Akrep burcunda: saklambaç günü.",
         "ru": "Луна сегодня в Скорпионе: день для пряток.",
         "zh": "今天月亮在天蝎座：适合玩捉迷藏的一天。",
         "cs": "Měsíc je dnes ve Štíru: den na schovávanou.",
         "hi": "आज चंद्रमा वृश्चिक राशि में है: लुका-छिपी का दिन।"},
        {"en": "The Moon is in Scorpio today, quiet and intent.",
         "tr": "Ay bugün Akrep burcunda; sessiz ve odaklı.",
         "ru": "Луна сегодня в Скорпионе — тихая и сосредоточенная.",
         "zh": "今天月亮在天蝎座，安静而专注。",
         "cs": "Měsíc je dnes ve Štíru – tichý a soustředěný.",
         "hi": "आज चंद्रमा वृश्चिक राशि में है — शांत और एकाग्र।"},
    ],
    "Sagittarius": [
        {"en": "Moon in Sagittarius today: the urge to go further.",
         "tr": "Ay bugün Yay burcunda: daha uzağa gitme isteği.",
         "ru": "Луна сегодня в Стрельце: тянет уйти подальше.",
         "zh": "今天月亮在射手座：想走得更远一点。",
         "cs": "Měsíc je dnes ve Střelci: chuť dojít ještě kus dál.",
         "hi": "आज चंद्रमा धनु राशि में है: और दूर तक जाने की ललक।"},
        {"en": "The Moon is in Sagittarius today, restless and cheerful.",
         "tr": "Ay bugün Yay burcunda; yerinde duramayan ve neşeli.",
         "ru": "Луна сегодня в Стрельце — неугомонная и весёлая.",
         "zh": "今天月亮在射手座，坐不住又开朗。",
         "cs": "Měsíc je dnes ve Střelci – neposedný a veselý.",
         "hi": "आज चंद्रमा धनु राशि में है — चंचल और खुशमिज़ाज।"},
    ],
    "Capricorn": [
        {"en": "Moon in Capricorn today: steady steps, familiar routes.",
         "tr": "Ay bugün Oğlak burcunda: sağlam adımlar, bildik yollar.",
         "ru": "Луна сегодня в Козероге: ровные шаги, знакомые маршруты.",
         "zh": "今天月亮在摩羯座：稳稳的步子，熟悉的路线。",
         "cs": "Měsíc je dnes v Kozorohu: jisté kroky, známé trasy.",
         "hi": "आज चंद्रमा मकर राशि में है: सधे हुए कदम, जाने-पहचाने रास्ते।"},
        {"en": "The Moon is in Capricorn today, patient and practical.",
         "tr": "Ay bugün Oğlak burcunda; sabırlı ve pratik.",
         "ru": "Луна сегодня в Козероге — терпеливая и практичная.",
         "zh": "今天月亮在摩羯座，耐心又踏实。",
         "cs": "Měsíc je dnes v Kozorohu – trpělivý a praktický.",
         "hi": "आज चंद्रमा मकर राशि में है — धैर्यवान और व्यावहारिक।"},
    ],
    "Aquarius": [
        {"en": "Moon in Aquarius today: one's own way, on one's own schedule.",
         "tr": "Ay bugün Kova burcunda: kendi yolu, kendi saati.",
         "ru": "Луна сегодня в Водолее: свой путь, своё расписание.",
         "zh": "今天月亮在水瓶座：自己的方式，自己的节奏。",
         "cs": "Měsíc je dnes ve Vodnáři: po svém a ve vlastním rytmu.",
         "hi": "आज चंद्रमा कुंभ राशि में है: अपना रास्ता, अपनी रफ़्तार।"},
        {"en": "The Moon is in Aquarius today, independent and inventive.",
         "tr": "Ay bugün Kova burcunda; bağımsız ve yaratıcı.",
         "ru": "Луна сегодня в Водолее — независимая и изобретательная.",
         "zh": "今天月亮在水瓶座，独立又有创意。",
         "cs": "Měsíc je dnes ve Vodnáři – nezávislý a vynalézavý.",
         "hi": "आज चंद्रमा कुंभ राशि में है — आज़ाद-ख़याल और नई तरकीबों से भरा।"},
    ],
    "Pisces": [
        {"en": "Moon in Pisces today: soft edges, long naps.",
         "tr": "Ay bugün Balık burcunda: yumuşak kenarlar, uzun şekerlemeler.",
         "ru": "Луна сегодня в Рыбах: мягкие края, долгий сон.",
         "zh": "今天月亮在双鱼座：柔软的边界，长长的午睡。",
         "cs": "Měsíc je dnes v Rybách: měkké obrysy, dlouhé dřímoty.",
         "hi": "आज चंद्रमा मीन राशि में है: नरम किनारे, लंबी झपकियाँ।"},
        {"en": "The Moon is in Pisces today, dreamy and slow.",
         "tr": "Ay bugün Balık burcunda; rüya gibi ve yavaş.",
         "ru": "Луна сегодня в Рыбах — мечтательная и неспешная.",
         "zh": "今天月亮在双鱼座，梦幻又缓慢。",
         "cs": "Měsíc je dnes v Rybách – zasněný a pomalý.",
         "hi": "आज चंद्रमा मीन राशि में है — सपनीला और धीमा।"},
    ],
}
# Special (takes priority): the Moon changes sign during the waking day
# (local 08:00–22:00), worded by when it happens. A night ingress isn't
# something the owner can watch, so the line for the noon sign is used then.
INGRESS_WINDOW = (8.0, 22.0)
SKY_CHANGE = {
    "morning": {
        "en": "The Moon moves from {a} into {b} this morning: the day may start in one key and settle into another.",
        "tr": "Ay bu sabah {a} burcundan {b} burcuna geçiyor: gün bir tonda başlayıp başka bir tona yerleşebilir.",
        "ru": "Этим утром Луна переходит из знака {a} в знак {b}: день может начаться в одной тональности и продолжиться в другой.",
        "zh": "今天上午月亮从{a}进入{b}：一天可能以一种调子开始，又换成另一种。",
        "cs": "Měsíc dnes dopoledne přechází ze znamení {a} do znamení {b}: den může začít v jedné tónině a usadit se v jiné.",
        "hi": "आज सुबह चंद्रमा {a} राशि से {b} राशि में प्रवेश कर रहा है: दिन एक सुर में शुरू होकर दूसरे सुर में ढल सकता है।",
    },
    "afternoon": {
        "en": "The Moon moves from {a} into {b} this afternoon, so the second half of the day may feel different.",
        "tr": "Ay bu öğleden sonra {a} burcundan {b} burcuna geçiyor; günün ikinci yarısı farklı hissettirebilir.",
        "ru": "Сегодня днём Луна переходит из знака {a} в знак {b}, так что вторая половина дня может ощущаться иначе.",
        "zh": "今天下午月亮从{a}进入{b}，下半天的感觉可能会不一样。",
        "cs": "Měsíc dnes odpoledne přechází ze znamení {a} do znamení {b}, takže druhá polovina dne může působit jinak.",
        "hi": "आज दोपहर बाद चंद्रमा {a} राशि से {b} राशि में प्रवेश कर रहा है, इसलिए दिन का दूसरा हिस्सा कुछ अलग महसूस हो सकता है।",
    },
    "evening": {
        "en": "The Moon moves from {a} into {b} this evening, so the mood may shift towards bedtime.",
        "tr": "Ay bu akşam {a} burcundan {b} burcuna geçiyor; yatma saatine doğru hava değişebilir.",
        "ru": "Этим вечером Луна переходит из знака {a} в знак {b}, и ближе ко сну настроение может смениться.",
        "zh": "今天傍晚月亮从{a}进入{b}，临近睡前状态可能会变。",
        "cs": "Měsíc dnes večer přechází ze znamení {a} do znamení {b}, takže se nálada může před spaním proměnit.",
        "hi": "आज शाम चंद्रमा {a} राशि से {b} राशि में प्रवेश कर रहा है, इसलिए सोने के समय तक मूड बदल सकता है।",
    },
}


def ingress_part(hour: Optional[float]) -> Optional[str]:
    """'morning' (08–12) | 'afternoon' (12–17) | 'evening' (17–22) | None."""
    if hour is None or not (INGRESS_WINDOW[0] <= hour < INGRESS_WINDOW[1]):
        return None
    return "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"

# S3 what you may notice: behaviour only, 5 per mood and species.
NOTICE = {
    "cuddly": {
        "cat": [
            {"en": "More slow blinks than usual, and maybe a lap claimed without asking.",
             "tr": "Her zamankinden çok yavaş göz kırpma, belki de sormadan kapılan bir kucak.",
             "ru": "Больше медленных морганий, чем обычно, и, может быть, колени, занятые без спроса.",
             "zh": "比平时多几次慢慢眨眼，也许还会不请自来地占领你的腿。",
             "cs": "Víc pomalých mrknutí než obvykle a možná i klín zabraný bez ptaní.",
             "hi": "आपकी बिल्ली आज रोज़ से ज़्यादा धीमे-धीमे पलकें झपका सकती है, और शायद बिना पूछे आपकी गोद पर कब्ज़ा कर ले।"},
            {"en": "Leaning in, kneading a blanket, following you from room to room.",
             "tr": "Sana yaslanma, battaniyeyi yoğurma, odadan odaya peşinden gelme.",
             "ru": "Прижаться, помять плед лапами, ходить за тобой из комнаты в комнату.",
             "zh": "蹭你、踩毯子，跟着你从一个房间到另一个房间。",
             "cs": "Tulení, přešlapování tlapkami po dece a chození za tebou z pokoje do pokoje.",
             "hi": "आपकी बिल्ली आपसे सटकर बैठ सकती है, पंजों से कंबल गूँध सकती है और कमरे-कमरे आपके पीछे चल सकती है।"},
            {"en": "The warm spot next to you may win over the windowsill.",
             "tr": "Yanındaki sıcak köşe pencere önünü geride bırakabilir.",
             "ru": "Тёплое место рядом с тобой может оказаться важнее подоконника.",
             "zh": "比起窗台，你身边的暖和位置可能更受欢迎。",
             "cs": "Teplé místečko vedle tebe dnes může vyhrát nad parapetem.",
             "hi": "आपके बगल की गर्म जगह आज खिड़की के किनारे से बाज़ी मार सकती है।"},
            {"en": "Purring at the first touch, and a head pressed into your hand.",
             "tr": "İlk dokunuşta mırlama ve eline bastırılan bir baş.",
             "ru": "Мурлыканье с первого прикосновения и голова, подставленная под ладонь.",
             "zh": "一摸就呼噜，脑袋往你手心里顶。",
             "cs": "Předení hned při prvním doteku a hlava vtlačená do tvé dlaně.",
             "hi": "पहले ही स्पर्श पर आपकी बिल्ली घुरघुराने लग सकती है और आपकी हथेली से सिर रगड़ सकती है।"},
            {"en": "Naps closer to you than usual, within arm's reach.",
             "tr": "Her zamankinden daha yakında, elini uzatsan değecek mesafede şekerlemeler.",
             "ru": "Сон ближе к тебе, чем обычно, — на расстоянии вытянутой руки.",
             "zh": "睡得离你比平时更近，伸手就能碰到。",
             "cs": "Dřímání blíž u tebe než obvykle, na dosah ruky.",
             "hi": "आपकी बिल्ली रोज़ से ज़्यादा आपके पास, बस हाथ भर की दूरी पर झपकियाँ ले सकती है।"},
        ],
        "dog": [
            {"en": "Leaning against your legs, a head resting on your knee.",
             "tr": "Bacaklarına yaslanma, dizine konan bir baş.",
             "ru": "Прижаться к твоим ногам и положить голову на колено.",
             "zh": "靠在你腿上，把头搁在你膝盖上。",
             "cs": "Opírání o tvé nohy a hlava položená na tvém koleni.",
             "hi": "आपका कुत्ता आपके पैरों से सटकर खड़ा हो सकता है और अपना सिर आपके घुटने पर टिका सकता है।"},
            {"en": "Following you from room to room, one step behind.",
             "tr": "Odadan odaya, bir adım arkanda takip.",
             "ru": "Ходить за тобой из комнаты в комнату, на шаг позади.",
             "zh": "从一个房间跟到另一个房间，总在你身后一步。",
             "cs": "Chození za tebou z pokoje do pokoje, vždycky o krok pozadu.",
             "hi": "आपका कुत्ता कमरे-कमरे आपके पीछे चल सकता है, बस एक कदम पीछे।"},
            {"en": "More eye contact, a soft tail wag, a sigh when settling next to you.",
             "tr": "Daha çok göz teması, yumuşak bir kuyruk sallama, yanına yerleşirken bir iç çekiş.",
             "ru": "Больше взглядов глаза в глаза, мягкое виляние хвостом, вздох, когда удаётся устроиться рядом.",
             "zh": "更多的对视、轻轻摇尾巴，在你身边趴下时叹一口气。",
             "cs": "Víc očního kontaktu, jemné vrtění ocasem a povzdech, když se uvelebí vedle tebe.",
             "hi": "आपका कुत्ता ज़्यादा नज़रें मिला सकता है, हल्के से पूँछ हिला सकता है, और आपके पास बैठते हुए एक लंबी साँस ले सकता है।"},
            {"en": "A toy brought over just to sit beside you with it.",
             "tr": "Sırf yanında oturmak için getirilen bir oyuncak.",
             "ru": "Игрушка, принесённая только ради того, чтобы посидеть рядом с тобой.",
             "zh": "叼来一个玩具，只是为了挨着你坐着。",
             "cs": "Hračka přinesená jen proto, aby si s ní mohl sednout vedle tebe.",
             "hi": "आपका कुत्ता कोई खिलौना सिर्फ़ इसलिए ला सकता है कि उसे लेकर आपके पास बैठ सके।"},
            {"en": "The spot closest to you chosen, even when it is the smallest.",
             "tr": "En küçüğü de olsa sana en yakın yerin seçilmesi.",
             "ru": "Место поближе к тебе, даже если оно самое тесное.",
             "zh": "选离你最近的位置，哪怕那里最挤。",
             "cs": "Místo co nejblíž u tebe, i když je to to nejmenší.",
             "hi": "आपका कुत्ता आपके सबसे पास वाली जगह चुन सकता है, चाहे वह सबसे छोटी ही क्यों न हो।"},
        ],
    },
    "zoomies": {
        "cat": [
            {"en": "A sudden sprint down the hallway, then a skid round the corner.",
             "tr": "Koridorda ani bir koşu, ardından köşede bir kayış.",
             "ru": "Внезапный забег по коридору и занос на повороте.",
             "zh": "突然沿着走廊狂奔，到拐角来个急刹。",
             "cs": "Náhlý sprint chodbou a pak smyk v zatáčce.",
             "hi": "आपकी बिल्ली अचानक गलियारे में तेज़ दौड़ लगा सकती है और फिर मोड़ पर फिसलते हुए मुड़ सकती है।"},
            {"en": "Midnight-style laps of the room, whatever the hour.",
             "tr": "Saat kaç olursa olsun odada gece yarısı turları.",
             "ru": "Круги по комнате в духе полуночного тыгыдыка, в любое время суток.",
             "zh": "不管几点，都在屋里跑起“午夜酷跑”。",
             "cs": "Půlnoční kolečka po pokoji, ať je zrovna kolik chce hodin.",
             "hi": "समय चाहे जो हो, आपकी बिल्ली कमरे में आधी रात वाले चक्कर लगा सकती है।"},
            {"en": "Pounces on feet, shadows and anything that rolls.",
             "tr": "Ayaklara, gölgelere ve yuvarlanan her şeye atlayış.",
             "ru": "Охота на ноги, тени и всё, что катится.",
             "zh": "扑脚、扑影子，扑一切会滚的东西。",
             "cs": "Výpady na nohy, stíny a všechno, co se kutálí.",
             "hi": "आपकी बिल्ली पैरों, परछाइयों और हर लुढ़कती चीज़ पर झपट सकती है।"},
            {"en": "Tail up, ears forward, a leap onto the highest shelf.",
             "tr": "Kuyruk dik, kulaklar önde, en yüksek rafa bir sıçrayış.",
             "ru": "Хвост трубой, уши вперёд, прыжок на самую высокую полку.",
             "zh": "尾巴竖起、耳朵向前，一跃跳上最高的架子。",
             "cs": "Ocas nahoru, uši dopředu a skok na nejvyšší poličku.",
             "hi": "पूँछ ऊपर, कान आगे — और आपकी बिल्ली सबसे ऊँची शेल्फ़ पर छलाँग लगा सकती है।"},
            {"en": "Short wild bursts, then a sudden full stop and a wash.",
             "tr": "Kısa çılgın patlamalar, sonra ani bir duruş ve yalanma.",
             "ru": "Короткие бешеные рывки, потом резкая остановка и умывание.",
             "zh": "一阵短暂的疯跑，然后突然停下来舔毛。",
             "cs": "Krátké divoké výbuchy energie, pak náhlá zastávka a mytí.",
             "hi": "जोश के छोटे-छोटे दौरों के बाद आपकी बिल्ली अचानक रुककर ख़ुद को चाटकर साफ़ करने लग सकती है।"},
        ],
        "dog": [
            {"en": "At least one skid round the corner.",
             "tr": "Köşede en az bir kayış.",
             "ru": "Хотя бы один занос на повороте.",
             "zh": "至少会在拐角处来一次漂移。",
             "cs": "Aspoň jeden smyk v zatáčce.",
             "hi": "आपका कुत्ता मोड़ पर कम से कम एक बार फिसलते हुए मुड़ सकता है।"},
            {"en": "Fast loops of the garden or the sofa, with a play bow at the end.",
             "tr": "Bahçede ya da kanepe çevresinde hızlı turlar, sonunda bir oyun daveti.",
             "ru": "Быстрые круги по двору или вокруг дивана, а в конце — игровой поклон.",
             "zh": "绕着院子或沙发飞快转圈，最后来个邀玩鞠躬。",
             "cs": "Rychlá kolečka po zahradě nebo kolem gauče a na konci herní úklona.",
             "hi": "आपका कुत्ता बगीचे या सोफ़े के तेज़ चक्कर लगा सकता है, और आख़िर में झुककर खेलने का न्योता दे सकता है।"},
            {"en": "A toy grabbed and paraded past you, just out of reach.",
             "tr": "Kapılıp önünden gururla geçirilen bir oyuncak, tam uzanamayacağın yerde.",
             "ru": "Игрушка, схваченная и пронесённая мимо тебя, чуть вне досягаемости.",
             "zh": "叼着玩具得意地从你面前走过，刚好够不着。",
             "cs": "Popadnutá hračka, se kterou se pyšně prochází kolem tebe, kousek mimo dosah.",
             "hi": "आपका कुत्ता खिलौना मुँह में दबाकर शान से आपके सामने से गुज़र सकता है, बस पहुँच से ज़रा बाहर।"},
            {"en": "Bouncing at the door the moment shoes come out.",
             "tr": "Ayakkabılar çıktığı anda kapıda zıplayış.",
             "ru": "Прыжки у двери, как только появляется обувь.",
             "zh": "一拿出鞋子，就在门口蹦个不停。",
             "cs": "Poskakování u dveří, jakmile se objeví boty.",
             "hi": "जूते निकलते ही आपका कुत्ता दरवाज़े पर उछल-कूद मचा सकता है।"},
            {"en": "Quick bursts of energy, then a long flop on the floor.",
             "tr": "Kısa enerji patlamaları, sonra yere uzun bir seriliş.",
             "ru": "Короткие вспышки энергии, а потом долгое лежание на полу.",
             "zh": "一阵阵短暂的爆发，然后往地上一摊。",
             "cs": "Krátké výbuchy energie a pak dlouhé rozplácnutí na zemi.",
             "hi": "ऊर्जा के छोटे-छोटे धमाकों के बाद आपका कुत्ता फ़र्श पर देर तक पसर सकता है।"},
        ],
    },
    "curious": {
        "cat": [
            {"en": "Ears turning at every sound, and maybe a long look at a closed door.",
             "tr": "Her sese dönen kulaklar, belki de kapalı bir kapıya uzun bir bakış.",
             "ru": "Уши поворачиваются на каждый звук, а может, и долгий взгляд на закрытую дверь.",
             "zh": "耳朵跟着每个声音转，也许还会盯着一扇关着的门看很久。",
             "cs": "Uši se otáčejí za každým zvukem a možná přijde i dlouhý pohled na zavřené dveře.",
             "hi": "आपकी बिल्ली के कान हर आवाज़ पर घूम सकते हैं, और शायद वह किसी बंद दरवाज़े को देर तक ताकती रहे।"},
            {"en": "A sudden interest in bags, boxes and whatever was just put down.",
             "tr": "Çantalara, kutulara ve az önce bırakılan her şeye ani bir ilgi.",
             "ru": "Внезапный интерес к сумкам, коробкам и всему, что только что появилось на столе.",
             "zh": "突然对袋子、盒子和你刚放下的东西特别感兴趣。",
             "cs": "Náhlý zájem o tašky, krabice a cokoli, co se právě položilo.",
             "hi": "थैलों, डिब्बों और अभी-अभी रखी गई हर चीज़ में आपकी बिल्ली की अचानक दिलचस्पी जाग सकती है।"},
            {"en": "Long watches at the window, the tail twitching at birds.",
             "tr": "Pencerede uzun nöbetler, kuşlara seğiren bir kuyruk.",
             "ru": "Долгие дежурства у окна и подёргивающийся хвост при виде птиц.",
             "zh": "在窗边久久守望，看到小鸟时尾巴一抽一抽。",
             "cs": "Dlouhé hlídky u okna a ocas, který cuká při pohledu na ptáky.",
             "hi": "आपकी बिल्ली खिड़की पर देर तक पहरा दे सकती है, और चिड़ियों को देखकर उसकी पूँछ फड़क सकती है।"},
            {"en": "A paw testing new things on the table, one careful tap at a time.",
             "tr": "Masadaki yeni şeyleri tek tek, dikkatli bir patiyle yoklama.",
             "ru": "Лапа проверяет новые вещи на столе — по одному осторожному касанию.",
             "zh": "用爪子一下一下小心地试探桌上的新东西。",
             "cs": "Tlapka, která zkoumá nové věci na stole – jedno opatrné ťuknutí za druhým.",
             "hi": "आपकी बिल्ली मेज़ पर नई चीज़ों को पंजे से परख सकती है, एक-एक सावधान थपकी के साथ।"},
            {"en": "Your shoes sniffed in detail when you come home.",
             "tr": "Eve döndüğünde ayakkabılarının ayrıntılı bir koklanması.",
             "ru": "Подробное обнюхивание твоей обуви после возвращения домой.",
             "zh": "你回家后，鞋子会被仔仔细细闻一遍。",
             "cs": "Důkladné očichání tvých bot, když přijdeš domů.",
             "hi": "आपके घर लौटने पर आपकी बिल्ली आपके जूतों को बारीकी से सूँघ सकती है।"},
        ],
        "dog": [
            {"en": "More sniffing per metre than usual.",
             "tr": "Metre başına her zamankinden fazla koklama.",
             "ru": "Больше обнюхивания на каждый метр, чем обычно.",
             "zh": "每走一米，嗅闻得比平时更多。",
             "cs": "Víc čichání na každý metr než obvykle.",
             "hi": "आपका कुत्ता आज हर मीटर पर रोज़ से ज़्यादा सूँघ सकता है।"},
            {"en": "Head tilts at new words and new sounds.",
             "tr": "Yeni sözcüklere ve yeni seslere yana eğilen bir baş.",
             "ru": "Голова набок на новые слова и новые звуки.",
             "zh": "听到新词、新声音时歪着头。",
             "cs": "Naklánění hlavy u nových slov a nových zvuků.",
             "hi": "नए शब्दों और नई आवाज़ों पर आपका कुत्ता सिर एक ओर झुका सकता है।"},
            {"en": "Pauses on the walk to read every corner.",
             "tr": "Yürüyüşte her köşeyi okumak için duraklamalar.",
             "ru": "Остановки на прогулке, чтобы прочитать каждый угол.",
             "zh": "散步时停下来，把每个角落都“读”一遍。",
             "cs": "Zastávky na procházce, aby si „přečetl“ každý roh.",
             "hi": "सैर के दौरान आपका कुत्ता हर कोने को “पढ़ने” के लिए रुक सकता है।"},
            {"en": "A nose in bags and pockets, checking what came home.",
             "tr": "Eve ne geldiğine bakmak için çantalara ve ceplere uzanan bir burun.",
             "ru": "Нос в сумках и карманах: что сегодня пришло домой?",
             "zh": "把鼻子伸进袋子和口袋，看看带回了什么。",
             "cs": "Čumák v taškách a kapsách: co dnes přišlo domů?",
             "hi": "आपका कुत्ता थैलों और जेबों में नाक घुसाकर देख सकता है कि आज घर क्या आया है।"},
            {"en": "Eyes on your hands, waiting for what happens next.",
             "tr": "Gözler ellerinde, sırada ne olacağını bekliyor.",
             "ru": "Внимательный взгляд на твои руки: что будет дальше?",
             "zh": "紧盯着你的手，等着看接下来会发生什么。",
             "cs": "Oči upřené na tvé ruce: co přijde dál?",
             "hi": "आपके कुत्ते की नज़रें आपके हाथों पर टिकी रह सकती हैं: आगे क्या होगा?"},
        ],
    },
    "rest": {
        "cat": [
            {"en": "The sunny spot may be taken early and kept for hours.",
             "tr": "Güneşli köşe erkenden kapılıp saatlerce bırakılmayabilir.",
             "ru": "Солнечное место может быть занято с утра и не отдано часами.",
             "zh": "可能一早就占好晒太阳的位置，一待就是几个小时。",
             "cs": "Místečko na sluníčku může být obsazené už od rána a nevydané celé hodiny.",
             "hi": "धूप वाली जगह सुबह-सुबह ही घेरी जा सकती है और घंटों तक उसी की रह सकती है।"},
            {"en": "Long naps, and slow stretches in between.",
             "tr": "Uzun şekerlemeler, arada ağır gerinmeler.",
             "ru": "Долгий сон, а между снами — медленные потягушки.",
             "zh": "长长的午睡，中间慢慢伸个懒腰。",
             "cs": "Dlouhé dřímoty a mezi nimi pomalé protahování.",
             "hi": "आपकी बिल्ली लंबी झपकियाँ ले सकती है, और बीच-बीच में धीमी अँगड़ाइयाँ भी।"},
            {"en": "Watching from a high place rather than joining in.",
             "tr": "Katılmak yerine yüksek bir yerden izleme.",
             "ru": "Наблюдение с высоты вместо участия.",
             "zh": "待在高处看着，而不是参与进来。",
             "cs": "Spíš pozorování z výšky než zapojení do dění.",
             "hi": "शामिल होने के बजाय आपकी बिल्ली किसी ऊँची जगह से बस देखती रह सकती है।"},
            {"en": "Curled up tight, one ear still listening.",
             "tr": "Sıkıca kıvrılmış bir top, bir kulak hâlâ dinlemede.",
             "ru": "Тугой клубок, но одно ухо всё ещё слушает.",
             "zh": "缩成紧紧的一团，一只耳朵还在听。",
             "cs": "Stočená do klubíčka, ale jedno ucho pořád poslouchá.",
             "hi": "आपकी बिल्ली कसकर गोल-मोल लिपटी रह सकती है, फिर भी उसका एक कान सुनता रहेगा।"},
            {"en": "An unhurried wash, then another nap.",
             "tr": "Acelesiz bir yalanma, ardından bir şekerleme daha.",
             "ru": "Неспешное умывание, а потом ещё один сон.",
             "zh": "不紧不慢地舔毛，然后再睡一觉。",
             "cs": "Neuspěchané mytí a pak další dřímota.",
             "hi": "आपकी बिल्ली इत्मीनान से ख़ुद को चाटकर साफ़ कर सकती है, फिर एक और झपकी ले सकती है।"},
        ],
        "dog": [
            {"en": "One nap after another, with a slow stretch in between.",
             "tr": "Peş peşe şekerlemeler, aralarında ağır bir gerinme.",
             "ru": "Дрёма за дрёмой и неторопливые потягивания между ними.",
             "zh": "一觉接一觉，中间慢悠悠地伸展一下。",
             "cs": "Jedna dřímota za druhou a mezi nimi pomalé protažení.",
             "hi": "आपका कुत्ता एक के बाद एक झपकी ले सकता है, बीच में धीमी-सी अँगड़ाई के साथ।"},
            {"en": "The quiet corner preferred to the busy room.",
             "tr": "Kalabalık oda yerine sessiz köşenin tercihi.",
             "ru": "Тихий угол вместо шумной комнаты.",
             "zh": "比起热闹的房间，更喜欢安静的角落。",
             "cs": "Tichý kout má přednost před rušným pokojem.",
             "hi": "आपका कुत्ता चहल-पहल वाले कमरे के बजाय शांत कोना चुन सकता है।"},
            {"en": "An easy pace on the walk, with long pauses to look around.",
             "tr": "Yürüyüşte rahat bir tempo, etrafa bakmak için uzun molalar.",
             "ru": "Прогулка лёгким шагом, с долгими паузами, чтобы осмотреться.",
             "zh": "散步节奏悠闲，常常停下来四处张望。",
             "cs": "Pohodové tempo na procházce s dlouhými pauzami na rozhlížení.",
             "hi": "सैर पर आपके कुत्ते की चाल आरामदेह हो सकती है, और वह चारों ओर देखने के लिए देर तक ठहर सकता है।"},
            {"en": "Chin on paws: watching rather than doing.",
             "tr": "Çene patilerin üstünde: yapmaktan çok izlemek.",
             "ru": "Подбородок на лапах: наблюдать, а не действовать.",
             "zh": "下巴搁在爪子上：看着，而不是动起来。",
             "cs": "Brada na tlapkách: spíš pozorovat než něco dělat.",
             "hi": "ठुड्डी पंजों पर टिकाकर आपका कुत्ता कुछ करने के बजाय बस देखता रह सकता है।"},
            {"en": "A deep sigh, and a long rest near you.",
             "tr": "Derin bir iç çekiş ve yanında uzun bir dinlenme.",
             "ru": "Глубокий вздох — и долгий отдых рядом с тобой.",
             "zh": "深深叹一口气，在你身边安心地长歇。",
             "cs": "Hluboký povzdech a dlouhý odpočinek u tebe.",
             "hi": "आपका कुत्ता एक गहरी साँस लेकर आपके पास देर तक आराम कर सकता है।"},
        ],
    },
    "explore": {
        "cat": [
            {"en": "A new corner inspected, perhaps a cupboard left ajar.",
             "tr": "Yeni bir köşenin, belki aralık kalmış bir dolabın incelenmesi.",
             "ru": "Осмотр нового угла — может быть, приоткрытого шкафа.",
             "zh": "去查看一个新角落，也许是一扇没关严的柜门。",
             "cs": "Prohlídka nového koutu – třeba pootevřené skříně.",
             "hi": "आपकी बिल्ली किसी नए कोने की जाँच कर सकती है, शायद अधखुली रह गई किसी अलमारी की।"},
            {"en": "A climb to a shelf that usually goes unvisited.",
             "tr": "Pek uğranmayan bir rafa tırmanış.",
             "ru": "Прыжок на полку, которая обычно остаётся без внимания.",
             "zh": "爬上一个平时很少去的架子。",
             "cs": "Výlez na poličku, kam se obvykle nechodí.",
             "hi": "आपकी बिल्ली उस शेल्फ़ पर चढ़ सकती है, जहाँ आमतौर पर कोई नहीं जाता।"},
            {"en": "Long rounds along the edges of the room, nose first.",
             "tr": "Odanın kenarları boyunca uzun, burun önde turlar.",
             "ru": "Долгие обходы комнаты вдоль стен, носом вперёд.",
             "zh": "沿着房间边缘长长地巡视，鼻子打头阵。",
             "cs": "Dlouhé obchůzky podél stěn pokoje, čumáčkem napřed.",
             "hi": "आपकी बिल्ली कमरे के किनारों पर लंबे चक्कर लगा सकती है, नाक सबसे आगे रखकर।"},
            {"en": "Interest in every door that is usually shut.",
             "tr": "Genelde kapalı duran her kapıya ilgi.",
             "ru": "Интерес к каждой двери, которая обычно закрыта.",
             "zh": "对每一扇平时关着的门都很感兴趣。",
             "cs": "Zájem o každé dveře, které bývají zavřené.",
             "hi": "हर उस दरवाज़े में आपकी बिल्ली की दिलचस्पी जाग सकती है, जो आमतौर पर बंद रहता है।"},
            {"en": "A patrol of the home, as if checking what has changed.",
             "tr": "Evde bir şey değişmiş mi diye bir devriye.",
             "ru": "Обход дома, как будто с проверкой: что изменилось?",
             "zh": "在家里巡逻一圈，好像在检查有什么变化。",
             "cs": "Obchůzka po domě, jako by kontrolovala, co se změnilo.",
             "hi": "आपकी बिल्ली पूरे घर की गश्त कर सकती है, मानो जाँच रही हो कि क्या बदला है।"},
        ],
        "dog": [
            {"en": "A pull towards a new path on the walk.",
             "tr": "Yürüyüşte yeni bir yola doğru çekiş.",
             "ru": "Тяга к новой тропинке на прогулке.",
             "zh": "散步时往一条新路上拽。",
             "cs": "Tah k nové cestičce na procházce.",
             "hi": "सैर पर आपका कुत्ता किसी नए रास्ते की ओर खिंच सकता है।"},
            {"en": "Long, detailed sniffs at every gate and tree.",
             "tr": "Her kapıda ve ağaçta uzun, ayrıntılı koklamalar.",
             "ru": "Долгое, подробное обнюхивание каждой калитки и каждого дерева.",
             "zh": "在每个门口、每棵树下长时间仔细嗅闻。",
             "cs": "Dlouhé, důkladné očichávání každé branky a každého stromu.",
             "hi": "आपका कुत्ता हर गेट और हर पेड़ को देर तक, बारीकी से सूँघ सकता है।"},
            {"en": "Every room checked after something has moved.",
             "tr": "Bir şeyin yeri değişince her odanın kontrolü.",
             "ru": "Проверка всех комнат, если что-то переставили.",
             "zh": "东西挪了位置后，每个房间都要检查一遍。",
             "cs": "Kontrola všech pokojů, jakmile se něco posunulo.",
             "hi": "कुछ भी इधर-उधर होने पर आपका कुत्ता हर कमरे की जाँच कर सकता है।"},
            {"en": "Interest in a new route and a new texture underfoot.",
             "tr": "Yeni bir rotaya, ayak altında yeni bir dokuya ilgi.",
             "ru": "Интерес к новому маршруту и новому покрытию под лапами.",
             "zh": "对新路线、脚下新的触感很感兴趣。",
             "cs": "Zájem o novou trasu a nový povrch pod tlapkami.",
             "hi": "नए रास्ते और पंजों के नीचे नई सतह में आपके कुत्ते की दिलचस्पी जाग सकती है।"},
            {"en": "Stops to watch the street, nose working.",
             "tr": "Sokağı izlemek için duraklamalar, burun iş başında.",
             "ru": "Остановки, чтобы посмотреть на улицу; нос за работой.",
             "zh": "停下来看街景，鼻子一刻不停。",
             "cs": "Zastávky na pozorování ulice, čumák v plném nasazení.",
             "hi": "आपका कुत्ता गली को देखने के लिए ठहर सकता है, और उसकी नाक लगातार काम पर रहेगी।"},
        ],
    },
    "playful": {
        "cat": [
            {"en": "A sock or a paper ball suddenly becomes prey.",
             "tr": "Bir çorap ya da kâğıt top birden ava dönüşüyor.",
             "ru": "Носок или бумажный шарик вдруг становится добычей.",
             "zh": "一只袜子或一个纸团突然变成了猎物。",
             "cs": "Ponožka nebo papírová kulička se najednou stane kořistí.",
             "hi": "मोज़ा या काग़ज़ की गेंद अचानक शिकार बन जाती है।"},
            {"en": "Peekaboo from behind a door, then a sideways hop.",
             "tr": "Kapının arkasından ce-e, ardından yan yan bir zıplayış.",
             "ru": "«Ку-ку» из-за двери, а потом прыжок боком.",
             "zh": "从门后探头躲猫猫，然后侧着身子一蹦。",
             "cs": "„Kuk!“ zpoza dveří a pak poskok bokem.",
             "hi": "आपकी बिल्ली दरवाज़े के पीछे से झाँका-झाँकी कर सकती है, फिर बगल की ओर उछल सकती है।"},
            {"en": "Swats at strings, ribbons and anything that dangles.",
             "tr": "İplere, kurdelelere ve sallanan her şeye pati.",
             "ru": "Охота на верёвочки, ленточки и всё, что болтается.",
             "zh": "去拍绳子、丝带和一切晃来晃去的东西。",
             "cs": "Plácání tlapkou po provázcích, stužkách a všem, co se houpe.",
             "hi": "आपकी बिल्ली धागों, रिबनों और हर लटकती चीज़ पर पंजा मार सकती है।"},
            {"en": "A roll on the floor right in front of you: an invitation to play.",
             "tr": "Tam önünde yerde bir yuvarlanma: oyun daveti.",
             "ru": "Перекат по полу прямо перед тобой — приглашение к игре.",
             "zh": "在你面前的地上打个滚：这是邀你一起玩。",
             "cs": "Válení na zemi přímo před tebou: pozvánka ke hře.",
             "hi": "आपकी बिल्ली ठीक आपके सामने फ़र्श पर लोट सकती है: यह खेलने का न्योता है।"},
            {"en": "An ambush from under a blanket, aimed at your hand.",
             "tr": "Battaniyenin altından eline bir pusu.",
             "ru": "Засада под пледом и прыжок на руку.",
             "zh": "躲在毯子下面，突袭你的手。",
             "cs": "Přepadení zpod deky, mířené na tvou ruku.",
             "hi": "आपकी बिल्ली कंबल के नीचे से घात लगा सकती है, और निशाने पर होगा आपका हाथ।"},
        ],
        "dog": [
            {"en": "Play bows, and a toy dropped at your feet.",
             "tr": "Oyun davetleri ve ayaklarının dibine bırakılan bir oyuncak.",
             "ru": "Игровые поклоны и игрушка у твоих ног.",
             "zh": "邀玩鞠躬，再把玩具放到你脚边。",
             "cs": "Herní úklony a hračka upuštěná u tvých nohou.",
             "hi": "आपका कुत्ता झुककर खेलने का न्योता दे सकता है और आपके पैरों के पास खिलौना गिरा सकता है।"},
            {"en": "Keep-away with a toy, always just out of reach.",
             "tr": "Oyuncakla kaptırmaca, hep bir adım ötede.",
             "ru": "«Не отдам» с игрушкой — всегда чуть вне досягаемости.",
             "zh": "叼着玩具和你玩“抢不到”，总差那么一点。",
             "cs": "Hra na „nedám“ s hračkou – vždycky kousek mimo dosah.",
             "hi": "आपका कुत्ता खिलौने के साथ “नहीं दूँगा” वाला खेल खेल सकता है, खिलौना हमेशा पहुँच से ज़रा बाहर रखकर।"},
            {"en": "A toy brought back, dropped, picked up again.",
             "tr": "Getirilen, bırakılan, yeniden kapılan bir oyuncak.",
             "ru": "Игрушку приносят, бросают и снова хватают.",
             "zh": "玩具叼回来、放下、又叼起来。",
             "cs": "Hračka přinesená, upuštěná a zase sebraná.",
             "hi": "आपका कुत्ता खिलौना ला सकता है, गिरा सकता है और फिर से उठा सकता है।"},
            {"en": "Bouncy steps and a tail that won't stop.",
             "tr": "Zıplayan adımlar ve durmayan bir kuyruk.",
             "ru": "Пружинистые шаги и хвост, который не останавливается.",
             "zh": "蹦蹦跳跳的步子，摇个不停的尾巴。",
             "cs": "Pružné, poskakující kroky a ocas, který se nezastaví.",
             "hi": "आपके कुत्ते के कदम उछलते रह सकते हैं, और पूँछ थमने का नाम नहीं लेगी।"},
            {"en": "Invitations to play for other people and other dogs.",
             "tr": "Başka insanlara ve köpeklere oyun davetleri.",
             "ru": "Приглашения к игре для других людей и собак.",
             "zh": "邀请别人或别的狗狗一起玩。",
             "cs": "Pozvánky ke hře pro další lidi i další psy.",
             "hi": "आपका कुत्ता दूसरे लोगों और दूसरे कुत्तों को भी खेलने का न्योता दे सकता है।"},
        ],
    },
}

# S5 Moon phase from the Sun–Moon elongation e (Moon − Sun, mod 360):
# new and full are the 45° windows centred on conjunction / opposition
# (±22.5°, about ±1.8 days); "first_quarter" holds the whole waxing half
# between them (22.5–157.5°), "last_quarter" the waning half (202.5–337.5°).
PHASE = {
    "new": [
        {"en": "The Moon is close to new: a good day to begin one small ritual.",
         "tr": "Ay yeniye yakın: küçük bir ritüele başlamak için güzel bir gün.",
         "ru": "Луна почти новая: хороший день, чтобы начать один маленький ритуал.",
         "zh": "月亮接近新月：适合开始一个小小仪式的一天。",
         "cs": "Měsíc je blízko novu: dobrý den začít jeden malý rituál.",
         "hi": "चंद्रमा अमावस्या के क़रीब है: कोई एक छोटी-सी रस्म शुरू करने का यह अच्छा दिन है।"},
        {"en": "A thin crescent or no Moon at all: the sky starts its month again.",
         "tr": "İnce bir hilal ya da hiç Ay yok: gökyüzü ayına yeniden başlıyor.",
         "ru": "Тонкий серп или совсем нет Луны: небо начинает свой месяц заново.",
         "zh": "一弯细月，或者根本看不到月亮：天空重新开始它的一个月。",
         "cs": "Tenký srpek, nebo vůbec žádný Měsíc: nebe začíná svůj měsíc znovu.",
         "hi": "हँसिये जैसा पतला चाँद दिखता है, या चाँद बिल्कुल नहीं दिखता: आसमान अपना महीना फिर से शुरू करता है।"},
        {"en": "The Moon is near new and barely visible: a quiet beginning.",
         "tr": "Ay yeniye yakın, neredeyse görünmüyor: sessiz bir başlangıç.",
         "ru": "Луна близка к новолунию и почти не видна: тихое начало.",
         "zh": "月亮接近新月，几乎看不见：一个安静的开始。",
         "cs": "Měsíc je blízko novu a je sotva vidět: tichý začátek.",
         "hi": "चंद्रमा अमावस्या के पास है और लगभग दिखाई नहीं देता: यह एक शांत शुरुआत है।"},
    ],
    "first_quarter": [
        {"en": "The Moon is waxing: keep yesterday's ritual going.",
         "tr": "Ay büyüyor: dünkü ritüeli sürdür.",
         "ru": "Луна растёт: продолжай вчерашний ритуал.",
         "zh": "月亮渐盈：把昨天的小仪式继续下去。",
         "cs": "Měsíc dorůstá: pokračuj ve včerejším rituálu.",
         "hi": "चंद्रमा बढ़ रहा है: कल की रस्म जारी रखें।"},
        {"en": "The Moon is filling: a good stretch for repeating what worked.",
         "tr": "Ay doluyor: işe yarayanı tekrarlamak için güzel bir dönem.",
         "ru": "Луна набирает свет: хорошее время повторять то, что сработало.",
         "zh": "月亮正在变满：适合重复那些有效的做法。",
         "cs": "Měsíc přibývá: dobrá doba opakovat to, co fungovalo.",
         "hi": "चंद्रमा भर रहा है: जो कारगर रहा, उसे दोहराने का यह अच्छा समय है।"},
        {"en": "The waxing Moon is up in the afternoon and evening sky: build on one small habit.",
         "tr": "Büyüyen Ay öğleden sonra ve akşam gökyüzünde: küçük bir alışkanlığın üstüne koy.",
         "ru": "Растущая Луна видна днём и вечером: добавь шаг к одной маленькой привычке.",
         "zh": "渐盈的月亮挂在午后和傍晚的天空：在一个小习惯上再加一步。",
         "cs": "Dorůstající Měsíc je vidět na odpoledním a večerním nebi: přidej krok k jednomu malému zvyku.",
         "hi": "बढ़ता चंद्रमा दोपहर और शाम के आसमान में दिखता है: किसी एक छोटी आदत में एक कदम और जोड़ें।"},
    ],
    "full": [
        {"en": "The Moon is close to full: light most of the night. A good evening for a photo.",
         "tr": "Ay dolunaya yakın: gecenin çoğu aydınlık. Fotoğraf için güzel bir akşam.",
         "ru": "Луна почти полная: светло почти всю ночь. Хороший вечер для фото.",
         "zh": "月亮接近满月：几乎整夜都有月光。适合拍张照片的夜晚。",
         "cs": "Měsíc je skoro v úplňku: světlo skoro celou noc. Dobrý večer na fotku.",
         "hi": "चंद्रमा पूर्णिमा के क़रीब है: रात के ज़्यादातर हिस्से में उजाला रहता है। आज की शाम एक फ़ोटो के लिए अच्छी है।"},
        {"en": "Near full Moon: the brightest nights of the month.",
         "tr": "Dolunaya yakın: ayın en aydınlık geceleri.",
         "ru": "Около полнолуния: самые светлые ночи месяца.",
         "zh": "接近满月：一个月里最明亮的夜晚。",
         "cs": "Kolem úplňku: nejsvětlejší noci měsíce.",
         "hi": "पूर्णिमा के आसपास महीने की सबसे उजली रातें होती हैं।"},
        {"en": "The Moon is round and bright: a good night for an evening walk or a look out of the window.",
         "tr": "Ay yuvarlak ve parlak: akşam yürüyüşü ya da pencere seyri için güzel bir gece.",
         "ru": "Луна круглая и яркая: хорошая ночь для вечерней прогулки или взгляда в окно.",
         "zh": "月亮又圆又亮：适合晚上散步，或在窗边看看月亮。",
         "cs": "Měsíc je kulatý a jasný: dobrá noc na večerní procházku nebo pohled z okna.",
         "hi": "चंद्रमा गोल और चमकीला है: शाम की सैर या खिड़की से बाहर झाँकने के लिए आज अच्छी रात है।"},
    ],
    "last_quarter": [
        {"en": "The Moon is waning: let one old routine go.",
         "tr": "Ay küçülüyor: eski bir alışkanlığı bırak.",
         "ru": "Луна убывает: отпусти одну старую привычку.",
         "zh": "月亮渐亏：放下一个旧习惯。",
         "cs": "Měsíc ubývá: rozluč se s jedním starým zvykem.",
         "hi": "चंद्रमा घट रहा है: कोई एक पुरानी आदत छोड़ दें।"},
        {"en": "The waning Moon rises after dark: a good stretch for simplifying.",
         "tr": "Küçülen Ay hava karardıktan sonra doğuyor: sadeleştirmek için güzel bir dönem.",
         "ru": "Убывающая Луна восходит уже в темноте: хорошее время всё упростить.",
         "zh": "渐亏的月亮天黑后才升起：适合把事情简化。",
         "cs": "Ubývající Měsíc vychází až po setmění: dobrá doba na zjednodušování.",
         "hi": "घटता चंद्रमा अँधेरा होने के बाद उगता है: चीज़ों को सरल बनाने का यह अच्छा समय है।"},
        {"en": "The Moon is thinning towards new: tidy one corner of your day together.",
         "tr": "Ay yeniye doğru inceliyor: birlikte gününüzün bir köşesini topla.",
         "ru": "Луна тает к новолунию: наведи порядок в одном уголке вашего дня.",
         "zh": "月亮正缩向新月：一起整理一下你们日常的一个小角落。",
         "cs": "Měsíc se ztenčuje k novu: udělej pořádek v jednom koutku vašeho společného dne.",
         "hi": "चंद्रमा पतला होते-होते अमावस्या की ओर बढ़ रहा है: अपने साझा दिन का कोई एक कोना सँवार लें।"},
    ],
}

# S6 callbacks: picked on the phone from local feedback history.
CALLBACKS = {
    "liked": {"en": "Yesterday's idea worked. Here's a cousin of it.",
              "tr": "Dünkü fikir işe yaradı. İşte ona benzer bir tane.",
              "ru": "Вчерашняя идея — в точку. Вот похожая.",
              "zh": "昨天的点子很成功，这是一个类似的。",
              "cs": "Včerejší nápad zabral. Tady je jeho příbuzný.",
              "hi": "कल का सुझाव काम कर गया। यह रहा उसी जैसा एक और।"},
    "disliked": {"en": "Not every idea lands, so here's a quieter one.",
                 "tr": "Her fikir tutmaz; bu daha sakin bir tane.",
                 "ru": "Не каждая идея подходит, так что вот идея поспокойнее.",
                 "zh": "不是每个点子都合适，这次来个安静点的。",
                 "cs": "Ne každý nápad sedne, tak tady je jeden klidnější.",
                 "hi": "हर सुझाव काम नहीं करता, तो यह रहा एक शांत-सा सुझाव।"},
    "same_mood": {"en": "The same mood again today, so here's a fresh idea for it.",
                  "tr": "Bugün de aynı hava; ona yeni bir fikir.",
                  "ru": "Сегодня снова то же настроение — вот свежая идея.",
                  "zh": "今天还是同样的状态，换一个新点子。",
                  "cs": "Dnes zase stejná nálada, tak tady je pro ni nový nápad.",
                  "hi": "आज फिर वही मूड है, तो उसके लिए यह रहा एक नया सुझाव।"},
    "first_card": {"en": "This is the first card. Tap 👍 or 👎 afterwards; it's remembered on this phone only.",
                   "tr": "Bu ilk kart. Sonra 👍 ya da 👎'a dokun; yalnızca bu telefonda hatırlanır.",
                   "ru": "Это первая карточка. Потом нажми 👍 или 👎 — это запомнится только на этом телефоне.",
                   "zh": "这是第一张卡片。之后点 👍 或 👎，只会记在这台手机上。",
                   "cs": "Tohle je první karta. Potom klepni na 👍 nebo 👎; zapamatuje se to jen v tomto telefonu.",
                   "hi": "यह पहला कार्ड है। बाद में 👍 या 👎 पर टैप करें; यह सिर्फ़ इसी फ़ोन पर याद रखा जाता है।"},
}


# 8 actions per mood. An entry is either one text for both species or
# {"cat": {...}, "dog": {...}} where the idea only fits one of them.
ACTIONS = {
    "cuddly": [
        {"en": "Sit on the floor at their level for two minutes and let them come to you.",
         "tr": "İki dakika onun hizasında yere otur ve sana gelmesini bekle.",
         "ru": "Посиди две минуты на полу на уровне питомца и дай ему подойти самому.",
         "zh": "在地板上和它平视坐两分钟，让它自己靠近你。",
         "cs": "Sedni si na dvě minuty na zem do výšky mazlíčka a nech ho, ať za tebou přijde sám.",
         "hi": "दो मिनट के लिए फ़र्श पर उसकी ऊँचाई पर बैठें और उसे ख़ुद आपके पास आने दें।"},
        {"en": "Give slow, gentle strokes along the back for two minutes — only as long as they lean in.",
         "tr": "İki dakika boyunca sırtını yavaş ve nazikçe okşa — yalnızca o sokuldukça.",
         "ru": "Две минуты медленно и мягко гладь питомца по спине — ровно столько, сколько ему нравится.",
         "zh": "沿着它的背慢慢地、轻轻地抚摸两分钟，只要它愿意靠过来就继续。",
         "cs": "Dvě minuty pomalu a jemně hlaď mazlíčka po zádech – jen dokud se k tobě sám tulí.",
         "hi": "दो मिनट तक उसकी पीठ पर धीरे-धीरे, प्यार से हाथ फेरें — बस तब तक, जब तक वह ख़ुद आपसे सटना चाहे।"},
        {"en": "Warm a blanket in your hands and make a cosy nest next to you.",
         "tr": "Bir battaniyeyi ellerinde ısıt ve yanında sıcacık bir yuva yap.",
         "ru": "Согрей плед в руках и устрой рядом с собой уютное гнёздышко.",
         "zh": "用手把一条毯子捂暖，在你身边做个舒服的小窝。",
         "cs": "Zahřej v rukou deku a udělej vedle sebe útulné hnízdečko.",
         "hi": "एक कंबल को हाथों में गर्म करें और अपने पास एक आरामदेह घोंसला बना दें।"},
        {"en": "Read a page of a book aloud in a soft voice while they settle beside you.",
         "tr": "O yanına yerleşirken bir kitaptan bir sayfayı yumuşak bir sesle yüksek sesle oku.",
         "ru": "Почитай вслух страницу книги мягким голосом, пока питомец устраивается рядом.",
         "zh": "它在你身边安顿下来时，用轻柔的声音朗读一页书。",
         "cs": "Přečti nahlas jemným hlasem stránku z knížky, zatímco se mazlíček uvelebí vedle tebe.",
         "hi": "जब तक वह आपके पास आराम से जम जाए, किसी किताब का एक पन्ना धीमी, नरम आवाज़ में पढ़कर सुनाएँ।"},
        {"cat": {"en": "Try a two-minute slow-blink chat: blink slowly at them and wait for a blink back.",
                 "tr": "İki dakikalık bir yavaş göz kırpma sohbeti dene: ona yavaşça göz kırp ve karşılık bekle.",
                 "ru": "Попробуй двухминутный «разговор глазами»: медленно моргни и подожди ответного моргания.",
                 "zh": "试试两分钟的“慢眨眼对话”：慢慢对它眨眼，等它眨回来。",
                 "cs": "Zkus dvouminutový „rozhovor očima“: pomalu na kočku mrkni a počkej, až ti mrknutí oplatí.",
                 "hi": "दो मिनट की “धीमी पलकों वाली बातचीत” आज़माएँ: उसकी ओर धीरे से पलकें झपकाएँ और जवाबी झपक का इंतज़ार करें।"},
         "dog": {"en": "Sit together and rest a hand lightly on their chest for two quiet minutes.",
                 "tr": "Yan yana oturun ve iki sessiz dakika boyunca elini hafifçe göğsüne koy.",
                 "ru": "Посиди рядом: две тихие минуты держи ладонь легко на груди собаки.",
                 "zh": "和它坐在一起，把手轻轻放在它胸前，安静地待两分钟。",
                 "cs": "Posaď se k psovi a na dvě tiché minuty mu lehce polož dlaň na hruď.",
                 "hi": "उसके साथ बैठें और दो शांत मिनटों तक अपना हाथ हल्के से उसकी छाती पर रखें।"}},
        {"en": "Put your phone away and simply be close for two minutes — no tasks, just company.",
         "tr": "Telefonunu bir kenara bırak ve iki dakika sadece yakınında ol — iş yok, sadece birliktelik.",
         "ru": "Отложи телефон и просто побудь рядом две минуты — никаких дел, только компания.",
         "zh": "把手机放到一边，安安静静陪它两分钟——什么都不做，只是陪伴。",
         "cs": "Odlož telefon a dvě minuty prostě buď nablízku – žádné úkoly, jen společnost.",
         "hi": "फ़ोन एक तरफ़ रख दें और दो मिनट बस पास रहें — कोई काम नहीं, बस साथ।"},
        {"en": "Hum a calm tune while you gently brush them for two minutes.",
         "tr": "İki dakika onu nazikçe tararken sakin bir melodi mırıldan.",
         "ru": "Напевай спокойную мелодию, пока две минуты бережно вычёсываешь питомца.",
         "zh": "一边轻轻给它梳毛两分钟，一边哼一段舒缓的曲子。",
         "cs": "Broukej si klidnou melodii, zatímco mazlíčka dvě minuty jemně kartáčuješ.",
         "hi": "दो मिनट तक उसे हल्के हाथ से ब्रश करते हुए कोई शांत धुन गुनगुनाएँ।"},
        {"en": "Let them choose the spot: follow them to their favourite resting place and sit nearby.",
         "tr": "Yeri o seçsin: en sevdiği dinlenme köşesine kadar onu takip et ve yakınına otur.",
         "ru": "Пусть место выберет питомец: иди за ним к любимому месту отдыха и сядь рядом.",
         "zh": "让它来选地方：跟着它去最喜欢的休息处，在旁边坐下。",
         "cs": "Nech místo vybrat mazlíčka: jdi za ním k jeho oblíbenému místu na odpočinek a sedni si poblíž.",
         "hi": "जगह उसे चुनने दें: उसके पीछे-पीछे उसकी पसंदीदा आराम की जगह तक जाएँ और पास बैठ जाएँ।"},
    ],
    "zoomies": [
        {"en": "Two minutes of chase: drag a toy along the floor in fast zig-zags.",
         "tr": "İki dakikalık kovalamaca: bir oyuncağı yerde hızlı zikzaklarla sürükle.",
         "ru": "Две минуты догонялок: быстро тяни игрушку по полу зигзагами.",
         "zh": "两分钟追逐游戏：拖着玩具在地上快速走“之”字形。",
         "cs": "Dvě minuty honičky: táhni hračku po zemi v rychlých kličkách.",
         "hi": "दो मिनट की पकड़म-पकड़ाई: किसी खिलौने को फ़र्श पर तेज़ी से टेढ़ा-मेढ़ा घसीटें।"},
        {"dog": {"en": "Play two minutes of fetch: three quick throws and a happy “yes!” each time.",
                 "tr": "İki dakika top getirme oyna: üç hızlı atış ve her seferinde neşeli bir “aferin!”.",
                 "ru": "Две минуты апорта: три быстрых броска и каждый раз радостное «молодец!».",
                 "zh": "玩两分钟捡球：快速扔三次，每次都开心地说一声“真棒！”。",
                 "cs": "Dvě minuty aportu: tři rychlé hody a pokaždé radostné „výborně!“",
                 "hi": "दो मिनट गेंद लाने का खेल खेलें: तीन तेज़ थ्रो और हर बार ख़ुशी से “शाबाश!”"},
         "cat": {"en": "Toss a light ball down the hallway three times and let them pounce.",
                 "tr": "Hafif bir topu koridora üç kez at ve üstüne atlamasına izin ver.",
                 "ru": "Три раза брось лёгкий мячик по коридору и дай кошке на него наброситься.",
                 "zh": "沿着走廊扔三次轻轻的小球，让它扑上去。",
                 "cs": "Třikrát hoď lehký míček chodbou a nech kočku, ať se na něj vrhne.",
                 "hi": "हल्की गेंद को गलियारे में तीन बार लुढ़काएँ और उसे उस पर झपटने दें।"}},
        {"en": "Play a quick “come to me” game: call them from one room to another and celebrate.",
         "tr": "Hızlı bir “bana gel” oyunu oyna: onu bir odadan diğerine çağır ve kutla.",
         "ru": "Сыграй в «беги ко мне»: позови питомца из одной комнаты в другую и порадуйся вместе с ним.",
         "zh": "玩个“跑向我”游戏：从一个房间叫它到另一个房间，然后一起欢呼。",
         "cs": "Zahraj si rychlou hru „ke mně“: zavolej mazlíčka z jednoho pokoje do druhého a oslav to.",
         "hi": "झटपट “मेरे पास आओ” वाला खेल खेलें: उसे एक कमरे से दूसरे कमरे में बुलाएँ और जश्न मनाएँ।"},
        {"en": "Set up a mini obstacle course with cushions and cheer them over it.",
         "tr": "Minderlerle küçük bir engel parkuru kur ve onu tezahüratla üstünden geçir.",
         "ru": "Собери из подушек мини-полосу препятствий и подбадривай питомца на ней.",
         "zh": "用靠垫搭个迷你障碍赛道，为它加油让它跳过去。",
         "cs": "Postav z polštářů malou překážkovou dráhu a povzbuzuj mazlíčka, ať ji zdolá.",
         "hi": "गद्दियों से एक छोटा-सा बाधा कोर्स बनाएँ और उसे पार करते समय उसका हौसला बढ़ाएँ।"},
        {"dog": {"en": "Add two short jogging bursts to today's walk.",
                 "tr": "Bugünkü yürüyüşe iki kısa koşu molası ekle.",
                 "ru": "Добавь в сегодняшнюю прогулку два коротких рывка бегом.",
                 "zh": "在今天的散步里加两段短短的小跑。",
                 "cs": "Přidej do dnešní procházky dva krátké úseky klusu.",
                 "hi": "आज की सैर में दो छोटे-छोटे दौड़ वाले हिस्से जोड़ें।"},
         "cat": {"en": "Wave a feather wand high and low so they can leap for two minutes.",
                 "tr": "Tüylü bir olta oyuncağını iki dakika yukarı aşağı salla, zıplasın.",
                 "ru": "Две минуты води удочку с пёрышком вверх и вниз, чтобы кошка прыгала.",
                 "zh": "把羽毛逗猫棒上下挥动两分钟，让它尽情跳跃。",
                 "cs": "Dvě minuty mávej udičkou s peříčkem nahoru a dolů, ať kočka může skákat.",
                 "hi": "पंख वाली छड़ी को दो मिनट तक ऊपर-नीचे लहराएँ, ताकि वह छलाँगें लगा सके।"}},
        {"en": "Play two minutes of hide-and-seek: hide behind a door and call once.",
         "tr": "İki dakika saklambaç oyna: bir kapının arkasına saklan ve bir kez seslen.",
         "ru": "Две минуты пряток: спрячься за дверью и позови один раз.",
         "zh": "玩两分钟捉迷藏：躲到门后，叫它一声。",
         "cs": "Dvě minuty na schovávanou: schovej se za dveře a jednou zavolej.",
         "hi": "दो मिनट लुका-छिपी खेलें: किसी दरवाज़े के पीछे छिपें और एक बार आवाज़ दें।"},
        {"en": "Let them burn off a burst of energy, then end with one calm minute together.",
         "tr": "Enerjisini bir anda atmasına izin ver, sonra birlikte sakin bir dakikayla bitir.",
         "ru": "Дай питомцу выплеснуть порцию энергии, а потом закончи одной спокойной минутой вместе.",
         "zh": "让它一口气释放精力，然后一起安静地待一分钟收尾。",
         "cs": "Nech mazlíčka vybít dávku energie a pak to společně zakonči jednou klidnou minutou.",
         "hi": "उसे जी भरकर ऊर्जा निकालने दें, फिर साथ बिताए एक शांत मिनट से खेल ख़त्म करें।"},
        {"en": "Roll a crinkly toy across the room and race it together.",
         "tr": "Hışırdayan bir oyuncağı odanın öbür ucuna yuvarla ve birlikte peşinden koşun.",
         "ru": "Покати шуршащую игрушку через комнату и побеги за ней наперегонки.",
         "zh": "把一个会沙沙响的玩具滚过房间，一起去追。",
         "cs": "Kutálej šustivou hračku přes pokoj a zkus s mazlíčkem závod, kdo u ní bude první.",
         "hi": "सरसराने वाले खिलौने को कमरे के पार लुढ़काएँ और साथ में उसके पीछे दौड़ लगाएँ।"},
    ],
    "curious": [
        {"en": "Hide a favourite toy under one of three cups and let them find it.",
         "tr": "Sevdiği oyuncağı üç bardaktan birinin altına sakla ve bulmasına izin ver.",
         "ru": "Спрячь любимую игрушку под одним из трёх стаканчиков и дай питомцу её найти.",
         "zh": "把它最爱的玩具藏在三个杯子中的一个下面，让它找出来。",
         "cs": "Schovej oblíbenou hračku pod jeden ze tří kelímků a nech mazlíčka, ať ji najde.",
         "hi": "उसका पसंदीदा खिलौना तीन कपों में से एक के नीचे छिपाएँ और उसे ढूँढने दें।"},
        {"en": "Teach one tiny new cue today, like a paw touch to your hand.",
         "tr": "Bugün minicik yeni bir işaret öğret, örneğin patisini eline değdirmek.",
         "ru": "Разучи сегодня один крошечный новый сигнал — например, касание лапой твоей ладони.",
         "zh": "今天教一个小小的新口令，比如用爪子碰碰你的手。",
         "cs": "Nauč dnes jeden malinký nový povel, třeba dotek tlapkou o tvou dlaň.",
         "hi": "आज एक छोटा-सा नया इशारा सिखाएँ, जैसे पंजे से आपके हाथ को छूना।"},
        {"en": "Bring in a new smell — a leaf, a pine cone or a clean sock — and let them investigate.",
         "tr": "Yeni bir koku getir — bir yaprak, bir çam kozalağı ya da temiz bir çorap — ve incelemesine izin ver.",
         "ru": "Принеси новый запах — листок, шишку или чистый носок — и дай питомцу его изучить.",
         "zh": "带来一种新气味——一片叶子、一个松果或一只干净的袜子——让它好好研究。",
         "cs": "Přines novou vůni – list, šišku nebo čistou ponožku – a nech mazlíčka, ať ji prozkoumá.",
         "hi": "कोई नई गंध लाएँ — एक पत्ता, चीड़ का शंकु या साफ़ मोज़ा — और उसे जाँच-पड़ताल करने दें।"},
        {"en": "Make a puzzle: a cardboard box with a toy inside and a few paper scraps on top.",
         "tr": "Bir bulmaca yap: içinde bir oyuncak, üstünde birkaç kâğıt parçası olan bir karton kutu.",
         "ru": "Сделай головоломку: картонная коробка, внутри игрушка, сверху немного бумажек.",
         "zh": "做个益智游戏：纸箱里放个玩具，上面盖几张碎纸。",
         "cs": "Vyrob hlavolam: kartonovou krabici s hračkou uvnitř a pár útržků papíru navrch.",
         "hi": "एक पहेली बनाएँ: गत्ते का डिब्बा, अंदर एक खिलौना और ऊपर काग़ज़ के कुछ टुकड़े।"},
        {"en": "Rotate toys: put two away and bring back one they haven't seen for a while.",
         "tr": "Oyuncakları değiştir: ikisini kaldır, bir süredir görmediği birini geri getir.",
         "ru": "Поменяй игрушки: убери две и верни одну, которую питомец давно не видел.",
         "zh": "轮换玩具：收起两个，拿出一个它好久没见的。",
         "cs": "Vystřídej hračky: dvě schovej a vrať jednu, kterou mazlíček dlouho neviděl.",
         "hi": "खिलौने बदलें: दो हटा दें और एक ऐसा वापस लाएँ, जो उसने काफ़ी समय से नहीं देखा।"},
        {"en": "Play a slow “look here” game: point to an object and praise every look.",
         "tr": "Yavaş bir “şuraya bak” oyunu oyna: bir nesneyi göster ve her bakışını öv.",
         "ru": "Поиграй в «посмотри сюда»: покажи на предмет и хвали питомца за каждый взгляд.",
         "zh": "玩个慢节奏的“看这里”游戏：指向一个东西，它每看一次就夸夸它。",
         "cs": "Zahraj si pomalou hru „podívej se sem“: ukaž na nějakou věc a pochval každý pohled.",
         "hi": "धीमा-सा “यहाँ देखो” खेल खेलें: किसी चीज़ की ओर इशारा करें और हर बार देखने पर तारीफ़ करें।"},
        {"en": "Share a safe window view and watch the world together for two minutes.",
         "tr": "Güvenli bir pencere manzarasını paylaş ve iki dakika dünyayı birlikte izleyin.",
         "ru": "Устройся у надёжно закрытого окна и две минуты понаблюдай за миром вместе с питомцем.",
         "zh": "找一扇安全的窗户，一起看两分钟外面的世界。",
         "cs": "Najdi bezpečné místo u okna a dvě minuty s mazlíčkem pozoruj svět.",
         "hi": "किसी सुरक्षित खिड़की से साथ मिलकर दो मिनट तक दुनिया देखें।"},
        {"en": "Rustle a paper bag in a new place and let them discover where the sound comes from.",
         "tr": "Yeni bir yerde bir kâğıt torbayı hışırdat ve sesin nereden geldiğini keşfetmesine izin ver.",
         "ru": "Пошурши бумажным пакетом в новом месте и дай питомцу найти, откуда звук.",
         "zh": "在新的地方揉响一个纸袋，让它去发现声音从哪里来。",
         "cs": "Zašusti papírovým sáčkem na novém místě a nech mazlíčka objevit, odkud zvuk jde.",
         "hi": "किसी नई जगह पर काग़ज़ का थैला सरसराएँ और उसे पता लगाने दें कि आवाज़ कहाँ से आ रही है।"},
    ],
    "rest": [
        {"en": "Dim the lights and play quiet music for two minutes while they settle.",
         "tr": "O yerleşirken ışıkları kıs ve iki dakika sakin bir müzik aç.",
         "ru": "Приглуши свет и включи на две минуты тихую музыку, пока питомец устраивается.",
         "zh": "调暗灯光，放两分钟轻柔的音乐，让它慢慢安顿下来。",
         "cs": "Ztlum světla a na dvě minuty pusť tichou hudbu, zatímco se mazlíček uvelebuje.",
         "hi": "रोशनी धीमी करें और दो मिनट तक हल्का संगीत चलाएँ, जब तक वह आराम से जम जाए।"},
        {"en": "Freshen their resting spot: shake out the blanket and put it back in a calm corner.",
         "tr": "Dinlenme köşesini tazele: battaniyeyi silkele ve sakin bir köşeye geri koy.",
         "ru": "Освежи место отдыха: встряхни плед и верни его в спокойный уголок.",
         "zh": "整理一下它的休息处：抖一抖毯子，放回安静的角落。",
         "cs": "Osvěž místo na odpočinek: vytřep deku a vrať ji do klidného koutu.",
         "hi": "उसकी आराम की जगह ताज़ा करें: कंबल झाड़ें और उसे वापस किसी शांत कोने में रख दें।"},
        {"en": "Keep the home a little quieter for a while and let naps happen.",
         "tr": "Bir süre evi biraz daha sessiz tut ve şekerlemelere izin ver.",
         "ru": "Сделай дом ненадолго потише и не мешай дремать.",
         "zh": "让家里安静一会儿，让它好好打个盹。",
         "cs": "Dopřej domovu na chvíli trochu víc ticha a nech prostor pro dřímání.",
         "hi": "कुछ देर घर को थोड़ा और शांत रखें और झपकियों को होने दें।"},
        {"en": "Sit nearby and breathe slowly for two minutes — calm is contagious.",
         "tr": "Yakınına otur ve iki dakika yavaşça nefes al — sakinlik bulaşıcıdır.",
         "ru": "Сядь рядом и две минуты медленно дыши — спокойствие заразительно.",
         "zh": "坐在它旁边慢慢呼吸两分钟——平静是会传染的。",
         "cs": "Sedni si poblíž a dvě minuty pomalu dýchej – klid je nakažlivý.",
         "hi": "पास बैठें और दो मिनट धीरे-धीरे साँस लें — सुकून एक से दूसरे तक पहुँचता है।"},
        {"en": "Offer a sunny or warm spot and let them choose whether to use it.",
         "tr": "Güneşli ya da sıcak bir köşe sun ve kullanıp kullanmamayı ona bırak.",
         "ru": "Предложи солнечное или тёплое местечко и оставь выбор за питомцем.",
         "zh": "给它准备一个有阳光或暖和的位置，让它自己决定要不要去。",
         "cs": "Nabídni místečko na sluníčku nebo v teple a volbu nech na mazlíčkovi.",
         "hi": "धूप वाली या गर्म जगह दें और उसे ख़ुद चुनने दें कि वहाँ जाना है या नहीं।"},
        {"en": "Swap one busy game for a slow sniff around a quiet room.",
         "tr": "Hareketli bir oyunun yerine sessiz bir odada yavaş bir koklama turu yap.",
         "ru": "Замени одну шумную игру медленным обнюхиванием тихой комнаты.",
         "zh": "把一个热闹的游戏换成在安静房间里慢慢嗅闻。",
         "cs": "Vyměň jednu rušnou hru za pomalé očichávání tichého pokoje.",
         "hi": "एक भागदौड़ वाले खेल की जगह किसी शांत कमरे में धीरे-धीरे सूँघने का मौक़ा दें।"},
        {"en": "Give a gentle two-minute brush with slow strokes in the direction of the coat.",
         "tr": "İki dakika boyunca tüy yönünde yavaş hareketlerle nazikçe tara.",
         "ru": "Две минуты бережно вычёсывай питомца медленными движениями по шерсти.",
         "zh": "顺着毛的方向，慢慢地给它轻梳两分钟。",
         "cs": "Dvě minuty mazlíčka jemně kartáčuj pomalými tahy po srsti.",
         "hi": "दो मिनट तक बालों की दिशा में धीमे हाथों से हल्का ब्रश करें।"},
        {"en": "Let today's routine run at an easy pace — same times, softer voice.",
         "tr": "Bugünkü rutin rahat bir tempoda aksın — aynı saatler, daha yumuşak bir ses.",
         "ru": "Пусть сегодня распорядок идёт в лёгком темпе — то же время, мягче голос.",
         "zh": "让今天的日常节奏放慢一点——时间不变，声音更轻。",
         "cs": "Ať dnešní režim plyne v pohodovém tempu – stejné časy, měkčí hlas.",
         "hi": "आज की दिनचर्या आराम से चलने दें — वही समय, और नरम आवाज़।"},
    ],
    "explore": [
        {"dog": {"en": "Take a new street or turn on today's walk and let them sniff the corners.",
                 "tr": "Bugünkü yürüyüşte yeni bir sokağa ya da köşeye sap ve köşeleri koklamasına izin ver.",
                 "ru": "Сверни сегодня на прогулке на новую улицу и дай собаке обнюхать все углы.",
                 "zh": "今天散步时换一条新街或拐个新弯，让它好好嗅嗅角落。",
                 "cs": "Zahni dnes na procházce do nové ulice a nech psa očichat všechny rohy.",
                 "hi": "आज की सैर में कोई नई गली या नया मोड़ लें और उसे कोने-कोने सूँघने दें।"},
         "cat": {"en": "Open a cupboard or room they rarely see and let them explore it for two minutes.",
                 "tr": "Nadiren gördüğü bir dolabı ya da odayı aç ve iki dakika keşfetmesine izin ver.",
                 "ru": "Открой шкаф или комнату, где кошка бывает редко, и дай ей две минуты всё изучить.",
                 "zh": "打开一个它很少见到的柜子或房间，让它探索两分钟。",
                 "cs": "Otevři skříň nebo pokoj, kam se kočka málokdy dostane, a nech ji dvě minuty všechno prozkoumat.",
                 "hi": "कोई ऐसी अलमारी या कमरा खोलें, जो वह कम ही देख पाती है, और उसे दो मिनट तक खोजबीन करने दें।"}},
        {"dog": {"en": "Give them two sniff breaks on the walk where they choose the direction.",
                 "tr": "Yürüyüşte yönü onun seçtiği iki koklama molası ver.",
                 "ru": "Устрой на прогулке два «перерыва на нюх», когда направление выбирает собака.",
                 "zh": "散步时给它两次嗅闻时间，方向由它决定。",
                 "cs": "Dopřej psovi na procházce dvě „čichací pauzy“, kdy směr vybírá on.",
                 "hi": "सैर में उसे सूँघने के दो ब्रेक दें, जिनमें दिशा वही चुने।"},
         "cat": {"en": "Build a cardboard tunnel and let them be the first to walk through it.",
                 "tr": "Kartondan bir tünel yap ve ilk geçen o olsun.",
                 "ru": "Сделай тоннель из картона и дай кошке первой его пройти.",
                 "zh": "用纸板做一条隧道，让它第一个走过去。",
                 "cs": "Postav tunel z kartonu a nech kočku, ať jím projde jako první.",
                 "hi": "गत्ते की एक सुरंग बनाएँ और उसे सबसे पहले उसमें से गुज़रने दें।"}},
        {"en": "Move one piece of furniture slightly and let them inspect the “new” room.",
         "tr": "Bir mobilyanın yerini biraz değiştir ve “yeni” odayı incelemesine izin ver.",
         "ru": "Чуть передвинь один предмет мебели и дай питомцу осмотреть «новую» комнату.",
         "zh": "把一件家具稍微挪一挪，让它来检查这个“新”房间。",
         "cs": "Trochu posuň jeden kus nábytku a nech mazlíčka, ať si prohlédne „nový“ pokoj.",
         "hi": "फ़र्नीचर की कोई एक चीज़ थोड़ा खिसकाएँ और उसे “नए” कमरे का मुआयना करने दें।"},
        {"en": "Lay a trail of three favourite toys from one room to another.",
         "tr": "Bir odadan diğerine sevdiği üç oyuncaktan bir iz bırak.",
         "ru": "Разложи дорожку из трёх любимых игрушек из одной комнаты в другую.",
         "zh": "从一个房间到另一个房间，摆一条由三个心爱玩具组成的小路。",
         "cs": "Polož z jednoho pokoje do druhého cestičku ze tří oblíbených hraček.",
         "hi": "एक कमरे से दूसरे कमरे तक तीन पसंदीदा खिलौनों की एक पगडंडी बनाएँ।"},
        {"dog": {"en": "Let them watch the world from a new spot — the doorstep, a low window or a bench on your walk, next to you.",
                 "tr": "Dünyayı yeni bir yerden izlemesine izin ver — kapı eşiği, alçak bir pencere ya da yürüyüşte yanında oturduğun bir bank.",
                 "ru": "Дай собаке посмотреть на мир с нового места — с порога, у низкого окна или со скамейки на прогулке, рядом с тобой.",
                 "zh": "让它从一个新地方看看世界——门口、低一点的窗边，或散步时你身旁的长椅。",
                 "cs": "Nech psa pozorovat svět z nového místa – z prahu, od nízkého okna nebo z lavičky na procházce, hezky vedle tebe.",
                 "hi": "उसे किसी नई जगह से दुनिया देखने दें — दहलीज़ से, नीची खिड़की से या सैर में किसी बेंच के पास, आपके बगल में।"},
         "cat": {"en": "Let them look out from a new viewpoint — a steady shelf, a step or a window seat.",
                 "tr": "Yeni bir bakış noktasından izlemesine izin ver — sağlam bir raf, bir basamak ya da pencere önü.",
                 "ru": "Дай кошке посмотреть с новой точки — с устойчивой полки, ступеньки или подоконника.",
                 "zh": "让它从新的角度看看——一个稳固的架子、台阶或窗台。",
                 "cs": "Nech kočku rozhlédnout se z nového místa – ze stabilní police, ze schodu nebo z parapetu.",
                 "hi": "उसे किसी नई जगह से बाहर देखने दें — मज़बूत शेल्फ़ से, सीढ़ी से या खिड़की के पास की बैठक से।"}},
        {"dog": {"en": "Walk your usual route in reverse today.",
                 "tr": "Bugün her zamanki rotanızı tersinden yürü.",
                 "ru": "Пройди сегодня привычный маршрут в обратную сторону.",
                 "zh": "今天把平常的路线反着走一遍。",
                 "cs": "Projdi dnes obvyklou trasu obráceně.",
                 "hi": "आज अपना रोज़ का रास्ता उल्टी दिशा में चलें।"},
         "cat": {"en": "Put a box on its side in a new spot and see who moves in.",
                 "tr": "Bir kutuyu yan yatırıp yeni bir yere koy ve kimin taşınacağını gör.",
                 "ru": "Положи коробку на бок в новом месте и посмотри, кто туда переедет.",
                 "zh": "把一个纸箱侧放在新位置，看看谁会住进去。",
                 "cs": "Polož krabici na bok na nové místo a uvidíš, kdo se do ní nastěhuje.",
                 "hi": "किसी नई जगह पर एक डिब्बा करवट के बल रखें और देखें कि उसमें कौन रहने आता है।"}},
        {"en": "Bring something in from outside — a stick, a stone, a leaf — for a two-minute sniff.",
         "tr": "Dışarıdan bir şey getir — bir dal, bir taş, bir yaprak — iki dakikalık bir koklama için.",
         "ru": "Принеси что-нибудь с улицы — палочку, камешек, листок — на две минуты обнюхивания.",
         "zh": "从外面带回点东西——一根树枝、一块石头、一片叶子——让它嗅两分钟。",
         "cs": "Přines něco zvenku – klacík, kamínek, list – na dvě minuty očichávání.",
         "hi": "बाहर से कुछ ले आएँ — एक टहनी, एक पत्थर, एक पत्ता — दो मिनट सूँघने के लिए।"},
        {"en": "Explore a new texture together: a towel, a doormat or crinkly paper on the floor.",
         "tr": "Birlikte yeni bir doku keşfedin: yerde bir havlu, bir paspas ya da hışırdayan kâğıt.",
         "ru": "Исследуй вместе с питомцем новую фактуру: полотенце, коврик или шуршащую бумагу на полу.",
         "zh": "一起探索新质感：地上的毛巾、门垫或沙沙响的纸。",
         "cs": "Prozkoumej s mazlíčkem nový povrch: ručník, rohožku nebo šustivý papír na zemi.",
         "hi": "साथ मिलकर कोई नई सतह खोजें: फ़र्श पर तौलिया, पायदान या सरसराता काग़ज़।"},
    ],
    "playful": [
        {"en": "Play two minutes of tug or paw-batting with a soft toy — let them win at the end.",
         "tr": "Yumuşak bir oyuncakla iki dakika çekiştirme ya da pati oyunu oyna — sonunda o kazansın.",
         "ru": "Две минуты поиграйте мягкой игрушкой в перетягивание или «лапки» — в конце пусть победит питомец.",
         "zh": "用软玩具玩两分钟拔河或拍爪游戏——最后让它赢。",
         "cs": "Dvě minuty si s mazlíčkem a měkkou hračkou hraj na přetahovanou nebo na plácání tlapkou – na konci nech mazlíčka vyhrát.",
         "hi": "किसी नरम खिलौने से दो मिनट खींचतान या पंजा-थपकी का खेल खेलें — आख़िर में उसे जीतने दें।"},
        {"en": "Invent a silly game: roll a sock ball and cheer every pounce.",
         "tr": "Saçma bir oyun icat et: çoraptan bir top yuvarla ve her atlayışı alkışla.",
         "ru": "Придумай смешную игру: катай мячик из носка и радуйся каждому прыжку.",
         "zh": "发明一个傻傻的小游戏：滚一个袜子球，每次它扑上去都为它欢呼。",
         "cs": "Vymysli praštěnou hru: kutálej kuličku z ponožky a fanděj každému skoku.",
         "hi": "कोई मज़ेदार-सा खेल ईजाद करें: मोज़े की गेंद लुढ़काएँ और हर झपट्टे पर ताली बजाएँ।"},
        {"en": "Play peekaboo around a doorway for two minutes.",
         "tr": "İki dakika kapı aralığında ce-e oyna.",
         "ru": "Две минуты играйте в «ку-ку» из-за дверного проёма.",
         "zh": "在门口和它玩两分钟躲猫猫。",
         "cs": "Dvě minuty si s mazlíčkem hraj na „kuk“ zpoza dveří.",
         "hi": "दो मिनट तक दरवाज़े की ओट से झाँका-झाँकी खेलें।"},
        {"en": "Bring out a toy that squeaks or rustles and let them “catch” it three times.",
         "tr": "Ses çıkaran ya da hışırdayan bir oyuncak çıkar ve onu üç kez “yakalamasına” izin ver.",
         "ru": "Достань пищащую или шуршащую игрушку и дай питомцу «поймать» её три раза.",
         "zh": "拿出一个会吱吱叫或沙沙响的玩具，让它“抓住”三次。",
         "cs": "Vytáhni pískací nebo šustivou hračku a nech mazlíčka, ať ji třikrát „uloví“.",
         "hi": "कोई चूँ-चूँ करने वाला या सरसराने वाला खिलौना निकालें और तीन बार उसे वह खिलौना “पकड़ने” दें।"},
        {"en": "Toss a toy onto a cushion and let them launch after it.",
         "tr": "Bir oyuncağı mindere at ve peşinden fırlamasına izin ver.",
         "ru": "Брось игрушку на подушку и дай питомцу прыгнуть за ней.",
         "zh": "把玩具扔到靠垫上，让它扑过去。",
         "cs": "Hoď hračku na polštář a nech mazlíčka, ať za ní vystřelí.",
         "hi": "किसी खिलौने को गद्दी पर उछालें और उसे उसके पीछे लपकने दें।"},
        {"en": "Practise a trick they already know, with lots of happy praise.",
         "tr": "Zaten bildiği bir numarayı bolca neşeli övgüyle tekrar edin.",
         "ru": "Повторите трюк, который питомец уже знает, с кучей радостной похвалы.",
         "zh": "练习一个它已经会的小把戏，多多开心地夸奖它。",
         "cs": "Zopakuj si s mazlíčkem kousek, který už umí, a nešetři radostnou chválou.",
         "hi": "कोई ऐसा करतब दोहराएँ, जो उसे पहले से आता है, और ख़ूब ख़ुशी से तारीफ़ करें।"},
        {"en": "Drop a crumpled paper ball and play keep-away for two minutes.",
         "tr": "Buruşturulmuş bir kâğıt topu bırak ve iki dakika kaptırmaca oyna.",
         "ru": "Брось скомканный бумажный мячик и две минуты поиграйте в «не отдам».",
         "zh": "丢一个揉皱的纸球，玩两分钟“抢不到”的游戏。",
         "cs": "Pusť na zem zmačkanou papírovou kuličku a dvě minuty si s ním hraj na „nedám“.",
         "hi": "काग़ज़ की मुड़ी-तुड़ी गेंद गिराएँ और दो मिनट “नहीं मिलेगी” वाला खेल खेलें।"},
        {"en": "Copy their play bow or pounce and see if they invite you to keep going.",
         "tr": "Oyun davetini ya da atlayışını taklit et ve devam etmen için seni çağırıyor mu bak.",
         "ru": "Повтори игровое приглашение или прыжок питомца и посмотри, позовёт ли питомец играть дальше.",
         "zh": "模仿它邀请玩耍的姿势或扑跃，看看它会不会邀请你继续。",
         "cs": "Napodob mazlíčkovu herní úklonu nebo výpad a sleduj, jestli tě pozve hrát dál.",
         "hi": "खेलने के लिए उसके झुकने या झपटने की नकल करें और देखें कि क्या आपको आगे खेलने का न्योता मिलता है।"},
    ],
}

# 'Earth or Air' / 'Water, Fire, Earth or Air' when the pet's Sun could be in
# several elements: commas, one "or" before the last item.
_OR = {"en": " or ", "tr": " ya da ", "ru": " или ", "zh": "或", "cs": " nebo ", "hi": " या "}
_LIST_SEP = {"zh": "、"}


def or_list(lang: str, items) -> str:
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    sep = _LIST_SEP.get(lang, ", ")
    last = _OR[lang] if not (lang == "en" and len(items) > 2) else ", or "
    return sep.join(items[:-1]) + last + items[-1]

WHY = {
    "sun": {"en": "Today the Moon is in {sign} ({moon_el}). {Pet_gen} Sun element is {el} and the breed's energy is {energy}/5 — together they point to this mood.",
            "tr": "Bugün Ay {sign_in} ({moon_el}). {Pet_gen} Güneş elementi {el}, ırkının enerjisi {energy}/5 — ikisi birlikte bu modu gösteriyor.",
            "ru": "Сегодня Луна {sign_in} ({moon_el}). Солнечная стихия {pet_gen} — {el}, энергия породы — {energy}/5; вместе они указывают на это настроение.",
            "zh": "今天月亮在{sign}（{moon_el}）。{pet}的太阳元素是{el}，品种精力为{energy}/5——两者一起指向这个状态。",
            "cs": "Měsíc je dnes {sign_in} ({moon_el}). Slunečním živlem {pet_gen} je {el} a energie plemene je {energy}/5 – společně ukazují na tuto náladu.",
            "hi": "आज चंद्रमा {sign_in} है ({moon_el})। {Pet_gen} के सूर्य का तत्व {el} है और नस्ल की ऊर्जा {energy}/5 है — दोनों मिलकर इसी मूड की ओर इशारा करते हैं।"},
    "several": {"en": "Today the Moon is in {sign} ({moon_el}). {Pet_gen} Sun could be {el}, and the breed's energy is {energy}/5 — together they point to this mood.",
                "tr": "Bugün Ay {sign_in} ({moon_el}). {Pet_gen} Güneş elementi {el} olabilir; ırkının enerjisi {energy}/5 — birlikte bu modu gösteriyorlar.",
                "ru": "Сегодня Луна {sign_in} ({moon_el}). Солнце {pet_gen} может быть в стихии: {el}; энергия породы — {energy}/5; вместе они указывают на это настроение.",
                "zh": "今天月亮在{sign}（{moon_el}）。{pet}的太阳元素可能是{el}，品种精力为{energy}/5——两者一起指向这个状态。",
                "cs": "Měsíc je dnes {sign_in} ({moon_el}). Slunečním živlem {pet_gen} může být {el} a energie plemene je {energy}/5 – společně ukazují na tuto náladu.",
                "hi": "आज चंद्रमा {sign_in} है ({moon_el})। {Pet_gen} के सूर्य का तत्व {el} हो सकता है, और नस्ल की ऊर्जा {energy}/5 है — दोनों मिलकर इसी मूड की ओर इशारा करते हैं।"},
    "temperament": {"en": "Today the Moon is in {sign} ({moon_el}). The breed's temperament element is {el} and its energy is {energy}/5 — together they point to this mood.",
                    "tr": "Bugün Ay {sign_in} ({moon_el}). Irkın mizaç elementi {el}, enerjisi {energy}/5 — ikisi birlikte bu modu gösteriyor.",
                    "ru": "Сегодня Луна {sign_in} ({moon_el}). Стихия темперамента породы — {el}, её энергия — {energy}/5; вместе они указывают на это настроение.",
                    "zh": "今天月亮在{sign}（{moon_el}）。品种的性情元素是{el}，精力为{energy}/5——两者一起指向这个状态。",
                    "cs": "Měsíc je dnes {sign_in} ({moon_el}). Živlem temperamentu plemene je {el} a jeho energie je {energy}/5 – společně ukazují na tuto náladu.",
                    "hi": "आज चंद्रमा {sign_in} है ({moon_el})। नस्ल के स्वभाव का तत्व {el} है और उसकी ऊर्जा {energy}/5 है — दोनों मिलकर इसी मूड की ओर इशारा करते हैं।"},
}
NOTE = {"en": "A playful idea for today, just for fun — not a prediction.",
        "tr": "Bugün için eğlencesine bir fikir — bir kehanet değil.",
        "ru": "Игровая идея на сегодня, просто для удовольствия, — не предсказание.",
        "zh": "今天的小点子，图个开心——不是预言。",
        "cs": "Hravý nápad na dnešek, jen pro radost – žádná předpověď.",
        "hi": "आज के लिए एक खेल-भरा सुझाव, बस आनंद के लिए — कोई भविष्यवाणी नहीं।"}


def _text(entry: Dict, pet_type: str) -> Dict[str, str]:
    return entry[pet_type] if pet_type in entry else entry


def _walk(n: int, slot: str, key: str, day: date) -> int:
    """Stateless shuffled deck: a fixed permutation of range(n) per (slot, key,
    year), walked by day of year — no index repeats within n consecutive days
    of the same year, and no history is stored."""
    if n <= 1:
        return 0
    seed = int(hashlib.sha256(f"{slot}|{key}|{day.year}".encode()).hexdigest(), 16)
    perm = list(range(n))
    random.Random(seed).shuffle(perm)
    return perm[day.timetuple().tm_yday % n]


def phase_key(d: date, tz_offset: float = 0.0) -> str:
    """Moon phase bucket at local noon from the elongation Moon − Sun."""
    jd = pm._jd(d, 12 - tz_offset)
    e = (pm._lon(jd, swe.MOON) - pm._lon(jd, swe.SUN)) % 360
    if e < 22.5 or e >= 337.5:
        return "new"
    if e < 157.5:
        return "first_quarter"
    if e < 202.5:
        return "full"
    return "last_quarter"


def sky_line(moon: Dict, lang: str, key: str, day: date) -> str:
    """S2: a waking-hours sign change first, else a line for the noon sign."""
    signs = moon["signs_today"]
    part = ingress_part(moon.get("ingress_hour")) if len(signs) > 1 else None
    if part:
        return SKY_CHANGE[part][lang].format(a=pi.sign_name(lang, signs[0]), b=pi.sign_name(lang, signs[-1]))
    pool = SKY[moon["sign"]]
    return pool[_walk(len(pool), "sky", key, day)][lang]


def card(*, pet_type: str, breed: str, breed_data: Dict, sun_signs: List[str],
         day: date, tz_offset: float = 0.0, lang: str = "en", key: str = "") -> Dict:
    """The daily card. `key` identifies the pet (its data), so two pets on the
    same day can get different texts; the language never changes the pick."""
    lang = lang if lang in SUPPORTED else "en"
    moon = moon_today(day, tz_offset)
    energy = int(breed_data.get("energy_level", 3))
    if sun_signs:
        pet_els = list(dict.fromkeys(pm.ELEMENT[s] for s in sun_signs))
        basis = "sun" if len(pet_els) == 1 else "several"
    else:
        pet_els = [breed_data["element_affinity"]]
        basis = "temperament"
    mood = mood_for(moon["element"], pet_els, energy)
    k = "|".join((pet_type, breed, key))
    ai = _walk(len(ACTIONS[mood]), "action|" + mood, k, day)
    notice_pool = NOTICE[mood][pet_type]
    ni = _walk(len(notice_pool), "notice|" + mood, k, day)
    action = _text(ACTIONS[mood][ai], pet_type)
    sky = sky_line(moon, lang, k, day)
    notice = notice_pool[ni][lang]
    ph = phase_key(day, tz_offset)
    yesterday = date.fromordinal(day.toordinal() - 1)
    show_phase = day.timetuple().tm_yday % 3 == 0 or ph != phase_key(yesterday, tz_offset)
    # The text is always filled (every phase key has a 4-language pool), so a
    # client that shows the phase line never gets null; `show` is the
    # suggested rhythm (every third day and on a phase change).
    phase_text = PHASE[ph][_walk(len(PHASE[ph]), "phase", k, day)][lang]
    why = WHY[basis][lang].format(
        sign=pi.sign_name(lang, moon["sign"]), sign_in=sign_in(lang, moon["sign"]),
        moon_el=pi.element_name(lang, moon["element"]),
        el=(or_list(lang, (pi.element_name(lang, e) for e in pet_els)) if basis == "several"
            else pi.element_list(lang, pet_els)),
        energy=energy, **pi.PET[lang][pet_type])
    return {
        "date": day.isoformat(),
        "moon": {"sign": moon["sign"], "element": moon["element"], "signs_today": moon["signs_today"],
                 "sign_display": pi.sign_name(lang, moon["sign"]), "phase": ph},
        "basis": {"source": "sun" if basis != "temperament" else "temperament", "elements": pet_els,
                  "energy_level": energy},
        "mood": {"key": mood, "label": LABEL[mood][lang]},
        "sky": sky,
        "notice": {"key": f"{mood}_{pet_type}_{ni + 1}", "text": notice},
        "line": sky + ("" if lang == "zh" else " ") + notice,
        "action": {"key": f"{mood}_{ai + 1}", "minutes": 2, "text": action[lang]},
        "phase": {"key": ph, "text": phase_text, "show": show_phase},
        "callbacks": {t: v[lang] for t, v in CALLBACKS.items()},
        "why": why,
        "note": NOTE[lang],
    }


def all_texts():
    """Every user-facing string of the daily card (for the content-policy test)."""
    for d in LABEL.values():
        yield from d.values()
    for pool in SKY.values():
        for e in pool:
            yield from e.values()
    for d in SKY_CHANGE.values():
        yield from d.values()
    for by_sp in NOTICE.values():
        for pool in by_sp.values():
            for e in pool:
                yield from e.values()
    for entries in ACTIONS.values():
        for e in entries:
            for v in (e.values() if "en" in e else (x for sp in e.values() for x in sp.values())):
                yield v
    for pool in PHASE.values():
        for e in pool:
            yield from e.values()
    for d in CALLBACKS.values():
        yield from d.values()
    for d in WHY.values():
        yield from d.values()
    yield from NOTE.values()
