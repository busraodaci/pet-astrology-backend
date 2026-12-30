"""
Transit interpretation library.

Maps (transit_planet, aspect, natal_point) → a short, *transit-specific*
card: what is moving now, how long it lasts, where in the chart it plays out
and whether it is still building or already easing. It never reuses the
natal single-chart texts (those describe a lifelong trait; a transit is a
passing period).

Each card: {title, body, keywords}.

Voice (house style, see locales/TRANSLATING.md):
    • timed: "now", "these weeks", "over a long season"
    • growth-framed, never fatalistic, no health or medical claims
    • hard aspects are "growth points" / "tension that teaches"
    • 2–4 short sentences — readers skim transit lists

Generic cards are built from per-language sentence templates in which
planet and sign names only appear in forms that need no inflection
(TR "natal {np} noktanla", RU apposition "натальная точка {np}",
ZH no inflection), so every planet × aspect pair reads grammatically.
"""

from typing import Dict, Optional, Tuple

from i18n import current_lang, lower
from locales import localized
import natal_i18n as nl

# Canonical aspect labels used by transit_calculator.
ASPECTS = (
    "Conjunction", "Opposition", "Trine", "Square", "Sextile",
    "Quincunx", "Semisextile", "Semisquare", "Sesquiquadrate",
)

# Natal points a transit may touch (angles only when the birth time is known).
NATAL_POINTS = (
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
    "North Node", "South Node", "Ascendant", "Midheaven",
)

# Transit bodies (Chiron is not computed: no asteroid ephemeris is bundled).
TRANSIT_PLANETS = (
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto", "North Node",
)


# ─────────────────────────────────────────────────────────────────────
# English generic building blocks
# ─────────────────────────────────────────────────────────────────────
# theme: noun phrase (shown in brackets); lens: completes "A good time to notice …".
GENERIC_TRANSIT_THEMES: Dict[str, Dict[str, str]] = {
    "Sun":     {"theme": "vitality and identity",
                "lens": "where you want to shine on your own terms"},
    "Moon":    {"theme": "emotional weather",
                "lens": "what your inner world is processing right now"},
    "Mercury": {"theme": "thought and communication",
                "lens": "what wants to be said, written or learned"},
    "Venus":   {"theme": "love, value and beauty",
                "lens": "what draws you closer and what you cherish"},
    "Mars":    {"theme": "drive, action and courage",
                "lens": "where your will wants to move"},
    "Jupiter": {"theme": "growth and opportunity",
                "lens": "where life is offering more room"},
    "Saturn":  {"theme": "structure and responsibility",
                "lens": "where you are being asked to mature"},
    "Uranus":  {"theme": "awakening and change",
                "lens": "where your authentic self is breaking through"},
    "Neptune": {"theme": "imagination and spirit",
                "lens": "where boundaries soften and meaning emerges"},
    "Pluto":   {"theme": "transformation and power",
                "lens": "what is ready to be let go so something truer can grow"},
    "North Node": {"theme": "soul direction",
                   "lens": "the direction you are growing toward"},
    "South Node": {"theme": "inherited gifts",
                   "lens": "what comes easily to you and what you are ready to outgrow"},
    "Ascendant": {"theme": "self-presentation and first impressions",
                  "lens": "how you meet the world and how others first see you"},
    "Midheaven": {"theme": "vocation and public role",
                  "lens": "your direction in work and public life"},
}

# Full sentences, independent of the planets involved.
GENERIC_ASPECT_TEXTURE: Dict[str, str] = {
    "Conjunction":    "The two themes merge for a while and amplify each other.",
    "Opposition":     "The pull between them shows what wants balancing, often through other people.",
    "Trine":          "Support flows easily; the gift is there if you use it.",
    "Square":         "This is tension that teaches: the friction asks for a choice or an adjustment.",
    "Sextile":        "A door opens; a small, deliberate step brings visible movement.",
    "Quincunx":       "The two don't fit neatly, so small, steady adjustments help.",
    "Semisextile":    "A subtle nudge, barely felt but real.",
    "Semisquare":     "A mild restlessness asks for a little attention.",
    "Sesquiquadrate": "Pressure builds slowly and asks for patience.",
}

