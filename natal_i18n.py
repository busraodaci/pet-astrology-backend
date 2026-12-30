"""
Hand-written templates and fragments for the natal reading in TR / RU / ZH.

The natal synthesis, dignity notes and chart headlines are assembled from
pieces, so they can't be translated piece by piece (Turkish suffixes, Russian
cases). Each language gets its own sentence templates, written so planet and
sign names only ever appear in a form that needs no inflection:

    TR  "{sign} burcunda", "{planet} enerjisi", "{n}. evde"
    RU  sign_in("Leo") → "во Льве" (prepositional with its preposition);
        planets always nominative, as the grammatical subject
    ZH  no inflection needed

English stays in the original modules; these tables are only used when
current_lang() is not "en".
"""

import json
import os
from typing import Dict

from i18n import DEFAULT

_NAMES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales", "names.json")
with open(_NAMES_PATH, encoding="utf-8") as _f:
    NAMES = json.load(_f)


def name(lang: str, group: str, value: str) -> str:
    """Display name for an identifier: name('tr', 'sign', 'Leo') → 'Aslan'."""
    if value is None:
        return value
    return (NAMES.get(lang, {}).get(group, {}) or {}).get(value) \
        or NAMES[DEFAULT].get(group, {}).get(value, value)


def planet(lang, p):
    """Planet / point name for prose. Points whose display label carries a
    gloss ("Medium coeli (MC)") use their short form from names.json
    `planet_short`, so templates like "{planet} ({gloss})" never read
    "(MC) (…)"."""
    short = (NAMES.get(lang, {}).get("planet_short") or {}).get(p)
    return short or name(lang, "planet", p)


def planet_label(lang, p):
    """Full display label, as in the UI tables ("Medium coeli (MC)")."""
    return name(lang, "planet", p)


def sign(lang, s):    return name(lang, "sign", s)
def aspect(lang, a):  return name(lang, "aspect", a)


def house_label(lang: str, n) -> str:
    return (NAMES.get(lang) or NAMES[DEFAULT]).get("house", "House {n}").replace("{n}", str(n))


# Russian: "in <sign>" with the right preposition and prepositional case.
SIGN_IN_RU = {
    "Aries": "в Овне", "Taurus": "в Тельце", "Gemini": "в Близнецах", "Cancer": "в Раке",
    "Leo": "во Льве", "Virgo": "в Деве", "Libra": "в Весах", "Scorpio": "в Скорпионе",
    "Sagittarius": "в Стрельце", "Capricorn": "в Козероге", "Aquarius": "в Водолее",
    "Pisces": "в Рыбах",
}


# Czech: "in <sign>" — locative with v/ve.
SIGN_IN_CS = {
    "Aries": "v Beranu", "Taurus": "v Býku", "Gemini": "v Blížencích", "Cancer": "v Raku",
    "Leo": "ve Lvu", "Virgo": "v Panně", "Libra": "ve Vahách", "Scorpio": "ve Štíru",
    "Sagittarius": "ve Střelci", "Capricorn": "v Kozorohu", "Aquarius": "ve Vodnáři",
    "Pisces": "v Rybách",
}


def sign_in(lang: str, s: str) -> str:
    """'in <sign>' phrase: TR 'Aslan burcunda', RU 'во Льве', ZH '狮子座',
    CS 've Lvu', HI 'सिंह राशि में'."""
    if lang == "tr":
        return f"{sign(lang, s)} burcunda"
    if lang == "ru":
        return SIGN_IN_RU.get(s, f"в знаке {sign(lang, s)}")
    if lang == "zh":
        return sign(lang, s)
    if lang == "cs":
        return SIGN_IN_CS.get(s, f"ve znamení {sign(lang, s)}")
    if lang == "hi":
        return f"{sign(lang, s)} राशि में"
    return f"in {s}"


# Hindi ordinals for houses. Oblique form ("चौथे भाव में") before a
# postposition; direct form ("चौथा भाव") as a subject/label.
HI_ORD_OBLIQUE = {1: "पहले", 2: "दूसरे", 3: "तीसरे", 4: "चौथे", 5: "पाँचवें", 6: "छठे",
                  7: "सातवें", 8: "आठवें", 9: "नौवें", 10: "दसवें", 11: "ग्यारहवें", 12: "बारहवें"}
HI_ORD_DIRECT = {1: "पहला", 2: "दूसरा", 3: "तीसरा", 4: "चौथा", 5: "पाँचवाँ", 6: "छठा",
                 7: "सातवाँ", 8: "आठवाँ", 9: "नौवाँ", 10: "दसवाँ", 11: "ग्यारहवाँ", 12: "बारहवाँ"}


def house_in(lang: str, n) -> str:
    """'in the <n>th house' phrase: CS 'v 4. domě', HI 'चौथे भाव में'
    (other languages keep their own templates)."""
    n = int(n)
    if lang == "cs":
        # "ve" before a cluster: ve 2. (druhém), ve 3. (třetím), ve 4. (čtvrtém), ve 12. (dvanáctém)
        return f"{'ve' if n in (2, 3, 4, 12) else 'v'} {n}. domě"
    if lang == "hi":
        return f"{HI_ORD_OBLIQUE.get(n, n)} भाव में"
    if lang == "tr":
        return f"{n}. evde"
    if lang == "ru":
        return f"в {n}-м доме"
    if lang == "zh":
        return f"第{n}宫"
    return f"in House {n}"


def house_ordinal(lang: str, n, oblique: bool = True) -> str:
    """Bare ordinal: HI 'चौथे' / 'चौथा', CS '4.'; else str(n)."""
    n = int(n)
    if lang == "hi":
        return (HI_ORD_OBLIQUE if oblique else HI_ORD_DIRECT).get(n, str(n))
    if lang == "cs":
        return f"{n}."
    return str(n)


def house_n(lang: str, n):
    """Value for a template's {n}: HI gets the oblique ordinal ("चौथे", the
    templates read "{n} भाव में"); every other language the number."""
    return HI_ORD_OBLIQUE.get(int(n), str(n)) if lang == "hi" else int(n)


