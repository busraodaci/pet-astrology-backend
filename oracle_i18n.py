"""
TR / RU / ZH sentence templates for the Oracle deck (oracle_deck.py).

The English card text is glued from pieces ("{tone} {seal} arrives as {lens}
— {essence} expressed through {tone essence}"), which only works with English
grammar. Each language gets its own templates instead, and every slot is
placed where it needs no inflection:

    TR  lens / essence fragments are bare noun phrases → "olarak",
        "özünde …", "ifadesinde … var" need no suffix on them.
    RU  the card is referred to as «энергия» (feminine) so agreement never
        depends on the seal's gender; seal + tone names sit inside «…».
    ZH  no inflection needed.

The translated tables themselves (POSITION_LENSES, SPREADS) live in
locales/<lang>/oracle_deck.*.json and are overlaid with locales.localized().
English stays in oracle_deck.py; this module is only used when
current_lang() != "en".
"""

from typing import Dict

T: Dict[str, Dict[str, str]] = {
    "tr": {
        "short": "{headline} sana {lens} olarak geliyor: özünde {seal_essence}, ifadesinde {tone_essence} var.",
        "essence": "Özünde {seal_essence} taşır. {seal_theme}",
        "tone_line": "“{tone}” tonda bu kart {verb}. Sana şunu soruyor: “{question}”",
        "sep": " ",
        "guidance_random": "Her çekiliş yeni bir an — kartlar tam şimdi, yalnızca senin için canlandı.",
        "guidance_stateless": (
            "Bu kartlar bugün için sabit. Aynı soruyu yarın yeniden sorarsan yeni kartlar "
            "çekilir. Gelenle bir süre kal — deste her zaman isteneni değil, sorulanı yanıtlar."
        ),
        "daily_meaning": "Bugünün enerjisi",
        "daily_short": "Bugünün kartı {headline}: özünde {seal_essence}; tonunda {tone_essence}. Gün boyunca yanında taşıyabileceğin soru: “{question}”",
    },
    "ru": {
        "short": "Энергия «{headline}» приходит к тебе как {lens}: её суть — {seal_essence}, а проявляется она через качество «{tone_essence}».",
        "essence": "В ней живёт суть «{seal_essence}». {seal_theme}",
        "tone_line": "В тоне «{tone}» эта карта {verb}. Она спрашивает: «{question}»",
        "sep": " ",
        "guidance_random": "Каждый расклад — новое мгновение: карты ожили именно для тебя и именно сейчас.",
        "guidance_stateless": (
            "На сегодня эти карты неизменны. Если задать тот же вопрос завтра, выпадут новые "
            "карты. Побудь с тем, что пришло: колода отвечает на то, о чём спрашивают, "
            "а не всегда на то, чего хочется."
        ),
        "daily_meaning": "Энергия дня",
        "daily_short": "Карта дня — {headline}: в основе «{seal_essence}», в тоне «{tone_essence}». Вопрос, который можно пронести через день: «{question}»",
    },
    "zh": {
        "short": "{headline}以“{lens}”的身份来到你面前——它的本质是{seal_essence}，并通过{tone_essence}表达出来。",
        "essence": "它承载着“{seal_essence}”的本质。{seal_theme}",
        "tone_line": "在{tone}调性的表达中，这张牌{verb}，并向你发问：“{question}”",
        "sep": "",
        "guidance_random": "每一次抽牌都是全新的时刻——这些牌就在此刻、只为你而苏醒。",
        "guidance_stateless": (
            "这些牌今天保持不变。明天再问同一个问题，会抽到新的牌。"
            "与到来的讯息静静相处——牌组回应的是你所问的，而不总是你想要的。"
        ),
        "daily_meaning": "今日能量",
        "daily_short": "今天的牌是{headline}：本质是“{seal_essence}”，调性是“{tone_essence}”。今天可以带着这个问题：“{question}”",
    },
}


# The home "Today's energy" line: one or two sentences in the current voice
# (no "the deck answers" persona); the long card fields stay for older builds.
DAILY_SHORT_EN = ("Today's card is {headline}: at its heart, {seal_essence}; in its tone, {tone_essence}. "
                  "A question to carry through the day: “{question}”")


def daily_short(lang: str, sig: Dict) -> str:
    tone, seal = sig["tone"], sig["solar_seal"]
    tpl = T[lang]["daily_short"] if lang in T else DAILY_SHORT_EN
    return tpl.format(headline=sig["headline"], seal_essence=_clean(seal["essence"]),
                      tone_essence=_clean(tone["essence"]), question=_clean(tone["question"]))


def voice(lang: str, template: str, headline: str, tone_name: str, seal_name: str) -> str:
    """Fill a translated POSITION_LENSES.voice.

    The translations write the card as "{tone_name} {seal_name}" (TR/RU) or
    "{tone_name}{seal_name}" (ZH). Put the language's real headline there
    instead: in Russian the Dreamspell order is colour + tone + noun with
    gender agreement ("Синяя Магнитная Ночь"), which plain concatenation of
    tone and seal names would get wrong.
    """
    for slot in ("{tone_name} {seal_name}", "{tone_name}{seal_name}"):
        template = template.replace(slot, "{headline}")
    return template.format(headline=headline, tone_name=tone_name, seal_name=seal_name)


def _clean(s: str) -> str:
    return (s or "").strip()


def short_reading(lang: str, sig: Dict, lens: str) -> str:
    tone, seal = sig["tone"], sig["solar_seal"]
    return T[lang]["short"].format(
        headline=sig["headline"], lens=lens,
        seal_essence=_clean(seal["essence"]), tone_essence=_clean(tone["essence"]),
    )


def medium_reading(lang: str, sig: Dict, lens_meta: Dict) -> str:
    t = T[lang]
    tone, seal = sig["tone"], sig["solar_seal"]
    verb = _clean(lens_meta["verb_phase"])
    if lang == "ru" and verb.startswith("—"):
        # Nominal predicate ("— искра, которая …") right after "эта карта".
        verb = "— " + verb.lstrip("— ").strip()
    sentences = [
        voice(lang, lens_meta["voice"], sig["headline"], tone["name"], seal["name"]),
        t["essence"].format(seal_essence=_clean(seal["essence"]), seal_theme=_clean(seal["theme"])),
        t["tone_line"].format(tone=tone["name"], verb=verb, question=_clean(tone["question"])),
        lens_meta["invitation"],
    ]
    return t["sep"].join(sentences)