_EN = {
    "title": "Transit {tp} {asp} natal {np}",
    "verb": {
        "Conjunction": "is crossing", "Opposition": "stands opposite",
        "Trine": "forms a trine to", "Square": "forms a square to",
        "Sextile": "forms a sextile to", "Quincunx": "forms a quincunx to",
        "Semisextile": "forms a semisextile to", "Semisquare": "forms a semisquare to",
        "Sesquiquadrate": "forms a sesquiquadrate to",
    },
    "lead": "Transiting {tp} ({t_theme}) {verb} your natal {np}{where} — {duration}.",
    "where_sign": " in {sign}",
    "house": "It plays out mostly in House {n}: {area}.",
    "lens": "A good time to notice {lens}.",
    "applying": "The aspect is still building toward exact.",
    "separating": "The aspect is past exact and easing off.",
    "duration": {
        "Moon": "a matter of hours", "Sun": "a few days", "Mercury": "a few days",
        "Venus": "a few days", "Mars": "about a week",
        "Jupiter": "a few weeks, longer when it turns retrograde",
        "Saturn": "these weeks and months",
        "Uranus": "a long season, often in several passes",
        "Neptune": "a long season, often in several passes",
        "Pluto": "a long season, often in several passes",
        "North Node": "these months",
    },
    "default_duration": "for a while",
    "default_theme": ("energy", "the energy at play"),
}


# ─────────────────────────────────────────────────────────────────────
# Bespoke cards (slow transits to personal points). Body is timed and
# transit-framed; the house / phase sentences are appended at render time.
# Key shape: (transit_planet, aspect, natal_point)
# ─────────────────────────────────────────────────────────────────────

BESPOKE_INTERPRETATIONS: Dict[Tuple[str, str, str], Dict[str, str]] = {
    ("Saturn", "Conjunction", "Sun"): {
        "title": "Saturn Crosses Your Sun",
        "body": (
            "A season of consolidation over these months. Who you've become is "
            "weighed against who you set out to be: boundaries firm up, ambitions "
            "sharpen, and casual routines may no longer feel like enough. Steady, "
            "patient effort now builds something that lasts."
        ),
        "keywords": ["maturation", "responsibility", "identity", "boundaries"],
    },
    ("Saturn", "Square", "Moon"): {
        "title": "Saturn Tests the Heart's Foundations",
        "body": (
            "For a while, old emotional patterns ask to be looked at honestly. You "
            "may feel more inward than usual; this is space being made for what is "
            "real. Simple routines and the company of people who steady you help."
        ),
        "keywords": ["emotional maturity", "inner work", "quiet time"],
    },
    ("Saturn", "Conjunction", "Moon"): {
        "title": "Saturn Meets the Moon",
        "body": (
            "An emotional seriousness settles in for a while. What used to feel "
            "light may feel weightier, and what used to overflow may feel contained "
            "— the heart is learning structure. Give your feelings a steady rhythm "
            "and room to be heard."
        ),
        "keywords": ["emotional structure", "containment", "stillness"],
    },
    ("Jupiter", "Trine", "Sun"): {
        "title": "Jupiter Supports Your Sun",
        "body": (
            "A period of permission to expand. Opportunities can arrive without "
            "forcing, and your natural gifts find willing audiences. Ease is easy "
            "to waste — choose where you want the extra room to go."
        ),
        "keywords": ["opportunity", "natural ease", "expansion"],
    },
    ("Pluto", "Conjunction", "Sun"): {
        "title": "Pluto Deepens Your Identity",
        "body": (
            "A slow, deep rewriting of who you take yourself to be, unfolding over "
            "a long season. What no longer feels authentic loosens its hold — in "
            "work, relationships or self-image. There's no need to rebuild quickly; "
            "give the new shape time to form."
        ),
        "keywords": ["transformation", "renewal", "authenticity"],
    },
    ("Uranus", "Conjunction", "Moon"): {
        "title": "Uranus Awakens the Heart",
        "body": (
            "Your emotional landscape is changing, sometimes without warning. What "
            "you wanted yesterday may not move you today. This is room for freedom "
            "opening up, even when it feels unfamiliar. Trust the new pulse."
        ),
        "keywords": ["emotional freedom", "sudden insight", "honesty"],
    },
    ("Neptune", "Square", "Sun"): {
        "title": "Neptune Softens the Self",
        "body": (
            "For a long season identity can feel less solid and certainty may blur. "
            "This can feel confusing, and it can also open you to something larger "
            "than yourself. Stay anchored in simple, practical routines while the "
            "inner landscape reorganises, and double-check important facts."
        ),
        "keywords": ["dissolution", "spiritual opening", "groundedness"],
    },
}