# ─── House areas (synthesis) and pet equivalents ────────────────────
HOUSE_AREA: Dict[str, Dict[int, str]] = {
    "tr": {
        1: "benlik ve ilk izlenim", 2: "kaynaklar, beden ve değer",
        3: "ses, öğrenme ve gündelik zihin", 4: "ev, aile ve iç temel",
        5: "yaratıcılık, aşk ve oyun", 6: "iş, iyi oluş ve günlük ritim",
        7: "ortaklık ve birebir ilişkiler", 8: "derinlik, yakınlık ve ortak kaynaklar",
        9: "anlam, yolculuk ve yüksek öğrenim", 10: "kariyer, toplumsal rol ve meslek",
        11: "topluluk, arkadaşlar ve gelecek", 12: "iç dünya, çözülme ve gizli kalanlar",
    },
    "ru": {
        1: "личность и первое впечатление", 2: "ресурсы, тело и ценности",
        3: "голос, учёба и повседневное мышление", 4: "дом, семья и внутренний фундамент",
        5: "творчество, романтика и игра", 6: "работа, благополучие и ежедневный ритм",
        7: "партнёрство и отношения один на один", 8: "глубина, близость и общие ресурсы",
        9: "смысл, путешествия и высшее образование", 10: "карьера, общественная роль и призвание",
        11: "сообщество, друзья и будущее", 12: "внутренняя жизнь, растворение и скрытое",
    },
    "zh": {
        1: "自我与第一印象", 2: "资源、身体与价值", 3: "表达、学习与日常思维",
        4: "家庭、亲人与内在根基", 5: "创造、恋爱与玩乐", 6: "工作、身心平衡与日常节奏",
        7: "伴侣与一对一关系", 8: "深度、亲密与共享资源", 9: "意义、远行与高等学问",
        10: "事业、公众角色与天职", 11: "社群、朋友与未来", 12: "内在生活、消融与隐藏之物",
    },
    "cs": {
        1: "já a první dojem", 2: "zdroje, tělo a hodnoty",
        3: "hlas, učení a každodenní myšlení", 4: "domov, rodina a vnitřní základ",
        5: "tvořivost, romantika a hra", 6: "práce, pohoda a denní rytmus",
        7: "partnerství a vztahy jeden na jednoho", 8: "hloubka, intimita a sdílené zdroje",
        9: "smysl, cesty a vyšší vzdělání", 10: "kariéra, veřejná role a poslání",
        11: "komunita, přátelé a budoucnost", 12: "vnitřní život, rozpouštění a skryté věci",
    },
    "hi": {
        1: "स्वयं और पहली छाप", 2: "संसाधन, शरीर और मूल्य",
        3: "अभिव्यक्ति, सीखना और रोज़मर्रा की सोच", 4: "घर, परिवार और भीतरी नींव",
        5: "रचनात्मकता, प्रेम और खेल", 6: "काम, खुशहाली और दैनिक लय",
        7: "साझेदारी और आमने-सामने के रिश्ते", 8: "गहराई, आत्मीयता और साझा संसाधन",
        9: "अर्थ, यात्राएँ और उच्च शिक्षा", 10: "करियर, सार्वजनिक भूमिका और पेशा",
        11: "समुदाय, मित्र और भविष्य", 12: "भीतरी जीवन, विलय और जो छिपा है",
    },
}

PET_HOUSE_AREA: Dict[str, Dict[int, str]] = {
    "tr": {
        1: "benlik ve bu hayvanın ilk görünüşü", 2: "fiziksel konfor, beden ve değer verdikleri",
        3: "iletişim, merak ve günlük rutinler", 4: "ev, aile ve içteki yuva",
        5: "oyun, sevgi ve yaratıcı ifade", 6: "günlük bakım, iyi oluş ve rutin",
        7: "en yakın yoldaş ve birebir bağlar", 8: "derinlik, içgüdüler ve ortak kaynaklar",
        9: "keşif, anlam ve daha geniş deneyimler", 10: "evdeki rolü ve dış dünyadaki varlığı",
        11: "hane halkı, sürü bağları ve gelecek", 12: "iç dünya, rüyalar ve gizli kalanlar",
    },
    "ru": {
        1: "личность и то, каким этот зверь кажется с первого взгляда",
        2: "физический комфорт, тело и то, что ему дорого",
        3: "общение, любопытство и ежедневные привычки", 4: "дом, семья и внутреннее логово",
        5: "игра, ласка и творческое самовыражение", 6: "ежедневный уход, благополучие и режим",
        7: "главный спутник и близкие связи", 8: "глубина, инстинкты и общие ресурсы",
        9: "исследование, смысл и новый опыт", 10: "роль в доме и присутствие во внешнем мире",
        11: "домочадцы, стая и то, что впереди", 12: "внутренняя жизнь, сны и скрытое",
    },
    "zh": {
        1: "自我与它给人的第一印象", 2: "身体舒适、身体与它珍视的东西", 3: "沟通、好奇心与日常作息",
        4: "家、家人与内心的小窝", 5: "玩耍、亲昵与创造性的表达", 6: "日常照料、安适与规律",
        7: "最亲密的伙伴与一对一的联结", 8: "深度、本能与共享资源", 9: "探索、意义与更广阔的经历",
        10: "在家中的角色与在外界的存在感", 11: "家庭成员、群体联结与未来", 12: "内在生活、梦境与隐藏之物",
    },
    "cs": {
        1: "osobnost a to, jak toto zvíře působí na první pohled",
        2: "tělesné pohodlí, tělo a to, čeho si cení",
        3: "komunikace, zvědavost a každodenní zvyky", 4: "domov, rodina a vlastní pelíšek",
        5: "hra, mazlení a tvořivé vyjádření", 6: "každodenní péče, pohoda a režim",
        7: "nejbližší společník a blízká pouta", 8: "hloubka, instinkty a sdílené zdroje",
        9: "objevování, smysl a nové zážitky", 10: "role v domácnosti a přítomnost ve vnějším světě",
        11: "celá domácnost, pouto ke skupině a to, co přijde", 12: "vnitřní život, sny a skryté věci",
    },
    "hi": {
        1: "व्यक्तित्व और यह कि पहली नज़र में यह जानवर कैसा लगता है",
        2: "शारीरिक आराम, शरीर और वह जो इसे प्रिय है",
        3: "संवाद, जिज्ञासा और रोज़ की आदतें", 4: "घर, परिवार और भीतर का अपना कोना",
        5: "खेल, दुलार और रचनात्मक अभिव्यक्ति", 6: "रोज़ की देखभाल, खुशहाली और दिनचर्या",
        7: "सबसे करीबी साथी और गहरे रिश्ते", 8: "गहराई, सहज प्रवृत्तियाँ और साझा संसाधन",
        9: "खोजबीन, अर्थ और नए अनुभव", 10: "घर में भूमिका और बाहरी दुनिया में मौजूदगी",
        11: "घर के सदस्य, झुंड का अपनापन और आने वाला समय", 12: "भीतरी जीवन, सपने और जो छिपा है",
    },
}


