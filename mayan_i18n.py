"""
TR / RU / ZH / CS / HI templates for the Galactic Signature reading (mayan_calculator).

The English builder relies on English morphology (_strip_to, _ing_form,
a/an). Translated tables store `action` as an infinitive (TR -mek/-mak,
RU infinitive, ZH bare verb) and `power` / `essence` as bare noun phrases,
so these templates only put them where no inflection is needed.

Russian headline: Dreamspell order is colour + tone + noun with gender
agreement ("Синяя Магнитная Ночь"), built by ru_headline(). Czech uses the
same gendered tone forms from mayan_names.json ("tone|tone_f|tone_n" +
seal gender), so headline() gives "Magnetická Modrá Noc", "Alikvotní Bílé
Zrcadlo"; Hindi colours already carry the gender ("नीली रात्रि").
"""
import json
import os
from typing import Dict

from locales import localized
import mayan_data as md

COLOUR = {
    "tr": {"red": "Kırmızı", "white": "Beyaz", "blue": "Mavi", "yellow": "Sarı"},
    "ru": {"red": "красный", "white": "белый", "blue": "синий", "yellow": "жёлтый"},
    "zh": {"red": "红", "white": "白", "blue": "蓝", "yellow": "黄"},
    # cs: feminine predicate ("Tvá pečeť je červená"); hi: masculine, after "का रंग … है".
    "cs": {"red": "červená", "white": "bílá", "blue": "modrá", "yellow": "žlutá"},
    "hi": {"red": "लाल", "white": "सफ़ेद", "blue": "नीला", "yellow": "पीला"},
}


COLOUR_FAMILY = {
    "en": {"Red": "Red colour family", "White": "White colour family",
           "Blue": "Blue colour family", "Yellow": "Yellow colour family"},
    "tr": {"Red": "Kırmızı renk ailesi", "White": "Beyaz renk ailesi",
           "Blue": "Mavi renk ailesi", "Yellow": "Sarı renk ailesi"},
    "ru": {"Red": "Красная цветовая семья", "White": "Белая цветовая семья",
           "Blue": "Синяя цветовая семья", "Yellow": "Жёлтая цветовая семья"},
    "zh": {"Red": "红色家族", "White": "白色家族", "Blue": "蓝色家族", "Yellow": "黄色家族"},
    "cs": {"Red": "Červená barevná rodina", "White": "Bílá barevná rodina",
           "Blue": "Modrá barevná rodina", "Yellow": "Žlutá barevná rodina"},
    "hi": {"Red": "लाल रंग-परिवार", "White": "सफ़ेद रंग-परिवार",
           "Blue": "नीला रंग-परिवार", "Yellow": "पीला रंग-परिवार"},
}


def colour_family_label(lang: str, colour: str) -> str:
    return (COLOUR_FAMILY.get(lang) or COLOUR_FAMILY["en"]).get(colour, colour)


# English oracle labels / gifts (the other languages live in T below).
ORACLE_EN = {
    "label_guide": "Guide (leading power)", "label_analog": "Analog (support)",
    "label_antipode": "Antipode (strengthening)", "label_occult": "Occult (hidden)",
    "gift_guide": ("The higher power that lights your path. Same tone, same colour — "
                   "when you are unsure, turning towards this energy makes the way clear."),
    "gift_analog": ("Your natural ally. Same tone, complementary seal — they make "
                    "what's hard for you feel easy, and reflect your strengths back to you."),
    "gift_antipode": ("The friction that polishes you. Same tone, opposite seal — "
                      "they invite you to integrate the energy you're least at home with."),
    "gift_occult": ("The treasure you carry beneath the surface. Opposite tone "
                    "AND opposite seal — your unseen power, often most visible to others."),
}


def oracle_text(lang: str) -> Dict:
    return ORACLE_EN if lang not in T else T[lang]