# ─── TR / RU / ZH generic transit text ───────────────────────────────
_I18N = {
    "tr": {
        "title": "Transit {tp} {asp} natal {np}",
        "lead": "Transit {tp} ({t_theme}) şu sıralar {where}natal {np} noktanla {asp} açısı yapıyor — {duration}.",
        "where_sign": "{sign_in} duran ",
        "house": "Etkisini en çok {n}. evde, yani {area} alanında hissedersin.",
        "lens": "Şunu fark etmek için iyi bir zaman: {lens}.",
        "applying": "Açı henüz tam olmadı, güçlenmeye devam ediyor.",
        "separating": "Açı tam noktasını geçti ve yavaşça çözülüyor.",
        "duration": {
            "Moon": "birkaç saatlik bir etki", "Sun": "birkaç günlük bir etki",
            "Mercury": "birkaç günlük bir etki", "Venus": "birkaç günlük bir etki",
            "Mars": "yaklaşık bir haftalık bir etki",
            "Jupiter": "birkaç haftalık, geri harekette daha uzun süren bir dönem",
            "Saturn": "haftalar ve aylar süren bir dönem",
            "Uranus": "çoğu zaman birkaç geçişle ilerleyen uzun bir dönem",
            "Neptune": "çoğu zaman birkaç geçişle ilerleyen uzun bir dönem",
            "Pluto": "çoğu zaman birkaç geçişle ilerleyen uzun bir dönem",
            "North Node": "aylar süren bir dönem",
        },
        "default_duration": "bir süre devam eden bir etki",
        "themes": {
            "Sun": ("canlılık ve kimlik", "kendi koşullarınla parlamak istediğin yer"),
            "Moon": ("duygusal hava durumu", "iç dünyanın şu anda işlediği şey"),
            "Mercury": ("düşünce ve iletişim", "söylenmek, yazılmak ya da öğrenilmek isteyen şey"),
            "Venus": ("sevgi, değer ve güzellik", "seni yakınlaştıran ve değer verdiğin şey"),
            "Mars": ("dürtü, eylem ve cesaret", "iradenin harekete geçmek istediği yer"),
            "Jupiter": ("büyüme ve fırsat", "hayatın sana daha çok alan açtığı yer"),
            "Saturn": ("yapı ve sorumluluk", "olgunlaşman istenen yer"),
            "Uranus": ("uyanış ve değişim", "gerçek benliğinin kabuğunu kırdığı yer"),
            "Neptune": ("hayal gücü ve ruh", "sınırların yumuşadığı ve anlamın belirdiği yer"),
            "Pluto": ("dönüşüm ve güç", "daha gerçek bir şeyin büyümesi için bırakılmaya hazır olan"),
            "North Node": ("ruhun yönü", "büyüyerek ilerlediğin yön"),
            "South Node": ("getirdiğin armağanlar", "sana kolay gelen ve artık aşmaya hazır olduğun şey"),
            "Ascendant": ("kendini sunuş ve ilk izlenim", "dünyayla nasıl karşılaştığın ve başkalarının seni ilk nasıl gördüğü"),
            "Midheaven": ("meslek ve toplumsal rol", "iş ve toplum hayatındaki yönün"),
        },
        "default": ("enerji", "işleyen enerji"),
        "texture": {
            "Conjunction": "İki tema bir süre birleşiyor ve birbirini güçlendiriyor.",
            "Opposition": "Aradaki çekim, neyin dengelenmek istediğini gösteriyor; bu çoğu zaman başka insanlar üzerinden olur.",
            "Trine": "Destek kolayca akıyor; armağan orada, kullanman yeter.",
            "Square": "Bu öğreten bir gerilim: sürtünme senden bir seçim ya da bir ayar istiyor.",
            "Sextile": "Bir kapı aralanıyor; küçük ve bilinçli bir adım görünür bir hareket getirir.",
            "Quincunx": "İki tema kolayca örtüşmüyor; küçük ve düzenli ayarlar işe yarar.",
            "Semisextile": "İnce bir dürtü; zor fark edilir ama gerçektir.",
            "Semisquare": "Hafif bir huzursuzluk biraz ilgi istiyor.",
            "Sesquiquadrate": "Baskı yavaş birikiyor ve sabır istiyor.",
        },
    },
    "ru": {
        "title": "{tp} (транзит) — {asp} — {np} (натал)",
        "lead": "Сейчас {tp} в транзите ({t_theme}) и твоя натальная точка {np}{where} образуют {asp_acc}: это {duration}.",
        "where_sign": " ({sign_in})",
        "house": "Сильнее всего это проявляется в {n}-м доме — в сфере «{area}».",
        "lens": "Хорошее время, чтобы заметить: {lens}.",
        "applying": "Аспект ещё набирает силу и приближается к точному.",
        "separating": "Аспект уже прошёл точку точности и постепенно ослабевает.",
        "duration": {
            "Moon": "влияние на несколько часов", "Sun": "влияние на несколько дней",
            "Mercury": "влияние на несколько дней", "Venus": "влияние на несколько дней",
            "Mars": "влияние примерно на неделю",
            "Jupiter": "период в несколько недель, при ретроградном движении — дольше",
            "Saturn": "период на недели и месяцы",
            "Uranus": "долгий период, часто в несколько проходов",
            "Neptune": "долгий период, часто в несколько проходов",
            "Pluto": "долгий период, часто в несколько проходов",
            "North Node": "период на месяцы",
        },
        "default_duration": "влияние на какое-то время",
        "acc": {"Opposition": "оппозицию"},
        "themes": {
            "Sun": ("жизненная сила и идентичность", "где тебе хочется сиять по-своему"),
            "Moon": ("эмоциональная погода", "что твой внутренний мир проживает сейчас"),
            "Mercury": ("мысль и общение", "что хочет быть сказано, написано или изучено"),
            "Venus": ("любовь, ценности и красота", "что тебя притягивает и что тебе дорого"),
            "Mars": ("воля, действие и смелость", "куда хочет двигаться твоя воля"),
            "Jupiter": ("рост и возможности", "где жизнь даёт тебе больше пространства"),
            "Saturn": ("структура и ответственность", "где от тебя ждут взросления"),
            "Uranus": ("пробуждение и перемены", "где прорывается твоё подлинное «я»"),
            "Neptune": ("воображение и дух", "где смягчаются границы и проступает смысл"),
            "Pluto": ("трансформация и сила", "что готово уйти, чтобы выросло что-то более настоящее"),
            "North Node": ("направление души", "в какую сторону ты растёшь"),
            "South Node": ("унаследованные дары", "что даётся тебе легко и из чего пора вырасти"),
            "Ascendant": ("самоподача и первое впечатление", "как ты встречаешь мир и каким тебя видят с первого взгляда"),
            "Midheaven": ("призвание и общественная роль", "твоё направление в работе и общественной жизни"),
        },
        "default": ("энергия", "действующую энергию"),
        "texture": {
            "Conjunction": "Две темы на время сливаются и усиливают друг друга.",
            "Opposition": "Притяжение между ними показывает, что просит равновесия, — часто через других людей.",
            "Trine": "Поддержка течёт легко: дар уже здесь, стоит им воспользоваться.",
            "Square": "Это напряжение, которое учит: трение просит выбора или настройки.",
            "Sextile": "Открывается дверь: небольшой осознанный шаг даёт заметное движение.",
            "Quincunx": "Темы не сходятся сами собой, поэтому помогают небольшие постоянные подстройки.",
            "Semisextile": "Тонкий толчок — едва заметный, но настоящий.",
            "Semisquare": "Лёгкое беспокойство просит немного внимания.",
            "Sesquiquadrate": "Давление нарастает медленно и просит терпения.",
        },
    },
    "zh": {
        "title": "行运{tp}{asp}本命{np}",
        "lead": "行运{tp}（{t_theme}）此刻与你本命{where}的{np}形成{asp}——{duration}。",
        "where_sign": "落{sign}",
        "house": "它主要在第{n}宫，也就是{area}的领域展开。",
        "lens": "这是留意以下方面的好时机：{lens}。",
        "applying": "相位仍在靠近精确，力量正在增强。",
        "separating": "相位已过精确点，正在慢慢减弱。",
        "duration": {
            "Moon": "影响约几个小时", "Sun": "影响约几天", "Mercury": "影响约几天",
            "Venus": "影响约几天", "Mars": "影响约一周",
            "Jupiter": "持续几周，逆行时更久", "Saturn": "持续数周到数月",
            "Uranus": "是一段漫长的时期，常分几次经过",
            "Neptune": "是一段漫长的时期，常分几次经过",
            "Pluto": "是一段漫长的时期，常分几次经过",
            "North Node": "持续数月",
        },
        "default_duration": "会持续一段时间",
        "themes": {
            "Sun": ("活力与身份", "你想以自己的方式闪耀的地方"),
            "Moon": ("情绪天气", "你的内心世界此刻正在消化的东西"),
            "Mercury": ("思想与沟通", "想被说出、写下或学习的东西"),
            "Venus": ("爱、价值与美", "吸引你靠近、让你珍惜的东西"),
            "Mars": ("驱动、行动与勇气", "你的意志想要前进的方向"),
            "Jupiter": ("成长与机遇", "生活为你提供更多空间的地方"),
            "Saturn": ("结构与责任", "你被要求成熟起来的地方"),
            "Uranus": ("觉醒与变化", "你真实的自我正在破土而出的地方"),
            "Neptune": ("想象与灵性", "界限变得柔软、意义浮现的地方"),
            "Pluto": ("转化与力量", "准备放手、好让更真实之物生长的东西"),
            "North Node": ("灵魂方向", "你正在成长的方向"),
            "South Node": ("与生俱来的天赋", "对你来说轻而易举、而你已准备好超越的东西"),
            "Ascendant": ("自我呈现与第一印象", "你如何面对世界，以及别人第一眼如何看你"),
            "Midheaven": ("事业与公众角色", "你在工作与公众生活中的方向"),
        },
        "default": ("能量", "正在运作的能量"),
        "texture": {
            "Conjunction": "两个主题暂时融合，彼此放大。",
            "Opposition": "它们之间的拉力显示出需要平衡的地方，往往通过他人呈现。",
            "Trine": "支持顺畅流动；礼物就在这里，只等你去用。",
            "Square": "这是一种会教你东西的张力：摩擦在请你做出选择或调整。",
            "Sextile": "一扇门打开了；一个小小的、有意识的行动就能带来看得见的进展。",
            "Quincunx": "两者不太契合，细小而持续的调整会有帮助。",
            "Semisextile": "轻微的推动，几乎察觉不到，却真实存在。",
            "Semisquare": "轻微的不安在请你多留意一点。",
            "Sesquiquadrate": "压力缓慢累积，需要耐心。",
        },
    },
    # CS: "tranzitní"/"natální" are soft adjectives (same form for every
    # gender), so planet names stay nominative; houses as "{n}. domu" (genitive).
    "cs": {
        "title": "{tp} (tranzit) — {asp} — {np} (natální)",
        "lead": "Tranzitní {tp} ({t_theme}) a natální {np}{where} teď tvoří {asp_acc}: {duration}.",
        "where_sign": " ({sign_in})",
        "house": "Nejvíc se to projeví v oblasti {n}. domu — „{area}“.",
        "lens": "Teď je dobrá chvíle všimnout si: {lens}.",
        "applying": "Aspekt ještě sílí a blíží se k přesnosti.",
        "separating": "Aspekt už prošel bodem přesnosti a postupně slábne.",
        "duration": {
            "Moon": "potrvá to několik hodin", "Sun": "potrvá to několik dní",
            "Mercury": "potrvá to několik dní", "Venus": "potrvá to několik dní",
            "Mars": "potrvá to zhruba týden",
            "Jupiter": "potrvá to několik týdnů, při retrográdním pohybu déle",
            "Saturn": "jde o týdny a měsíce",
            "Uranus": "jde o dlouhé období, často v několika průchodech",
            "Neptune": "jde o dlouhé období, často v několika průchodech",
            "Pluto": "jde o dlouhé období, často v několika průchodech",
            "North Node": "jde o několik měsíců",
        },
        "default_duration": "potrvá to nějakou dobu",
        "acc": {"Conjunction": "konjunkci", "Square": "kvadraturu", "Opposition": "opozici",
                "Semisquare": "semikvadraturu", "Sesquiquadrate": "seskvikvadraturu"},
        "themes": {
            "Sun": ("životní síla a identita", "kde chceš zářit po svém"),
            "Moon": ("citové počasí", "co tvůj vnitřní svět právě prožívá"),
            "Mercury": ("myšlení a komunikace", "co chce být řečeno, napsáno nebo prozkoumáno"),
            "Venus": ("láska, hodnoty a krása", "co tě přitahuje a čeho si ceníš"),
            "Mars": ("vůle, čin a odvaha", "kam se chce pohnout tvoje vůle"),
            "Jupiter": ("růst a příležitosti", "kde ti život dává víc prostoru"),
            "Saturn": ("struktura a odpovědnost", "kde se od tebe čeká, že dozraješ"),
            "Uranus": ("probuzení a změna", "kde se prodírá na povrch tvoje pravé já"),
            "Neptune": ("představivost a duch", "kde měknou hranice a vynořuje se smysl"),
            "Pluto": ("proměna a síla", "co je připravené odejít, aby mohlo vyrůst něco pravdivějšího"),
            "North Node": ("směr duše", "kterým směrem rosteš"),
            "South Node": ("zděděné dary", "co ti jde snadno a z čeho už vyrůstáš"),
            "Ascendant": ("sebeprezentace a první dojem", "jak vstupuješ do světa a jak tě lidé vidí na první pohled"),
            "Midheaven": ("poslání a veřejná role", "tvůj směr v práci a ve veřejném životě"),
        },
        "default": ("energie", "energie, která právě působí"),
        "texture": {
            "Conjunction": "Obě témata na čas splývají a navzájem se posilují.",
            "Opposition": "Tah mezi nimi ukazuje, co žádá rovnováhu — často skrze druhé lidi.",
            "Trine": "Podpora plyne snadno: dar už je tu, stačí ho využít.",
            "Square": "Je to napětí, které učí: tření si žádá volbu nebo úpravu.",
            "Sextile": "Otevírají se dveře: malý vědomý krok přinese viditelný pohyb.",
            "Quincunx": "Témata do sebe sama nezapadnou, proto pomáhají malé, stálé úpravy.",
            "Semisextile": "Jemné postrčení — sotva znatelné, ale skutečné.",
            "Semisquare": "Lehký neklid si žádá trochu pozornosti.",
            "Sesquiquadrate": "Tlak narůstá pomalu a žádá trpělivost.",
        },
    },
    # HI: planet names are all masculine ("बना रहा है"); {n} is the oblique
    # ordinal from natal_i18n.house_n ("चौथे भाव में").
    "hi": {
        "title": "{tp} (गोचर) — {asp} — {np} (जन्म कुंडली)",
        "lead": "गोचर में चल रहा {tp} ({t_theme}) इस समय आपकी जन्म कुंडली के {np}{where} के साथ {asp_acc} बना रहा है — {duration}।",
        "where_sign": " ({sign_in})",
        "house": "इसका असर सबसे ज़्यादा {n} भाव में, यानी “{area}” के क्षेत्र में दिखता है।",
        "lens": "यह ध्यान देने का अच्छा समय है: {lens}।",
        "applying": "दृष्टि अभी बन रही है और सटीक बिंदु की ओर बढ़ रही है।",
        "separating": "दृष्टि सटीक बिंदु पार कर चुकी है और धीरे-धीरे ढीली पड़ रही है।",
        "duration": {
            "Moon": "इसका असर कुछ घंटों तक रहता है", "Sun": "इसका असर कुछ दिनों तक रहता है",
            "Mercury": "इसका असर कुछ दिनों तक रहता है", "Venus": "इसका असर कुछ दिनों तक रहता है",
            "Mars": "इसका असर लगभग एक सप्ताह तक रहता है",
            "Jupiter": "यह कुछ सप्ताहों का दौर है, वक्री होने पर इससे लंबा",
            "Saturn": "यह हफ़्तों और महीनों का दौर है",
            "Uranus": "यह एक लंबा दौर है, जो अक्सर कई चरणों में गुज़रता है",
            "Neptune": "यह एक लंबा दौर है, जो अक्सर कई चरणों में गुज़रता है",
            "Pluto": "यह एक लंबा दौर है, जो अक्सर कई चरणों में गुज़रता है",
            "North Node": "यह महीनों का दौर है",
        },
        "default_duration": "इसका असर कुछ समय तक रहता है",
        "themes": {
            "Sun": ("जीवन-शक्ति और पहचान", "अपने ढंग से चमकने की आपकी चाह कहाँ है"),
            "Moon": ("भावनाओं का मौसम", "आपके मन में इस समय क्या चल रहा है"),
            "Mercury": ("विचार और संवाद", "क्या कहने, लिखने या सीखने लायक है"),
            "Venus": ("प्रेम, मूल्य और सौंदर्य", "आपको क्या आकर्षित करता है और क्या प्रिय है"),
            "Mars": ("ऊर्जा, कर्म और साहस", "आपकी इच्छाशक्ति किस दिशा में बढ़ना चाहती है"),
            "Jupiter": ("विकास और अवसर", "जीवन आपको कहाँ ज़्यादा जगह दे रहा है"),
            "Saturn": ("संरचना और ज़िम्मेदारी", "जीवन आपसे कहाँ परिपक्वता माँग रहा है"),
            "Uranus": ("जागृति और बदलाव", "आपका असली रूप कहाँ से बाहर आ रहा है"),
            "Neptune": ("कल्पना और आत्मा", "कहाँ सीमाएँ नरम हो रही हैं और अर्थ उभर रहा है"),
            "Pluto": ("रूपांतरण और शक्ति", "क्या जाने को तैयार है, ताकि कुछ ज़्यादा सच्चा उग सके"),
            "North Node": ("आत्मा की दिशा", "आपका विकास किस दिशा में हो रहा है"),
            "South Node": ("विरासत में मिले गुण", "क्या आपको आसानी से आता है और किससे आगे बढ़ने का समय आ गया है"),
            "Ascendant": ("आत्म-प्रस्तुति और पहली छाप", "दुनिया से आपकी मुलाक़ात कैसी होती है और लोग आपको पहली नज़र में कैसे देखते हैं"),
            "Midheaven": ("पेशा और सार्वजनिक भूमिका", "काम और सार्वजनिक जीवन में आपकी दिशा"),
        },
        "default": ("ऊर्जा", "सक्रिय ऊर्जा"),
        "texture": {
            "Conjunction": "दोनों विषय कुछ समय के लिए एक हो जाते हैं और एक-दूसरे को बढ़ाते हैं।",
            "Opposition": "इनके बीच का खिंचाव दिखाता है कि किस चीज़ को संतुलन चाहिए — अक्सर दूसरे लोगों के ज़रिए।",
            "Trine": "सहारा आसानी से बहता है: उपहार यहीं है, बस उसका उपयोग करना है।",
            "Square": "यह सिखाने वाला तनाव है: यह घर्षण कोई चुनाव या बदलाव माँगता है।",
            "Sextile": "एक दरवाज़ा खुलता है: एक छोटा, सोचा-समझा क़दम साफ़ दिखने वाली हलचल लाता है।",
            "Quincunx": "दोनों विषय अपने आप मेल नहीं खाते, इसलिए छोटे और लगातार समायोजन मदद करते हैं।",
            "Semisextile": "यह एक हल्की-सी हलचल है — बहुत धीमी, पर असली।",
            "Semisquare": "हल्की बेचैनी थोड़ा ध्यान माँगती है।",
            "Sesquiquadrate": "दबाव धीरे-धीरे बढ़ता है और धैर्य माँगता है।",
        },
    },
}


