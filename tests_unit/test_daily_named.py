"""
Daily card v2 (pet_daily.py): owner decision — texts never contain a name or
a name placeholder, read naturally with no name, and stay gender-neutral
about the pet in TR/RU. Plus the stateless shuffled-deck walk property.
"""
import re
from datetime import date, timedelta

import pet_daily as pd

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")


def _pool_texts():
    """(where, lang, text) for every sky / notice / phase / callback string."""
    for sign, pool in pd.SKY.items():
        for e in pool:
            for lang, t in e.items():
                yield f"sky:{sign}", lang, t
    for part, d in pd.SKY_CHANGE.items():
        for lang, t in d.items():
            yield "sky_change", lang, t
    for mood, by_sp in pd.NOTICE.items():
        for sp, pool in by_sp.items():
            for e in pool:
                for lang, t in e.items():
                    yield f"notice:{mood}:{sp}", lang, t
    for ph, pool in pd.PHASE.items():
        for e in pool:
            for lang, t in e.items():
                yield f"phase:{ph}", lang, t
    for k, e in pd.CALLBACKS.items():
        for lang, t in e.items():
            yield f"callback:{k}", lang, t


def test_no_name_placeholders_anywhere():
    """Only SKY_CHANGE carries slots, and only the two sign names."""
    for where, lang, t in _pool_texts():
        slots = set(re.findall(r"\{[^{}]*\}", t))
        allowed = {"{a}", "{b}"} if where == "sky_change" else set()
        assert slots == allowed, (where, lang, t)
    server_filled = {t for d in pd.WHY.values() for t in d.values()}   # pet word forms filled on the server
    for t in pd.all_texts():
        if t in server_filled:
            continue
        assert not re.search(r"\{(name|pet|Pet|pet_gen|Pet_gen)\w*\}", t), t
    assert not hasattr(pd, "LINES"), "the old {Pet}-based LINES pool is retired"


# RU: no pronouns, past tense or short adjectives that would agree with an
# assumed sex of the pet. Cheap markers: pronouns; past forms ending in a
# vowel + «л(а|ся|ась)»; a closed list of short adjectives.
_RU_PRONOUN = re.compile(r"(?<!\w)(он|она|его|её|ему|ей|него|неё|нему|ней)(?!\w)", re.IGNORECASE)
_RU_PAST = re.compile(r"(?<!\w)\w*[аеиоуыяё]л(а|ся|ась)?(?!\w)", re.IGNORECASE)
_RU_SHORT = re.compile(r"(?<!\w)(готова?|рада?|сыта?|довол[ье]на?|сама?|счастлива?)(?!\w)", re.IGNORECASE)
# Nouns / other words that only look like past forms.
_RU_NOT_PAST = {"стола", "угла", "пола", "сила", "мила", "тела", "дела", "пчела", "игла", "скала", "метла",
                "зла", "тепла", "светла", "ритуал", "сигнал", "материал", "плед", "стол", "угол", "пол", "дел", "тел", "ел"}
# TR has no grammatical gender; the cheap check is that no "siz" register or
# sex words slip in.
_TR_BAD = re.compile(r"(?<!\w)(siz|sizin|size|sizi|erkek|dişi)(?!\w)", re.IGNORECASE)


def test_ru_tr_pet_lines_are_gender_neutral():
    bad = []
    for where, lang, t in _pool_texts():
        if lang == "ru":
            # Sky and phase lines are about the Moon (feminine noun «Луна»), so
            # pronouns there refer to the Moon, never to the pet.
            rxs = (_RU_SHORT,) if where.startswith(("sky", "phase")) else (_RU_PRONOUN, _RU_SHORT)
            hits = [m.group(0) for rx in rxs for m in rx.finditer(t)]
            hits += [m.group(0) for m in _RU_PAST.finditer(t) if m.group(0).lower() not in _RU_NOT_PAST]
            bad += [(where, h, t) for h in hits]
        elif lang == "tr" and _TR_BAD.search(t):
            bad.append((where, _TR_BAD.search(t).group(0), t))
    assert not bad, bad


def test_ru_vy_and_zh_pronouns():
    for where, lang, t in _pool_texts():
        if lang == "ru":
            assert not re.search(r"\b(Вы|Вас|Вам|Ваш\w*)\b", t), (where, t)
        if lang == "zh":
            assert "您" not in t and "他" not in t and "她" not in t, (where, t)
        if lang == "cs":   # ty-form
            assert not re.search(r"\b(Vy|Vás|Vám|Váš|Vaše|Vaši)\b", t), (where, t)
        if lang == "hi":   # आप-form, never तुम/तू
            assert not re.search(r"(^|\s)(तुम|तू|तुम्हार\w*|तेर\w*)", t), (where, t)


def _no_repeat(slot, n, window):
    for k in range(50):
        key = f"pet{k}"
        days = [date(2026, 1, 1) + timedelta(days=i) for i in range(60)]
        idx = [pd._walk(n, slot, key, d) for d in days]
        assert all(0 <= i < n for i in idx)
        for i in range(len(idx) - window + 1):
            win = idx[i:i + window]
            assert len(set(win)) == window, (slot, key, i, win)


def test_walk_no_repeat_notice_and_action():
    for mood in pd.MOODS:
        _no_repeat("notice|" + mood, len(pd.NOTICE[mood]["cat"]), 5)
        _no_repeat("notice|" + mood, len(pd.NOTICE[mood]["dog"]), 5)
        _no_repeat("action|" + mood, len(pd.ACTIONS[mood]), 8)


def test_walk_is_deterministic_and_varies_by_pet():
    d = date(2026, 6, 1)
    assert pd._walk(8, "action|rest", "a", d) == pd._walk(8, "action|rest", "a", d)
    picks = {tuple(pd._walk(8, "action|rest", f"p{k}", d + timedelta(days=i)) for i in range(8)) for k in range(20)}
    assert len(picks) > 1      # different pets walk different decks