def tables(lang: str) -> Dict:
    return {
        "tones": localized(md.GALACTIC_TONES, "mayan_data", "GALACTIC_TONES", lang),
        "seals": localized(md.SOLAR_SEALS, "mayan_data", "SOLAR_SEALS", lang),
        "castles": localized(md.CASTLE_MEANINGS, "mayan_data", "CASTLE_MEANINGS", lang),
        "chromatic": localized(md.CHROMATIC_MEANINGS, "mayan_data", "CHROMATIC_MEANINGS", lang),
        "family": localized(md.EARTH_FAMILY_VOICES, "mayan_data", "EARTH_FAMILY_VOICES", lang),
    }


# Tone / seal display names and formats — the SAME tables the app uses
# (frontend/src/i18n/ns/mayan.js → mayan.ds, copied to locales/mayan_names.json;
# a test keeps them identical) so labels and prose always agree.
_DS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales", "mayan_names.json")
with open(_DS_PATH, encoding="utf-8") as _f:
    DS = json.load(_f)


def _seal_parts(lang: str, seal_no: int):
    colour, noun, *g = DS[lang]["seals"][seal_no - 1].split("|")
    return colour, noun, (g[0] if g else "m")


def _tone(lang: str, tone_no: int, gender: str = "m") -> str:
    forms = DS[lang]["tones"][tone_no - 1].split("|")
    return forms[{"m": 0, "f": 1, "n": 2}[gender]] if len(forms) == 3 else forms[0]


def headline(lang: str, tone: Dict, seal: Dict) -> str:
    """'Kırmızı Manyetik Ejderha' / 'Синяя Магнитная Ночь' / '磁性的红龙'."""
    colour, noun, gender = _seal_parts(lang, seal["number"])
    return (DS[lang]["headlineFmt"].replace("{tone}", _tone(lang, tone["number"], gender))
            .replace("{colour}", colour).replace("{seal}", noun))


def ru_headline(tone_name: str, seal_name: str) -> str:
    """Kept for tests: build from the RU tables by name."""
    tones = [t.split("|")[0] for t in DS["ru"]["tones"]]
    seals = [" ".join(s.split("|")[:2]) for s in DS["ru"]["seals"]]
    return headline("ru", {"number": tones.index(tone_name) + 1}, {"number": seals.index(seal_name) + 1})


def wave_name(lang: str, seal_no: int) -> str:
    # Languages whose wavespell name needs the seal in another case (Czech
    # genitive: "Vlna Žlutého Člověka") list the inflected names in waveSeals.
    if DS[lang].get("waveSeals"):
        return DS[lang]["waveFmt"].replace("{seal}", DS[lang]["waveSeals"][seal_no - 1])
    colour, noun, _ = _seal_parts(lang, seal_no)
    seal = DS[lang]["sealFmt"].replace("{colour}", colour).replace("{seal}", noun)
    return DS[lang]["waveFmt"].replace("{seal}", seal)