def _house_area(lang: str, n: int) -> Optional[str]:
    if lang == "en":
        from natal_interpreter import _HOUSE_AREA
        return _HOUSE_AREA.get(int(n))
    return nl.house_area(lang, n)


def _tail(lang: str, natal_house: Optional[int], phase: Optional[str],
          lens: Optional[str]) -> list:
    """House / lens / phase sentences shared by generic and bespoke cards."""
    L = _EN if lang == "en" else _I18N[lang]
    out = []
    if natal_house:
        area = _house_area(lang, natal_house)
        if area:
            out.append(L["house"].format(n=nl.house_n(lang, natal_house), area=area))
    if lens:
        out.append(L["lens"].format(lens=lens))
    if phase in ("applying", "separating"):
        out.append(L[phase])
    return out


def _join(lang: str, parts) -> str:
    return ("" if lang == "zh" else " ").join(p for p in parts if p)


def _generic_interpretation(transit_planet: str, aspect: str, natal_planet: str,
                            natal_sign: Optional[str] = None,
                            natal_house: Optional[int] = None,
                            phase: Optional[str] = None) -> Dict:
    """Generic, grammatical transit card for any (transit, aspect, natal) triple."""
    lang = current_lang()
    if lang != "en":
        return _generic_i18n(lang, transit_planet, aspect, natal_planet,
                             natal_sign, natal_house, phase)
    d_theme, d_lens = _EN["default_theme"]
    t = GENERIC_TRANSIT_THEMES.get(transit_planet, {"theme": d_theme})
    n = GENERIC_TRANSIT_THEMES.get(natal_planet, {"theme": d_theme, "lens": d_lens})
    lead = _EN["lead"].format(
        tp=transit_planet, t_theme=t["theme"],
        verb=_EN["verb"].get(aspect, f"forms a {aspect.lower()} to"),
        np=natal_planet,
        where=_EN["where_sign"].format(sign=natal_sign) if natal_sign else "",
        duration=_EN["duration"].get(transit_planet, _EN["default_duration"]))
    body = _join("en", [lead, GENERIC_ASPECT_TEXTURE.get(aspect, "")]
                 + _tail("en", natal_house, phase, n.get("lens") or d_lens))
    return {"title": _EN["title"].format(tp=transit_planet, asp=aspect.lower(), np=natal_planet),
            "body": body, "keywords": []}