# ─── Planet voices ───────────────────────────────────────────────────
# `expressed` is a predicate whose subject is the planet:
#   TR "Bu yerleşimde {planet} {expressed}."   RU "Здесь {planet} {expressed}."
#   ZH "在这里，{planet}{expressed}。"
PLANET_VOICES: Dict[str, Dict[str, Dict[str, str]]] = {
    "tr": {
        "Sun": {"domain": "öz benlik", "metaphor": "kim olduğunun merkezindeki ateş",
                "question": "Özümde ben kimim?", "expressed": "olmadan edemediğin şeyde parlar"},
        "Moon": {"domain": "iç dünya", "metaphor": "kalbinin gizli hava durumu",
                 "question": "Kendimi güvende hissetmek için sessizce neye ihtiyaç duyuyorum?",
                 "expressed": "gündelik yüzünün altındaki ritimlerde dolaşır"},
        "Mercury": {"domain": "düşünce ve ses", "metaphor": "zihninin habercisi",
                    "question": "Nasıl düşünür, öğrenir ve bunu sözcüklere dökerim?",
                    "expressed": "sohbetlerinde, okuduklarında ve yazdıklarında yaşar"},
        "Venus": {"domain": "sevgi ve değer", "metaphor": "güzel ve değerli bulduğun şeylerin çekimi",
                  "question": "Neyi severim, nasıl severim?",
                  "expressed": "zevkinde, ilişkilerinde ve estetiğinde kendini gösterir"},
        "Mars": {"domain": "dürtü ve eylem", "metaphor": "seni sabah yataktan kaldıran ateş",
                 "question": "İstediğim şey için nerede savaşmaya hazırım?",
                 "expressed": "cesaretinde, öfkende, arzunda ve emeğinde hareket eder"},
        "Jupiter": {"domain": "büyüme ve anlam", "metaphor": "uzandığın geniş ufuk",
                    "question": "Hayatım nerede genişlemek istiyor?",
                    "expressed": "inançların, yolculukların, öğretmenlerin ve aldığın risklerle açılır"},
        "Saturn": {"domain": "yapı ve sorumluluk", "metaphor": "inşa ettiğin şeyin mimarı",
                   "question": "Neye bağlanmak ve neyde ustalaşmak için buradayım?",
                   "expressed": "disiplininde, sınırlarında ve uzun soluklu yolunda yaşar"},
        "Uranus": {"domain": "uyanış ve sarsıntı", "metaphor": "eski kalıpları kıran şimşek",
                   "question": "Gerçek benliğim nerede evcilleşmeyi reddediyor?",
                   "expressed": "ani içgörülerinde, isyanlarında ve kendini yeniden icat edişlerinde görünür"},
        "Neptune": {"domain": "çözülme ve rüya", "metaphor": "ruhu, sisi ve özlemi taşıyan okyanus",
                    "question": "Gerçek olanı bulmak için nerede çözülürüm?",
                    "expressed": "sanatında, duanda, romantizminde ve kaçışlarında nefes alır"},
        "Pluto": {"domain": "dönüşüm ve güç", "metaphor": "yeniden doğuşunun yeraltı nehri",
                  "question": "Doğru olanın yaşaması için neyi bırakmalıyım?",
                  "expressed": "takıntılarında, gölge çalışmanda ve yeniden doğuşlarında yanar"},
        "North Node": {"domain": "ruhun yönü", "metaphor": "dönüşümünün pusula iğnesi",
                       "question": "Hangi gelişimi yaşamak için bu dünyaya geldim?",
                       "expressed": "önce yabancı gelir, sonra tartışmasız biçimde ev gibi hissettirir"},
        "South Node": {"domain": "atalardan gelen miras", "metaphor": "zaten nasıl yapılacağını bildiğin şey",
                       "question": "Artık neye fazla yaslanmayı bırakmalıyım?",
                       "expressed": "kolay gelir ama fazla kullanıldığında seni sessizce tüketir"},
        "Chiron": {"domain": "kutsal yara", "metaphor": "kırılıp şifaya açıldığın yer",
                   "question": "Hangi acım başkaları için bir armağana dönüşüyor?",
                   "expressed": "kendi iyileşmiş yerlerinden verdiğin yardımda görünür"},
        "Ascendant": {"domain": "ilk görünüm", "metaphor": "yabancıların önce içinden geçtiği kapın",
                      "question": "İnsanlar benimle tanışmadan önce neyle karşılaşıyor?",
                      "expressed": "bedeninde, tarzında ve ilk yaydığın enerjide yaşar"},
        "Midheaven": {"domain": "toplumsal çağrı", "metaphor": "görünür hayatının öğle güneşi",
                      "question": "Ne olarak görülmeye çağrılıyorum?",
                      "expressed": "kariyerinde, itibarında ve toplumdaki rolünde görünür"},
    },
    "ru": {
        "Sun": {"domain": "сущностное «я»", "metaphor": "центральный огонь того, кто ты есть",
                "question": "Кто я в самой своей сути?", "expressed": "сияет в том, кем ты не можешь не быть"},
        "Moon": {"domain": "внутренняя жизнь", "metaphor": "тайная погода твоего сердца",
                 "question": "Что мне тихо нужно, чтобы чувствовать себя в безопасности?",
                 "expressed": "движется в ритмах, скрытых под твоим повседневным лицом"},
        "Mercury": {"domain": "мысль и голос", "metaphor": "гонец твоего ума",
                    "question": "Как я думаю, учусь и облекаю это в слова?",
                    "expressed": "живёт в твоих разговорах, чтении и письме"},
        "Venus": {"domain": "любовь и ценности", "metaphor": "притяжение того, что ты считаешь красивым и достойным",
                  "question": "Что я люблю и как я люблю?",
                  "expressed": "проявляется в твоём вкусе, отношениях и эстетике"},
        "Mars": {"domain": "воля и действие", "metaphor": "огонь, который поднимает тебя с постели",
                 "question": "Где мне стоит бороться за то, чего я хочу?",
                 "expressed": "движется через твою смелость, гнев, желание и усилие"},
        "Jupiter": {"domain": "рост и смысл", "metaphor": "широкий горизонт, к которому ты тянешься",
                    "question": "Где моя жизнь хочет расшириться?",
                    "expressed": "раскрывается через твои убеждения, путешествия, учителей и риски"},
        "Saturn": {"domain": "структура и ответственность", "metaphor": "архитектор того, что ты строишь",
                   "question": "Чему мне предстоит посвятить себя и в чём стать мастером?",
                   "expressed": "живёт в твоей дисциплине, твоих границах и долгом пути"},
        "Uranus": {"domain": "пробуждение и перемены", "metaphor": "молния, разбивающая старые формы",
                   "question": "Где моё подлинное «я» отказывается быть прирученным?",
                   "expressed": "проявляется во внезапных озарениях, бунтах и переизобретении себя"},
        "Neptune": {"domain": "растворение и мечта", "metaphor": "океан, несущий дух, туман и тоску",
                    "question": "Где я растворяюсь, чтобы найти настоящее?",
                    "expressed": "дышит в твоём искусстве, молитве, романтике и бегстве от реальности"},
        "Pluto": {"domain": "трансформация и сила", "metaphor": "подземная река твоего пересоздания",
                  "question": "Что мне нужно отпустить, чтобы истинное могло жить?",
                  "expressed": "горит в твоих одержимостях, работе с тенью и перерождениях"},
        "North Node": {"domain": "направление души", "metaphor": "стрелка компаса твоего становления",
                       "question": "Какой рост мне предназначено воплотить?",
                       "expressed": "поначалу кажется непривычным, а затем — безошибочно родным"},
        "South Node": {"domain": "наследие предков", "metaphor": "то, что ты уже умеешь",
                       "question": "На что мне пора перестать слишком опираться?",
                       "expressed": "даётся легко, но незаметно истощает, если на него слишком полагаться"},
        "Chiron": {"domain": "священная рана", "metaphor": "место, где надлом стал началом исцеления",
                   "question": "Какая моя боль становится даром для других?",
                   "expressed": "проявляется в помощи, которую ты даёшь из своих исцелённых мест"},
        "Ascendant": {"domain": "первое впечатление", "metaphor": "дверь, через которую незнакомцы входят к тебе первыми",
                      "question": "С чем люди встречаются прежде, чем встретить меня?",
                      "expressed": "живёт в твоём теле, стиле и первом впечатлении, которое ты производишь"},
        "Midheaven": {"domain": "публичное призвание", "metaphor": "полдень твоей видимой жизни",
                      "question": "Кем меня зовут стать в глазах мира?",
                      "expressed": "проявляется в карьере, репутации и общественной роли"},
    },
    "zh": {
        "Sun": {"domain": "本质自我", "metaphor": "你存在核心的那团火",
                "question": "在最核心处，我是谁？", "expressed": "在你无法不成为的样子中闪耀"},
        "Moon": {"domain": "内在生活", "metaphor": "你内心私密的天气",
                 "question": "我静静地需要什么，才能感到安全？", "expressed": "在你日常面孔之下的节奏里流动"},
        "Mercury": {"domain": "思想与表达", "metaphor": "你心智的信使",
                    "question": "我如何思考、学习，又如何把它说出来？", "expressed": "活在你的交谈、阅读和写作里"},
        "Venus": {"domain": "爱与价值", "metaphor": "那些你觉得美好而珍贵之物的吸引力",
                  "question": "我爱什么，又如何去爱？", "expressed": "体现在你的品味、关系和审美之中"},
        "Mars": {"domain": "驱动力与行动", "metaphor": "让你每天早上起床的那团火",
                 "question": "为了想要的东西，我愿意在哪里奋战？", "expressed": "贯穿你的勇气、愤怒、欲望与努力"},
        "Jupiter": {"domain": "成长与意义", "metaphor": "你伸手探向的辽阔地平线",
                    "question": "我的生命想在哪里扩展？", "expressed": "通过你的信念、旅行、老师和冒险而展开"},
        "Saturn": {"domain": "结构与责任", "metaphor": "你正在建造之物的建筑师",
                   "question": "我来到这里，要承诺并精通什么？", "expressed": "活在你的自律、界限和长远的轨迹里"},
        "Uranus": {"domain": "觉醒与颠覆", "metaphor": "击碎旧容器的闪电",
                   "question": "我真实的自我在哪里拒绝被驯服？", "expressed": "出现在你突然的洞见、反叛与自我重塑之中"},
        "Neptune": {"domain": "消融与梦想", "metaphor": "承载灵性、迷雾与渴望的海洋",
                    "question": "我在哪里消融，以找到真实？", "expressed": "在你的艺术、祈祷、浪漫与逃离中呼吸"},
        "Pluto": {"domain": "转化与力量", "metaphor": "你重塑自我的冥界之河",
                  "question": "为了让真实活下去，我必须放下什么？", "expressed": "燃烧在你的执念、阴影功课与重生之中"},
        "North Node": {"domain": "灵魂方向", "metaphor": "你成长之路的罗盘指针",
                       "question": "我此生要活出怎样的成长？", "expressed": "起初感觉陌生，后来却分明像回到了家"},
        "South Node": {"domain": "祖先的遗产", "metaphor": "你早已驾轻就熟的东西",
                       "question": "我该停止过度依赖什么？", "expressed": "来得容易，但过度使用时会悄悄消耗你"},
        "Chiron": {"domain": "神圣的伤口", "metaphor": "你被撕开、走向疗愈的地方",
                   "question": "我的哪份伤痛会成为给他人的礼物？", "expressed": "体现在你从自己已疗愈之处给予他人的帮助中"},
        "Ascendant": {"domain": "第一印象", "metaphor": "陌生人最先走进的那扇你的门",
                      "question": "人们在认识我之前，先遇见的是什么？", "expressed": "活在你的身体、风格和给人的最初感觉里"},
        "Midheaven": {"domain": "公众使命", "metaphor": "你可见人生的正午",
                      "question": "我被召唤以什么样的身份被看见？", "expressed": "体现在你的事业、声誉和公众角色之中"},
    },
    # CS frame: "Zde {planet} {expressed}." — `expressed` starts with a finite
    # verb (no reflexive "se": it would have to move before the subject).
    "cs": {
        "Sun": {"domain": "vnitřní podstata", "metaphor": "oheň v samém středu toho, kým jsi",
                "question": "Kdo jsem ve své podstatě?", "expressed": "září v tom, čím nemůžeš nebýt"},
        "Moon": {"domain": "vnitřní život", "metaphor": "tajné počasí tvého srdce",
                 "question": "Co tiše potřebuji k pocitu bezpečí?",
                 "expressed": "plyne v rytmech pod tvou každodenní tváří"},
        "Mercury": {"domain": "myšlení a hlas", "metaphor": "posel tvé mysli",
                    "question": "Jak přemýšlím, jak se učím a jak to vkládám do slov?",
                    "expressed": "žije v tvých rozhovorech, čtení a psaní"},
        "Venus": {"domain": "láska a hodnoty", "metaphor": "přitažlivost toho, co považuješ za krásné a cenné",
                  "question": "Co miluji a jak miluji?",
                  "expressed": "zaznívá v tvém vkusu, ve vztazích a ve smyslu pro krásu"},
        "Mars": {"domain": "hnací síla a čin", "metaphor": "oheň, který tě ráno zvedá z postele",
                 "question": "Kde stojí za to bojovat za to, co chci?",
                 "expressed": "proudí tvou odvahou, hněvem, touhou i úsilím"},
        "Jupiter": {"domain": "růst a smysl", "metaphor": "široký obzor, ke kterému se natahuješ",
                    "question": "Kde se můj život chce rozšířit?",
                    "expressed": "rozkvétá v tvých přesvědčeních, cestách, učitelích a odvážných krocích"},
        "Saturn": {"domain": "struktura a odpovědnost", "metaphor": "architekt toho, co stavíš",
                   "question": "Čemu se tu mám zavázat a v čem dosáhnout mistrovství?",
                   "expressed": "žije v tvé disciplíně, tvých hranicích a dlouhé cestě"},
        "Uranus": {"domain": "probuzení a převrat", "metaphor": "blesk, který rozbíjí staré formy",
                   "question": "Kde moje pravé já odmítá nechat se zkrotit?",
                   "expressed": "vystupuje v náhlých vhledech, vzpourách a v tom, jak se znovu vynalézáš"},
        "Neptune": {"domain": "rozpouštění a sen", "metaphor": "oceán, který nese ducha, mlhu a touhu",
                    "question": "Kde se rozpouštím, aby se ukázalo to skutečné?",
                    "expressed": "dýchá v tvém umění, modlitbě, romantice i únicích"},
        "Pluto": {"domain": "proměna a síla", "metaphor": "podzemní řeka tvého znovuzrození",
                  "question": "Co musím pustit, aby mohlo žít to pravdivé?",
                  "expressed": "hoří v tvých posedlostech, práci se stínem a znovuzrozeních"},
        "North Node": {"domain": "směr duše", "metaphor": "střelka kompasu tvého růstu",
                       "question": "Jaký růst mám v tomto životě naplnit?",
                       "expressed": "zprvu působí nezvykle a pak neomylně jako domov"},
        "South Node": {"domain": "dědictví předků", "metaphor": "to, co už umíš",
                       "question": "O co se už nemusím tolik opírat?",
                       "expressed": "jde snadno, ale když na něj spoléháš příliš, potichu tě vyčerpává"},
        "Chiron": {"domain": "posvátná rána", "metaphor": "místo, kde se zlom stal začátkem zacelení",
                   "question": "Která moje bolest se stává darem pro druhé?",
                   "expressed": "žije v pomoci, kterou nabízíš ze svých zacelených míst"},
        "Ascendant": {"domain": "první dojem", "metaphor": "dveře, kterými k tobě cizí lidé vcházejí jako první",
                      "question": "S čím se lidé setkají dřív než se mnou?",
                      "expressed": "žije v tvém těle, stylu a v první energii, kterou vyzařuješ"},
        "Midheaven": {"domain": "veřejné poslání", "metaphor": "poledne tvého viditelného života",
                      "question": "Co ve mně má svět vidět?",
                      "expressed": "se projevuje v tvé kariéře, pověsti a roli ve společnosti"},
    },
    # HI frame: "यहाँ {planet} {expressed}।" — every planet/point name is
    # masculine in Hindi, so `expressed` ends in a masculine verb.
    "hi": {
        "Sun": {"domain": "मूल स्वरूप", "metaphor": "आपके अस्तित्व के केंद्र की अग्नि",
                "question": "अपने मूल में मैं कौन हूँ?",
                "expressed": "आपके उस सच्चे रूप में चमकता है जिसे छिपाया नहीं जा सकता"},
        "Moon": {"domain": "भीतरी जीवन", "metaphor": "आपके दिल का निजी मौसम",
                 "question": "सुरक्षित महसूस करने के लिए मुझे चुपचाप किस चीज़ की ज़रूरत है?",
                 "expressed": "आपके रोज़ के चेहरे के नीचे की लय में बहता है"},
        "Mercury": {"domain": "विचार और वाणी", "metaphor": "आपके मन का संदेशवाहक",
                    "question": "मेरी सोच, मेरी सीख और मेरे शब्द किस तरह बनते हैं?",
                    "expressed": "आपकी बातचीत, पढ़ने और लिखने में बसता है"},
        "Venus": {"domain": "प्रेम और मूल्य", "metaphor": "उन चीज़ों का आकर्षण जो आपको सुंदर और क़ीमती लगती हैं",
                  "question": "मुझे क्या प्यारा है, और मेरा प्यार कैसा है?",
                  "expressed": "आपकी रुचि, रिश्तों और सौंदर्य-बोध में दिखता है"},
        "Mars": {"domain": "ऊर्जा और कर्म", "metaphor": "वह आग जो आपको सुबह बिस्तर से उठाती है",
                 "question": "अपनी चाहत के लिए मेरा संघर्ष कहाँ सार्थक है?",
                 "expressed": "आपके साहस, गुस्से, इच्छा और मेहनत में चलता है"},
        "Jupiter": {"domain": "विकास और अर्थ", "metaphor": "वह खुला क्षितिज जिसकी ओर आपका मन बढ़ता है",
                    "question": "मेरा जीवन कहाँ फैलना चाहता है?",
                    "expressed": "आपके विश्वासों, यात्राओं, शिक्षकों और जोखिमों के ज़रिए खुलता है"},
        "Saturn": {"domain": "संरचना और ज़िम्मेदारी", "metaphor": "आपके हर निर्माण का वास्तुकार",
                   "question": "मुझे किस चीज़ के प्रति समर्पित होना है और किसमें महारत पानी है?",
                   "expressed": "आपके अनुशासन, आपकी सीमाओं और लंबे सफ़र में बसता है"},
        "Uranus": {"domain": "जागृति और उथल-पुथल", "metaphor": "पुराने साँचों को तोड़ने वाली बिजली",
                   "question": "मेरा असली रूप कहाँ बँधने से इनकार करता है?",
                   "expressed": "अचानक मिली अंतर्दृष्टियों, विद्रोहों और ख़ुद को नए सिरे से गढ़ने में दिखता है"},
        "Neptune": {"domain": "विलय और स्वप्न", "metaphor": "आत्मा, धुँध और तड़प को साथ लिए बहता सागर",
                    "question": "सच्चाई तक पहुँचने के लिए मुझे कहाँ घुल जाना होता है?",
                    "expressed": "आपकी कला, प्रार्थना, रूमानियत और पलायन में साँस लेता है"},
        "Pluto": {"domain": "रूपांतरण और शक्ति", "metaphor": "आपके बार-बार नए होने की भूमिगत नदी",
                  "question": "सच को जीने देने के लिए मुझे क्या छोड़ना होगा?",
                  "expressed": "आपके जुनून, अपनी छाया से सामना करने और नए सिरे से उभरने में जलता है"},
        "North Node": {"domain": "आत्मा की दिशा", "metaphor": "आपके विकास की कंपास-सुई",
                       "question": "इस जीवन में मुझे कौन-सा विकास जीना है?",
                       "expressed": "पहले अनजाना लगता है और फिर बिना शक घर जैसा लगने लगता है"},
        "South Node": {"domain": "पुरखों से मिली विरासत", "metaphor": "वह जो आपको पहले से आता है",
                       "question": "अब मुझे किस चीज़ पर ज़रूरत से ज़्यादा टिकना छोड़ देना चाहिए?",
                       "expressed": "आसानी से आता है, पर उस पर ज़रूरत से ज़्यादा भरोसा हो तो चुपचाप थका देता है"},
        "Chiron": {"domain": "पवित्र घाव", "metaphor": "वह जगह जहाँ टूटन से भरने की शुरुआत हुई",
                   "question": "मेरा कौन-सा दर्द दूसरों के लिए उपहार बन रहा है?",
                   "expressed": "उस सहारे में दिखता है जो आपके भरे हुए घावों से दूसरों तक पहुँचता है"},
        "Ascendant": {"domain": "पहली छाप", "metaphor": "आपका वह दरवाज़ा जिससे अजनबी सबसे पहले गुज़रते हैं",
                      "question": "मुझसे मिलने से पहले लोग किससे मिलते हैं?",
                      "expressed": "आपके शरीर, अंदाज़ और आपकी पहली ऊर्जा में बसता है"},
        "Midheaven": {"domain": "सार्वजनिक बुलावा", "metaphor": "आपके दिखाई देने वाले जीवन की दोपहर",
                      "question": "दुनिया के सामने मुझे किस रूप में आने के लिए बुलाया जा रहा है?",
                      "expressed": "आपके करियर, प्रतिष्ठा और समाज में भूमिका में दिखता है"},
    },
}