T = {
    "tr": {
        "intro": "Kin numaran 260 içinden {kin}: {headline}, Maya dilinde {maya}. Bu senin Galaktik İmzan — dünyaya geldiğin gün evrenin çaldığı tam nota.",
        "tone": "Galaktik Tonun {tone} — dalganın {n}. tonu; özünde {essence} taşır. {theme} Bu ton sana belirleyici tek bir soru sorar: “{question}” Bu tonu bilinçle yaşamak, {power} gücünden beslenerek {action} demektir.",
        "seal": "Güneş Mührün {seal} ({maya}). {theme} {seal} özünde {essence} taşır; senin armağanın {power} gücünden beslenerek {action}. {colour} bir mühür olarak şu aileye aitsin: {family}.",
        "family": "{family_name} üyesisin; galaktik tayfta {function} rolündesin. {chrom_theme}. Tzolkin'e {castle_name} üzerinden girersin; burası {castle_function} odasıdır. {castle_theme}",
        "wave": "Doğduğun 13 günlük pencereye yakından bakınca: {wave_name} içinde {pos}. adımdasın. Bu dalga büyüsü {wave_seal} mührünün özünü açar: {essence}. Senin buradaki yerin, bu yayın “{tone}” ifadesidir.",
        "oracle": "Kehanetin, kendi kin'inin çevresinde bir rezonans haçıdır. Rehberin (Guide) {g} (Kin {gk}) — seçimlerine yön veren yüksek güç. Destekçin (Analog) {a} (Kin {ak}) — işlerin senin için kolayca aktığı enerji. Seni güçlendiren Antipodun {b} (Kin {bk}) — seni bütünlüğe taşıyan sürtünme. Gizli armağanın (Okült) {c} (Kin {ck}) — taşıdığın bilinçdışı hazine; çoğu zaman sen fark etmeden başkaları görür.",
        "light": "Paylaşmaya geldiğin ışık bu buluşmada yaşar: {tone_essence}, {seal_essence} aracılığıyla ifade bulur. “{tone}” tonu seni {tone_action} için çağırırken {seal} mührü sana aracı verir: {seal_action}. Bu, imzanın cevaplamak için yaşadığı büyük soruya açılan sana özgü kapı.",
        "wave_theme": "{wave}: {pos}. konumdasın — {seal} mührünün özünün ({essence}) yönettiği 13 günlük bir inisiyasyon yayı.",
        "gift_antipode": "Seni parlatan sürtünme. Aynı ton, karşıt mühür — kendini en az rahat hissettiğin enerjiyi bütünleştirmen için seni harekete geçirir.",
        "gift_guide": "Yolunu aydınlatan yüksek güç. Aynı ton, aynı renk — kararsız kaldığında içgüdün bu enerjiye döndüğünde yolun netleşir.",
        "label_guide": "Rehber (yol gösteren)", "label_analog": "Analog (destek)",
        "label_antipode": "Antipod (güçlendiren)", "label_occult": "Okült (gizli)",
        "gift_analog": "Doğal müttefikin. Aynı ton, tamamlayıcı mühür — senin için zor olanı kolaylaştırır ve güçlü yanlarını sana geri yansıtır.",
        "gift_occult": "Yüzeyin altında taşıdığın hazine. Karşıt ton VE karşıt mühür — görünmeyen gücün, çoğu zaman en çok başkalarına görünür.",
        "affirmation": "Ben {headline}. Bugün {seal_essence} aracılığıyla {tone_action} istiyorum ve {tone_essence} ile {seal_action} istiyorum.",
        "morning": "Tonunun sorusuyla başla: “{question}” Telefonuna uzanmadan önce üç nefes boyunca onunla kal.",
        "midday": "{seal} mührünün özünün ({essence}) çevrende nerede canlı olduğunu fark et — sohbetlerde, havada, kendi ellerinde.",
        "evening": "Düşün: Bugün “{tone}” tonunu ifade edebildim mi? Nerede {tone_action} için yer açtım? Nerede unuttum?",
    },
    "ru": {
        "intro": "Ты — Кин {kin} из 260: {headline}, на языке майя — {maya}. Это твоя Галактическая подпись — точная нота, которая звучала в космосе в день твоего прихода.",
        "tone": "Твой Галактический тон — {tone}, {n}-й тон волны; его суть — {essence}. {theme} Этот тон задаёт тебе один главный вопрос: «{question}» Жить этим тоном осознанно — значит {action}, опираясь на качество «{power}».",
        "seal": "Твоя Солнечная печать — {seal} ({maya}). {theme} Суть этой печати — {essence}; твой дар — {action}, опираясь на качество «{power}». Цвет печати — {colour}; ты принадлежишь к семье: {family}.",
        "family": "Твой дом в Цолькине — {family_name}, и в галактическом спектре ты — {function}. {chrom_theme}. Твой вход в Цолькин — {castle_name}, палата, где главное — {castle_function}. {castle_theme}",
        "wave": "Если приблизиться к 13-дневному окну твоего рождения, ты на {pos}-м шаге — {wave_name}. Эта волна раскрывает суть печати «{wave_seal}» — {essence}, а твоё место в ней — выражение тона «{tone}» в этой дуге.",
        "oracle": "Твой оракул — крест резонанса вокруг твоего собственного кина. Ведущий — {g} (Кин {gk}): высшая сила, которая направляет твой выбор. Поддерживающий Аналог — {a} (Кин {ak}): энергия, в которой всё даётся легко. Укрепляющий Антипод — {b} (Кин {bk}): трение, которое ведёт к целостности. Скрытый Оккультный дар — {c} (Кин {ck}): бессознательное сокровище, которое ты несёшь и которое другие часто видят раньше тебя.",
        "light": "Свет, которым тебе дано делиться, живёт в этом слиянии: «{tone_essence}» и «{seal_essence}». Тон «{tone}» зовёт тебя {tone_action}, а печать «{seal}» даёт для этого средство — {seal_action}. Это твоя особая дверь к главному вопросу твоей подписи.",
        "wave_theme": "Ты на {pos}-й позиции. {wave} — это 13-дневная дуга посвящения, которую ведёт суть этой печати: {essence}.",
        "gift_guide": "Высшая сила, освещающая твой путь. Тот же тон, тот же цвет — когда сомневаешься, обратись к этой энергии, и путь станет яснее.",
        "label_guide": "Ведущий (направление)", "label_analog": "Аналог (поддержка)",
        "label_antipode": "Антипод (укрепление)", "label_occult": "Оккультный (скрытое)",
        "gift_antipode": "Трение, которое тебя шлифует. Тот же тон, противоположная печать — эта энергия подталкивает интегрировать то, в чём тебе меньше всего уютно.",
        "gift_analog": "Твой естественный союзник. Тот же тон, дополняющая печать — с этой энергией трудное становится лёгким, а твои сильные стороны отражаются обратно.",
        "gift_occult": "Сокровище, которое ты несёшь под поверхностью. Противоположный тон И противоположная печать — твоя невидимая сила, которую чаще всего видят другие.",
        "affirmation": "Я — {headline}. Сегодня я хочу {tone_action} через «{seal_essence}» и {seal_action}, опираясь на «{tone_essence}».",
        "morning": "Начни с вопроса своего тона: «{question}» Побудь с ним три вдоха, прежде чем взять телефон.",
        "midday": "Замечай, где вокруг тебя живёт суть печати «{seal}» — {essence}: в разговорах, в погоде, в твоих собственных руках.",
        "evening": "Подумай: удалось ли сегодня выразить тон «{tone}»? Где получилось {tone_action}? Где об этом забылось?",
    },
    "zh": {
        "intro": "你是260个Kin中的第{kin}个——{headline}，用玛雅语写作{maya}。这是你的银河印记：你来到世上那天，宇宙正在奏响的那个音符。",
        "tone": "你的银河调性是{tone}——波符中的第{n}个调性，承载着“{essence}”的本质。{theme}这个调性向你提出一个决定性的问题：“{question}”有意识地活出这个调性，就是以{power}之力去{action}。",
        "seal": "你的太阳图腾是{seal}（{maya}）。{theme}{seal}承载着“{essence}”的本质；你的天赋是以{power}之力去{action}。作为{colour}色图腾，你属于{family}。",
        "family": "你属于{family_name}，是银河光谱中的{function}。{chrom_theme}。你通过{castle_name}进入卓尔金历，那是关于{castle_function}的殿堂。{castle_theme}",
        "wave": "把镜头拉近到你出生的13天窗口：你位于{wave_name}的第{pos}步。这个波符展开的是{wave_seal}的本质——{essence}，而你在其中的位置，是这道弧线的{tone}表达。",
        "oracle": "你的神谕是围绕你自己的kin展开的共振十字。引导你的指引（Guide）是{g}（Kin {gk}）——引领你做出选择的更高力量。支持你的类比（Analog）是{a}（Kin {ak}）——让事情对你来说轻松流动的能量。强化你的对立（Antipode）是{b}（Kin {bk}）——带你走向完整的摩擦。隐藏的神秘礼物（Occult）是{c}（Kin {ck}）——你携带的无意识珍宝，往往别人比你先看见。",
        "light": "你来此分享的光，就活在这份交汇里：“{tone_essence}”通过“{seal_essence}”表达出来。{tone}调性召唤你去{tone_action}，{seal}图腾则给了你方式——去{seal_action}。这是你通往印记所要回答的那个更大问题的独特之门。",
        "wave_theme": "你位于{wave}的第{pos}个位置——这是一道为期13天、由{seal}的本质（{essence}）引领的启蒙之弧。",
        "gift_guide": "照亮你道路的更高力量。相同的调性、相同的颜色——犹豫时转向这股能量，道路就会变得清晰。",
        "label_guide": "指引图腾", "label_analog": "支持图腾",
        "label_antipode": "强化图腾", "label_occult": "隐藏图腾",
        "gift_antipode": "打磨你的摩擦。相同的调性、相反的图腾——推动你整合自己最不自在的那股能量。",
        "gift_analog": "你天然的盟友。相同的调性、互补的图腾——让你觉得难的事变得容易，并把你的优点映照回来。",
        "gift_occult": "你藏在表面之下的珍宝。相反的调性与相反的图腾——你看不见的力量，往往最先被别人看见。",
        "affirmation": "我是{headline}。今天我通过“{seal_essence}”去{tone_action}，并带着“{tone_essence}”去{seal_action}。",
        "morning": "从你调性的问题开始：“{question}”在伸手拿手机之前，和它待上三次呼吸。",
        "midday": "留意{seal}的本质（{essence}）在你周围哪里鲜活——在对话里、在天气里、在你自己的双手中。",
        "evening": "反思：今天我表达出{tone}调性了吗？我在哪里做到了{tone_action}？又在哪里忘记了？",
    },
    # Czech: tone / seal names are nominative labels ("Magnetický", "Modrá Noc"); essence /
    # power are nominative nouns (after "je", or inside „…“); action is an infinitive (only
    # after "znamená", "chci", "je" or a dash/colon). Gender-neutral towards the user.
    "cs": {
        "intro": "Jsi Kin {kin} ze 260: {headline}, v mayském jazyce {maya}. To je tvůj Galaktický podpis — přesná nota, která zněla vesmírem v den tvého příchodu.",
        "tone": "Tvůj Galaktický tón je {tone} — {n}. tón vlny; jeho podstatou je {essence}. {theme} Tento tón ti klade jednu zásadní otázku: „{question}“ Žít tento tón vědomě znamená {action}, s oporou v kvalitě „{power}“.",
        "seal": "Tvá Sluneční pečeť je {seal} ({maya}). {theme} Podstatou této pečeti je {essence}; tvým darem je {action}, s oporou v kvalitě „{power}“. Tvá pečeť je {colour}, a proto patříš do této rodiny: {family}.",
        "family": "Tvým domovem v Tzolkinu je {family_name} a v galaktickém spektru jsi {function}. {chrom_theme}. Do Tzolkinu vstupuješ přes {castle_name} — komnatu, jejímž tématem je {castle_function}. {castle_theme}",
        "wave": "Při bližším pohledu na 13denní okno tvého narození jsi na {pos}. kroku — {wave_name}. Tato vlna rozvíjí podstatu pečeti „{wave_seal}“ — {essence} — a tvé místo v ní je výrazem tónu „{tone}“ v tomto oblouku.",
        "oracle": "Tvé orákulum je kříž rezonance kolem tvého vlastního kinu. Tvým Průvodcem je {g} (Kin {gk}) — vyšší síla, která vede tvé volby. Podporujícím Analogem je {a} (Kin {ak}) — energie, ve které ti všechno jde snadno. Posilujícím Antipodem je {b} (Kin {bk}) — tření, které tě vede k celistvosti. Skrytým Okultním darem je {c} (Kin {ck}) — nevědomý poklad, který neseš a který druzí často vidí dřív než ty.",
        "light": "Světlo, které tu máš sdílet, žije v tomto spojení: „{tone_essence}“ a „{seal_essence}“. Tón „{tone}“ tě vyzývá: {tone_action}; pečeť „{seal}“ ti k tomu dává prostředek — {seal_action}. To jsou tvé vlastní dveře k velké otázce, na kterou tvůj podpis odpovídá.",
        "wave_theme": "{wave}: jsi na {pos}. pozici — v 13denním oblouku zasvěcení, který vede podstata pečeti „{seal}“ ({essence}).",
        "gift_guide": "Vyšší síla, která ti osvětluje cestu. Stejný tón, stejná barva — když váháš, obrať se k této energii a cesta se vyjasní.",
        "label_guide": "Průvodce (vedoucí síla)", "label_analog": "Analog (podpora)",
        "label_antipode": "Antipod (posílení)", "label_occult": "Okultní (skryté)",
        "gift_antipode": "Tření, které tě brousí. Stejný tón, opačná pečeť — tato energie tě vybízí začlenit to, v čem se cítíš nejméně doma.",
        "gift_analog": "Tvůj přirozený spojenec. Stejný tón, doplňující pečeť — s touto energií se těžké stává lehkým a tvé silné stránky se ti zrcadlí zpět.",
        "gift_occult": "Poklad, který neseš pod povrchem. Opačný tón i opačná pečeť — tvá neviditelná síla, kterou nejčastěji vidí druzí.",
        "affirmation": "Jsem {headline}. Dnes chci {tone_action} skrze kvalitu „{seal_essence}“ a {seal_action} s oporou v kvalitě „{tone_essence}“.",
        "morning": "Začni otázkou svého tónu: „{question}“ Pobuď s ní tři nádechy, než sáhneš po telefonu.",
        "midday": "Všímej si, kde kolem tebe žije podstata pečeti „{seal}“ — {essence}: v rozhovorech, v počasí, ve tvých vlastních rukou.",
        "evening": "Zamysli se: podařilo se mi dnes vyjádřit tón „{tone}“? Kde se mi podařilo {tone_action}? Kde se na to zapomnělo?",
    },
    # Hindi: names sit before a postposition or inside “…”; essence / power are nouns;
    # action is a "-ना" infinitive at the end of a clause (after a dash). Polite "आप",
    # gender-neutral phrasing (no करते/करती हैं about the user).
    "hi": {
        "intro": "आप 260 में से किन {kin} हैं: {headline}, माया भाषा में {maya}। यह आपका गैलेक्टिक हस्ताक्षर है — वह सटीक सुर, जो आपके आने के दिन ब्रह्मांड में गूँज रहा था।",
        "tone": "आपका गैलेक्टिक स्वर “{tone}” है — तरंग का स्वर क्रमांक {n}; इसका सार है {essence}। {theme} यह स्वर आपसे एक निर्णायक प्रश्न पूछता है: “{question}” इस स्वर को सचेत होकर जीने का अर्थ है — “{power}” के सहारे {action}।",
        "seal": "आपकी सौर मुद्रा {seal} ({maya}) है। {theme} इस मुद्रा का सार है {essence}; आपका उपहार है — “{power}” के सहारे {action}। आपकी मुद्रा का रंग {colour} है, इसलिए आप इस परिवार से हैं: {family}।",
        "family": "आप {family_name} के सदस्य हैं, और गैलेक्टिक स्पेक्ट्रम में आपकी भूमिका है: {function}। {chrom_theme}। त्ज़ोल्किन में आपका प्रवेश-द्वार है {castle_name} — वह कक्ष, जिसका विषय है {castle_function}। {castle_theme}",
        "wave": "अपने जन्म के 13 दिनों के चक्र को पास से देखें, तो आप “{wave_name}” में क़दम {pos} पर हैं। यह तरंग “{wave_seal}” मुद्रा का सार खोलती है — {essence}, और इसमें आपका स्थान इस चाप में “{tone}” स्वर की अभिव्यक्ति है।",
        "oracle": "आपकी दैववाणी आपके अपने किन के चारों ओर अनुनाद का एक क्रॉस है। आपका गाइड है {g} (किन {gk}) — वह उच्च शक्ति, जो आपके चुनावों को दिशा देती है। सहारा देने वाला एनालॉग है {a} (किन {ak}) — वह ऊर्जा, जिसमें आपके लिए सब कुछ सहजता से बहता है। मज़बूती देने वाला एंटीपोड है {b} (किन {bk}) — वह घर्षण, जो आपको संपूर्णता की ओर ले जाता है। छिपा हुआ ऑकल्ट उपहार है {c} (किन {ck}) — वह अचेतन ख़ज़ाना, जो आपके भीतर है और जिसे अक्सर दूसरे आपसे पहले देख लेते हैं।",
        "light": "जिस प्रकाश को बाँटना आपके हिस्से आया है, वह इस मिलन में बसता है: “{tone_essence}” और “{seal_essence}”। “{tone}” स्वर आपको पुकारता है — {tone_action}; “{seal}” मुद्रा इसके लिए माध्यम देती है — {seal_action}। यह उस बड़े प्रश्न तक पहुँचने का आपका अपना द्वार है, जिसका उत्तर आपका गैलेक्टिक हस्ताक्षर आपके जीवन के ज़रिए देता है।",
        "wave_theme": "{wave}: आप स्थान {pos} पर हैं — यह 13 दिनों का चक्र है, दीक्षा का एक चाप, जिसकी अगुवाई “{seal}” मुद्रा का सार ({essence}) करता है।",
        "gift_guide": "वह उच्च शक्ति, जो आपकी राह रोशन करती है। वही स्वर, वही रंग — जब मन दुविधा में हो, इस ऊर्जा की ओर मुड़ें, राह साफ़ हो जाएगी।",
        "label_guide": "गाइड (मार्गदर्शक शक्ति)", "label_analog": "एनालॉग (सहारा)",
        "label_antipode": "एंटीपोड (मज़बूती)", "label_occult": "ऑकल्ट (छिपा हुआ)",
        "gift_antipode": "वह घर्षण, जो आपको निखारता है। वही स्वर, विपरीत मुद्रा — यह ऊर्जा आपको उस हिस्से को अपनाने के लिए प्रेरित करती है, जो आपके लिए सबसे कम जाना-पहचाना है।",
        "gift_analog": "आपका स्वाभाविक साथी। वही स्वर, पूरक मुद्रा — इस ऊर्जा के साथ भारी लगने वाली बात हल्की हो जाती है, और आपकी ताक़तें आपको लौटकर दिखती हैं।",
        "gift_occult": "सतह के नीचे छिपा आपका ख़ज़ाना। विपरीत स्वर और विपरीत मुद्रा — आपकी अनदेखी शक्ति, जो अक्सर दूसरों को सबसे साफ़ दिखती है।",
        "affirmation": "मैं {headline} हूँ। आज मेरा इरादा है — “{seal_essence}” के सहारे {tone_action}, और “{tone_essence}” के साथ {seal_action}।",
        "morning": "अपने स्वर के प्रश्न से दिन शुरू करें: “{question}” फ़ोन उठाने से पहले तीन साँसों तक उसके साथ ठहरें।",
        "midday": "ग़ौर करें कि “{seal}” मुद्रा का सार — {essence} — आपके आस-पास कहाँ झलकता है: बातचीत में, मौसम में, आपके अपने हाथों में।",
        "evening": "सोचें: क्या आज “{tone}” स्वर मुझसे व्यक्त हो पाया? कहाँ {tone_action} संभव हुआ? कहाँ यह छूट गया?",
    },
}