def _generic_i18n(lang, tp, aspect, np_, natal_sign=None, natal_house=None, phase=None):
    L = _I18N[lang]
    t_theme, _ = L["themes"].get(tp, L["default"])
    _, lens = L["themes"].get(np_, L["default"])
    asp = nl.aspect(lang, aspect)
    asp_l = asp if lang == "zh" else lower(lang, asp)
    where = ""
    if natal_sign:
        where = L["where_sign"].format(sign=nl.sign(lang, natal_sign),
                                       sign_in=nl.sign_in(lang, natal_sign))
    kw = dict(tp=nl.planet(lang, tp), np=nl.planet(lang, np_), asp=asp_l,
              asp_acc=(L.get("acc") or {}).get(aspect, asp_l), t_theme=t_theme,
              where=where, duration=L["duration"].get(tp, L["default_duration"]))
    body = _join(lang, [L["lead"].format(**kw), L["texture"].get(aspect, "")]
                 + _tail(lang, natal_house, phase, lens or L["default"][1]))
    return {"title": L["title"].format(**kw), "body": body, "keywords": []}


# ─────────────────────────────────────────────────────────────────────
# Public lookup
# ─────────────────────────────────────────────────────────────────────

def get_transit_interpretation(transit_planet: str, aspect: str, natal_planet: str,
                               natal_sign: Optional[str] = None,
                               natal_house: Optional[int] = None,
                               phase: Optional[str] = None) -> Dict:
    """Card for a (transit, aspect, natal) triple: bespoke when written,
    otherwise generic. `natal_house` None (unknown birth time) → no house text."""
    lang = current_lang()
    key = (transit_planet, aspect, natal_planet)
    table = localized(BESPOKE_INTERPRETATIONS, "transit_interpretations",
                      "BESPOKE_INTERPRETATIONS", lang)
    entry = table.get(key)
    if entry is None:
        return _generic_interpretation(transit_planet, aspect, natal_planet,
                                       natal_sign, natal_house, phase)
    tail = _tail(lang, natal_house, phase, None)
    return {"title": entry["title"], "body": _join(lang, [entry["body"]] + tail),
            "keywords": list(entry.get("keywords") or [])}


def annotate_aspects(aspect_list):
    """Attach an `interpretation` card to every transit aspect in place
    (uses the aspect's natal_sign / natal_house / phase when present)."""
    for asp in aspect_list:
        asp["interpretation"] = get_transit_interpretation(
            asp["transit_planet"], asp["aspect"], asp["natal_planet"],
            asp.get("natal_sign"), asp.get("natal_house"), asp.get("phase"))
    return aspect_list