# ─── Sentence templates ──────────────────────────────────────────────
T: Dict[str, Dict[str, str]] = {
    "tr": {
        "dash": " — ",
        "domicile_label": "{planet}, {sign_in} kendi evinde",
        "domicile_note": "{planet}, {sign} burcunu yönetir. Buradaki enerji tam gücündedir; doğal biçimde ifade bulur ve kendi odasındaymış gibi rahattır.",
        "exalt_label": "{planet}, {sign_in} yücelişte",
        "exalt_note": "{planet} enerjisi burada güçlenir ve incelir — bazen kendi burcunda olduğundan bile daha yoğun.",
        "fall_label": "{planet}, {sign_in} düşüşte",
        "fall_note": "{planet} enerjisi {sign_in} dirençle karşılaşır. Bu bir zayıflık değil; kendiliğinden gelmeyeni bilinçle geliştirmeye bir davet.",
        "detr_label": "{planet}, {sign_in}: kendi burcunun karşısında",
        "detr_note": "{planet} kendi evinin tam karşısında durur. Burada ifade daha çok çaba ister; ustalık verilmez, kazanılır.",
        "stellium_sign": "{sign_in} yığılma (stellium): {planets} — bu burç haritanın en baskın teması.",
        "stellium_house": "{n}. evde yığılma (stellium): {planets} — {area} alanı alışılmadık bir ağırlık taşıyor.",
        "partile": "Tam açı: {p1} {aspect} {p2} (orb {orb}°) — bu açı o kadar kesin ki haritaya hâkim oluyor.",
        "reception_details": "{p1} {s1_in} ({p2} yönetiminde) + {p2} {s2_in} ({p1} yönetiminde)",
        "reception_prefix": "Karşılıklı kabul (resepsiyon): ",
        "reception_note": "Karşılıklı kabul (resepsiyon): her gezegen diğerinin evinde oturuyor. Aralarında açı olmasa bile birbirine bağlıymış gibi davranır ve haritanın iki ucundan birbirlerini desteklerler.",
        "detr_fall_label": "{planet}, {sign_in}: kendi burcunun ve yüceliş burcunun karşısında",
        "detr_fall_note": "{planet} burada hem kendi evinin hem de yüceliş burcunun tam karşısında. Alışılmış çalışma biçimi hazır gelmez: bilinçli pratikle gelişir ve bu yolla öğrenilen çoğu zaman alışılmadık derecede özgündür.",
        "ruler": "Yükselenin {asc_in}; {asc} burcunun geleneksel yöneticisi {ruler}, yani haritanın dümeninde {ruler} var. Seninki {sign_in}{house_part}: {image}. Bu {ruler} hakkında ne okursan iki kez oku; geri kalan her şeyi o renklendiriyor.",
        "ruler_house": ", {n}. evde ({area})",
        "list_sep": ", ",
        "sign_fallback_title": "{planet}, {sign_in}",
        "sign_fallback_text": "{planet} burada {sign} burcunun niteliklerine bürünür.",
        "house_fallback_title": "{n}. Evde {planet}",
        "house_fallback_text": "{planet}, {area} alanı üzerinden ifade bulur. Tam resmi görmek için bunu burç yerleşimiyle birlikte oku.",
        "aspect_generic": "{p1} ({d1}) ile {p2} ({d2}) arasında {texture}. {p1} “{q1}” diye sorarken {p2} buna {d2} diliyle cevap verir — ve tersi. İki sesi aynı nefeste oku; açı, aralarındaki sohbettir.",
    },
    "ru": {
        "dash": " — ",
        "domicile_label": "{planet} {sign_in} — в своей обители",
        "domicile_note": "{planet} управляет знаком {sign}. Здесь энергия планеты в полной силе: она выражается естественно и чувствует себя как дома.",
        "exalt_label": "{planet} {sign_in} — в экзальтации",
        "exalt_note": "Энергия планеты {planet} здесь усиливается и становится тоньше — порой даже ярче, чем в собственном знаке.",
        "fall_label": "{planet} {sign_in} — в падении",
        "fall_note": "Энергия планеты {planet} {sign_in} встречает сопротивление. Это не слабость, а приглашение сознательно развивать то, что не даётся само.",
        "detr_label": "{planet} {sign_in} — напротив своей обители",
        "detr_note": "{planet} стоит напротив своей обители. Здесь выражение требует больше усилий: мастерство не даётся даром, а заслуживается.",
        "stellium_sign": "Стеллиум {sign_in}: {planets} — этот знак звучит в карте громче всего.",
        "stellium_house": "Стеллиум в {n}-м доме: {planets} — сфера «{area}» несёт особый вес.",
        "partile": "Точный аспект: {p1} — {aspect} — {p2} (орбис {orb}°). Он настолько точен, что доминирует в карте.",
        "reception_details": "{p1} {s1_in} (управитель — {p2}) + {p2} {s2_in} (управитель — {p1})",
        "reception_prefix": "Взаимная рецепция: ",
        "reception_note": "Взаимная рецепция: каждая планета стоит в знаке другой. Они ведут себя так, будто связаны, и поддерживают друг друга даже без аспекта.",
        "detr_fall_label": "{planet} {sign_in} — напротив своей обители и экзальтации",
        "detr_fall_note": "{planet} стоит здесь напротив и своей обители, и своей экзальтации. Привычный способ действовать не даётся готовым: он вырабатывается сознательной практикой, и то, чему учишься так, часто получается необычайно самобытным.",
        "ruler": "Твой Асцендент {asc_in}, а традиционный управитель этого знака — {ruler}: руль твоей карты у этой планеты. У тебя она стоит {sign_in}{house_part}: {image}. Всё, что читаешь об этом положении, стоит прочитать дважды, потому что оно окрашивает остальное.",
        "ruler_house": ", в {n}-м доме («{area}»)",
        "list_sep": ", ",
        "sign_fallback_title": "{planet} {sign_in}",
        "sign_fallback_text": "{planet} {sign_in} принимает качества этого знака.",
        "house_fallback_title": "{planet} в {n}-м доме",
        "house_fallback_text": "{planet} проявляется через сферу «{area}». Читай это вместе с положением в знаке, чтобы увидеть полную картину.",
        "aspect_generic": "{p1} ({d1}) и {p2} ({d2}): {texture}. Там, где {p1} спрашивает «{q1}», {p2} отвечает на языке темы «{d2}» — и наоборот. Читай эти два голоса на одном дыхании: аспект — это разговор между ними.",
    },
    "zh": {
        "dash": "——",
        "domicile_label": "{planet}落{sign}，入庙",
        "domicile_note": "{planet}是{sign}的守护星。这里的能量处于全盛状态，表达自然，就像待在自己的房间里一样自在。",
        "exalt_label": "{planet}落{sign}，入旺",
        "exalt_note": "{planet}的能量在这里被放大并得到提炼——有时甚至比在它守护的星座里更强烈。",
        "fall_label": "{planet}落{sign}，入弱",
        "fall_note": "{planet}的能量在{sign}遇到阻力。这不是软弱，而是邀请你有意识地培养那些并非天生就会的东西。",
        "detr_label": "{planet}落{sign}，位于守护星座的对面",
        "detr_note": "{planet}位于其守护星座的对面。在这里表达需要更多努力；精通是挣来的，而非与生俱来。",
        "stellium_sign": "{sign}星群：{planets}——这个星座是整张星盘最响亮的主题。",
        "stellium_house": "第{n}宫星群：{planets}——{area}这一生活领域格外重要。",
        "partile": "精确相位：{p1}{aspect}{p2}（容许度 {orb}°）——这个相位如此紧密，主导了整张星盘。",
        "reception_details": "{p1}落{s1}（由{p2}守护）+ {p2}落{s2}（由{p1}守护）",
        "reception_prefix": "互容：",
        "reception_note": "互容：两颗行星各自落在对方守护的星座里。即使没有相位，它们也像彼此相连一样，在星盘中互相支持。",
        "detr_fall_label": "{planet}落{sign}，位于守护与入旺星座的对面",
        "detr_fall_note": "{planet}在这里既位于其守护星座的对面，也位于其入旺星座的对面。它惯常的运作方式不是现成的：要靠有意识的练习来培养，而这样学来的东西往往格外独特。",
        "ruler": "你的上升点在{asc}，{asc}的传统守护星是{ruler}，所以{ruler}握着你星盘的方向盘。你的{ruler}落在{sign}{house_part}：{image}。关于这颗{ruler}的内容值得读两遍，因为它为其余的一切着色。",
        "ruler_house": "，第{n}宫（{area}）",
        "list_sep": "、",
        "sign_fallback_title": "{planet}落{sign}",
        "sign_fallback_text": "{planet}在这里带上了{sign}的特质。",
        "house_fallback_title": "{planet}落第{n}宫",
        "house_fallback_text": "{planet}通过{area}的领域来表达。请结合星座一起阅读，看到完整的画面。",
        "aspect_generic": "你的{p1}（{d1}）与{p2}（{d2}）之间：{texture}。当{p1}问“{q1}”时，{p2}用{d2}的方式回答——反之亦然。把这两个声音放在一起读；相位就是它们之间的对话。",
    },
    # CS: planets/signs stay nominative or go through sign_in(); house numbers
    # sit in "{n}. dům" (nominative) or "{n}. domu" (genitive), so v/ve never varies.
    "cs": {
        "dash": " — ",
        "domicile_label": "{planet} {sign_in} — ve svém domovském znamení",
        "domicile_note": "Tomuto znamení ({sign}) vládne {planet}. Energie je tu v plné síle: projevuje se přirozeně a cítí se jako doma.",
        "exalt_label": "{planet} {sign_in} — v exaltaci",
        "exalt_note": "Tady energie, kterou nese {planet}, sílí a zjemňuje se — někdy je dokonce výraznější než ve vlastním znamení.",
        "fall_label": "{planet} {sign_in} — v pádu",
        "fall_note": "{planet} {sign_in} naráží na odpor. Není to slabost, ale pozvání vědomě rozvíjet to, co nepřichází samo.",
        "detr_label": "{planet} {sign_in} — naproti svému domovskému znamení",
        "detr_note": "{planet} tu stojí naproti svému domovskému znamení. Projev tu žádá víc úsilí: mistrovství tu není dar, získává se prací.",
        "stellium_sign": "Stellium {sign_in}: {planets} — toto znamení zní v horoskopu nejhlasitěji.",
        "stellium_house": "{n}. dům hostí stellium: {planets} — oblast „{area}“ tu má neobvyklou váhu.",
        "partile": "Přesný aspekt: {p1} — {aspect} — {p2} (orbis {orb}°). Je tak těsný, že v horoskopu dominuje.",
        "reception_details": "{p1} {s1_in} (vládce: {p2}) + {p2} {s2_in} (vládce: {p1})",
        "reception_prefix": "Vzájemná recepce: ",
        "reception_note": "Vzájemná recepce: každá z planet stojí ve znamení té druhé. Chovají se, jako by byly propojené, a podporují se napříč horoskopem i bez aspektu.",
        "detr_fall_label": "{planet} {sign_in} — naproti domovskému znamení i znamení exaltace",
        "detr_fall_note": "{planet} tu stojí naproti svému domovskému znamení i znamení své exaltace. Obvyklý způsob fungování nepřichází hotový: rozvíjí se vědomou praxí a to, co vzniká takovou cestou, bývá nezvykle osobité.",
        "ruler": "Tvůj Ascendent je {asc_in} a tradičním vládcem tohoto znamení je {ruler} — kormidlo tvého horoskopu tedy drží tahle planeta. U tebe stojí {sign_in}{house_part}: {image}. Všechno, co si o tomto postavení přečteš, si přečti dvakrát, protože zabarvuje všechno ostatní.",
        "ruler_house": ", v oblasti {n}. domu („{area}“)",
        "list_sep": ", ",
        "sign_fallback_title": "{planet} {sign_in}",
        "sign_fallback_text": "{planet} {sign_in} přebírá vlastnosti tohoto znamení.",
        "house_fallback_title": "{planet} — {n}. dům",
        "house_fallback_text": "{planet} se projevuje skrze oblast „{area}“. Čti to spolu s postavením ve znamení — tak uvidíš celý obraz.",
        "aspect_generic": "{p1} ({d1}) a {p2} ({d2}): {texture}. Tam, kde se {p1} ptá: „{q1}“, odpovídá {p2} jazykem tématu „{d2}“ — a naopak. Čti tyhle dva hlasy jedním dechem: aspekt je rozhovor mezi nimi.",
    },
    # HI: {n} receives the oblique ordinal (house_n → "चौथे"), read "{n} भाव में".
    "hi": {
        "dash": " — ",
        "domicile_label": "{planet} {sign_in} — अपनी स्वराशि में",
        "domicile_note": "{sign} राशि का स्वामी {planet} है। यहाँ इस ग्रह की ऊर्जा पूरी ताक़त में है: वह सहज रूप से व्यक्त होती है और घर जैसा महसूस करती है।",
        "exalt_label": "{planet} {sign_in} — उच्च स्थिति में",
        "exalt_note": "{planet} की ऊर्जा यहाँ बढ़ती और निखरती है — कभी-कभी अपनी स्वराशि से भी ज़्यादा।",
        "fall_label": "{planet} {sign_in} — पतन की स्थिति में",
        "fall_note": "{sign_in} {planet} की ऊर्जा को प्रतिरोध मिलता है। यह कमज़ोरी नहीं, बल्कि उस चीज़ को सचेत रूप से विकसित करने का निमंत्रण है जो अपने आप नहीं आती।",
        "detr_label": "{planet} {sign_in} — अपनी स्वराशि के ठीक सामने",
        "detr_note": "{planet} यहाँ अपनी स्वराशि के ठीक सामने है। यहाँ अभिव्यक्ति ज़्यादा प्रयास माँगती है: महारत मुफ़्त नहीं मिलती, कमाई जाती है।",
        "stellium_sign": "{sign_in} स्टेलियम: {planets} — यह राशि इस कुंडली में सबसे ऊँची आवाज़ में बोलती है।",
        "stellium_house": "{n} भाव में स्टेलियम: {planets} — “{area}” का क्षेत्र यहाँ ख़ास वज़न रखता है।",
        "partile": "सटीक दृष्टि: {p1} — {aspect} — {p2} (ऑर्ब {orb}°)। यह इतनी सटीक है कि पूरी कुंडली पर छाई रहती है।",
        "reception_details": "{p1} {s1_in} (स्वामी: {p2}) + {p2} {s2_in} (स्वामी: {p1})",
        "reception_prefix": "परस्पर रिसेप्शन: ",
        "reception_note": "परस्पर रिसेप्शन: हर ग्रह दूसरे की राशि में बैठा है। दोनों के बीच कोई दृष्टि न हो, तब भी वे जुड़े हुए की तरह काम करते हैं और कुंडली के दो छोरों से एक-दूसरे को सहारा देते हैं।",
        "detr_fall_label": "{planet} {sign_in} — स्वराशि और उच्च राशि, दोनों के सामने",
        "detr_fall_note": "{planet} यहाँ अपनी स्वराशि और अपनी उच्च राशि, दोनों के ठीक सामने है। इसका सामान्य तरीक़ा तैयार रूप में नहीं मिलता: वह सचेत अभ्यास से विकसित होता है, और इस तरह सीखी गई बात अक्सर असाधारण रूप से मौलिक होती है।",
        "ruler": "आपका लग्न {asc_in} है, और इस राशि का पारंपरिक स्वामी {ruler} है — यानी आपकी कुंडली की पतवार इसी ग्रह के हाथ में है। आपकी कुंडली में यह {sign_in}{house_part} है: {image}। इस स्थिति के बारे में आप जो भी पढ़ें, उसे दो बार पढ़ें, क्योंकि यह बाक़ी सब कुछ रंग देती है।",
        "ruler_house": ", {n} भाव में (“{area}”)",
        "list_sep": ", ",
        "sign_fallback_title": "{sign_in} {planet}",
        "sign_fallback_text": "{sign_in} {planet} इस राशि के गुण अपना लेता है।",
        "house_fallback_title": "{n} भाव में {planet}",
        "house_fallback_text": "{planet} “{area}” के क्षेत्र के ज़रिए व्यक्त होता है। पूरी तस्वीर देखने के लिए इसे राशि की स्थिति के साथ पढ़ें।",
        "aspect_generic": "{p1} ({d1}) और {p2} ({d2}): {texture}। जहाँ {p1} पूछता है “{q1}”, वहाँ {p2} “{d2}” की भाषा में जवाब देता है — और उलटा भी। इन दोनों आवाज़ों को एक साथ पढ़ें: दृष्टि इन दोनों के बीच की बातचीत है।",
    },
}

# Aspect textures for the generic aspect fallback (natal + transit).
ASPECT_TEXTURE: Dict[str, Dict[str, str]] = {
    "tr": {
        "Conjunction": "kaynaşma var — bu enerjiler hayatında birbirinden ayrılamaz",
        "Sextile": "kolay bir kapı var — küçük bir çaba aralarında gerçek bir akış açar",
        "Square": "ikisi de yol hakkı isteyen iki ihtiyaç var — küçük, bilinçli seçimlerle güce dönüşen bir gelişim noktası",
        "Trine": "doğal bir akış var — armağan zaten verilmiş, soru onu kullanıp kullanmadığın",
        "Opposition": "bir tahterevallinin iki ucu var — denge, her iki uca da sırasını vermekten ve ikisi arasında kurduğun köprüden gelir",
        "Quincunx": "kendiliğinden hizalanmayan bir ikili var — küçük, düzenli ayarlar birlikte çalışmalarını sağlar",
        "Semisextile": "ince bir bağ var — zar zor hissedilir ama gerçektir",
        "Semisquare": "hafif ama sürekli bir dürtme var — fark etmeye değer küçük kıvılcımlar",
        "Sesquiquadrate": "yavaş biriken bir dürtme var — erken yapılan küçük ayarlar karşılığını verir",
    },
    "ru": {
        "Conjunction": "они слиты воедино — в твоей жизни эти энергии невозможно разделить",
        "Sextile": "между ними лёгкая дверь — небольшое усилие открывает настоящий поток",
        "Square": "две потребности, и каждая хочет пройти первой, — точка роста, где небольшие осознанные выборы дают силу",
        "Trine": "между ними естественный поток — дар уже дан, вопрос лишь в том, пользуешься ли ты им",
        "Opposition": "два конца одних качелей — равновесие приходит, когда каждой стороне дают её черёд, и через мост, который ты строишь между ними",
        "Quincunx": "они не выстраиваются сами собой — небольшие регулярные настройки помогают им работать вместе",
        "Semisextile": "между ними тонкая нить — едва ощутимая, но настоящая",
        "Semisquare": "между ними лёгкий постоянный толчок — маленькие искры, которые стоит замечать",
        "Sesquiquadrate": "между ними медленно нарастающий толчок — он вознаграждает раннюю подстройку",
    },
    "zh": {
        "Conjunction": "两者融为一体——在你的生活中，这些能量无法分开",
        "Sextile": "一扇容易打开的门——稍加努力，就能让它们之间真正流动起来",
        "Square": "两种需要都想先走——这是一个成长点，小小的、有意识的选择会让它变成力量",
        "Trine": "自然的流动——礼物早已给出，问题在于你是否去使用它",
        "Opposition": "像跷跷板的两端——平衡来自轮流照顾两边，也来自你在两者之间搭起的桥",
        "Quincunx": "它们不会自动对齐——小而规律的调整能让它们一起合作",
        "Semisextile": "细微的丝线——几乎感觉不到，却真实存在",
        "Semisquare": "轻微而持续的推动——值得留意的小火花",
        "Sesquiquadrate": "慢慢累积的推动——越早调整越有回报",
    },
    "cs": {
        "Conjunction": "splývají v jedno — v tvém životě se tyto energie nedají oddělit",
        "Sextile": "mezi nimi jsou lehké dveře — stačí malé úsilí a otevře se skutečné plynutí",
        "Square": "dvě potřeby, z nichž každá chce jít první — bod růstu, kde malé vědomé volby dávají sílu",
        "Trine": "mezi nimi je přirozené plynutí — dar už je daný, otázkou je jen, jestli ho využíváš",
        "Opposition": "dva konce jedné houpačky — rovnováha přichází, když každá strana dostane svůj čas, a skrze most, který mezi nimi stavíš",
        "Quincunx": "neladí spolu automaticky — pomáhají malé, pravidelné úpravy",
        "Semisextile": "mezi nimi je jemné vlákno — sotva znatelné, ale skutečné",
        "Semisquare": "mezi nimi je lehké, stálé popichování — drobné jiskry, kterých stojí za to si všímat",
        "Sesquiquadrate": "mezi nimi pomalu narůstá tlak — vyplácí se včasné doladění",
    },
    "hi": {
        "Conjunction": "दोनों एक हो जाते हैं — आपके जीवन में इन ऊर्जाओं को अलग नहीं किया जा सकता",
        "Sextile": "इनके बीच एक आसान दरवाज़ा है — थोड़ी-सी कोशिश से सच्चा प्रवाह खुल जाता है",
        "Square": "दो ज़रूरतें, और दोनों पहले जाना चाहती हैं — यह एक विकास बिंदु है, जहाँ छोटे, सचेत फ़ैसले ताक़त बन जाते हैं",
        "Trine": "इनके बीच स्वाभाविक प्रवाह है — उपहार मिल चुका है, सवाल बस उसके उपयोग का है",
        "Opposition": "एक ही झूले के दो छोर — संतुलन तब आता है जब हर पक्ष को उसकी बारी मिले, और उस पुल से, जो इन दोनों के बीच बनता है",
        "Quincunx": "ये अपने आप एक लय में नहीं आते — छोटे, नियमित समायोजन इन्हें साथ काम करने में मदद करते हैं",
        "Semisextile": "इनके बीच एक महीन धागा है — बहुत हल्का, पर असली",
        "Semisquare": "इनके बीच हल्की पर लगातार चुभन है — छोटी चिंगारियाँ, जिन पर ध्यान देना अच्छा है",
        "Sesquiquadrate": "इनके बीच धीरे-धीरे बढ़ता दबाव है — समय रहते किया गया छोटा बदलाव फल देता है",
    },
}


def t(lang: str, key: str, **kw) -> str:
    return T[lang][key].format(**kw)


def voice(lang: str, point: str):
    return PLANET_VOICES.get(lang, {}).get(point)


def house_area(lang: str, n: int, pet: bool = False):
    table = PET_HOUSE_AREA if pet else HOUSE_AREA
    return (table.get(lang) or {}).get(int(n)) if n else None


def join_planets(lang: str, planets) -> str:
    return T[lang]["list_sep"].join(planet(lang, p) for p in planets)
