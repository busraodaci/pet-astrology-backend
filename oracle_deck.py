"""
Oracle Deck — pure-Python card-pull mechanism on top of the Mayan Tzolkin.

The deck is the 260 Tzolkin Kins. Each kin is a card, with rich semantic data
already provided by mayan_calculator. We add:

  • deterministic seeding so a draw is reproducible for a (question, anchor,
    day) tuple — the same question on the same day always returns the same
    card (no "draw until you like it" gaming);
  • spread engines (single, three-card, compass) that pull N cards using
    distinct sub-seeds so the cards within a spread don't collide;
  • compact "card text" suitable for short UI display;
  • "deep_reading" toggle that reuses the existing narrative builder.

Zero AI, zero network. ~0.001s per draw.
"""

from __future__ import annotations

import hashlib
import random
from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from mayan_calculator import (
    galactic_signature,
    kin_to_signature,
)
from i18n import current_lang
from locales import localized
import oracle_i18n as oi

DECK_SIZE = 260


# ─── Seeding ─────────────────────────────────────────────────────────

def _today_utc_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _make_seed(question: str, anchor: Optional[int], day: str, salt: str = "") -> int:
    """SHA-256 → int. We use stable hashing because Python's built-in hash() is
    randomised across processes and would break determinism."""
    raw = f"{question.strip().lower()}|{anchor or 0}|{day}|{salt}"
    digest = hashlib.sha256(raw.encode("utf-8")).digest()
    return int.from_bytes(digest, "big")


def _draw_kins(seed: int, count: int) -> List[int]:
    """Deterministic pull of `count` distinct kins from the 260-card deck."""
    if count > DECK_SIZE:
        raise ValueError("Cannot draw more cards than the deck size.")
    rng = random.Random(seed)
    pool = list(range(1, DECK_SIZE + 1))
    rng.shuffle(pool)
    return pool[:count]


# ─── Position-aware reading templates ───────────────────────────────
#
# Each position in a spread reframes the same kin through a different lens.
# Tense + voice + invitation differ. Pure templates — no AI.
#
# The 'lens' phrase is interpolated into the medium reading as the angle
# from which the card speaks. Tense ('past','present','future','presence')
# tilts the verbs.

POSITION_LENSES: Dict[str, Dict[str, str]] = {
    # three_card spread
    "past": {
        "lens":  "what is being released",
        "tense": "past",
        "voice": "The {tone_name} {seal_name} watched over what you are now leaving behind.",
        "verb_phase": "has done its work",
        "invitation": "Honour what it gave you. Release without grief.",
    },
    "present": {
        "lens":  "where the energy lives now",
        "tense": "present",
        "voice": "The {tone_name} {seal_name} is alive in you today.",
        "verb_phase": "is moving through you now",
        "invitation": "Sit with the question this card is asking right now.",
    },
    "future": {
        "lens":  "what is approaching",
        "tense": "future",
        "voice": "The {tone_name} {seal_name} is the gift moving toward you.",
        "verb_phase": "is on its way",
        "invitation": "Prepare to meet it with curiosity, not control.",
    },
    # compass spread
    "east": {
        "lens":  "what is being born",
        "tense": "presence",
        "voice": "From the East — the chamber of beginnings — the {tone_name} {seal_name} announces itself.",
        "verb_phase": "is the spark being lit",
        "invitation": "Begin before the shape is known.",
    },
    "north": {
        "lens":  "what is being learned",
        "tense": "presence",
        "voice": "From the North — the chamber of clarity — the {tone_name} {seal_name} brings its lesson.",
        "verb_phase": "is the teaching forming around you",
        "invitation": "Slow down enough to receive what wants to be known.",
    },
    "west": {
        "lens":  "what is being burned away",
        "tense": "presence",
        "voice": "From the West — the chamber of inner alchemy — the {tone_name} {seal_name} stands at the threshold.",
        "verb_phase": "is the fire that purifies",
        "invitation": "Let what is ending, end. The form returns to its source.",
    },
    "south": {
        "lens":  "what is being given",
        "tense": "presence",
        "voice": "From the South — the chamber of offering — the {tone_name} {seal_name} is the fruit you are now bearing.",
        "verb_phase": "is what you are being asked to give",
        "invitation": "Share the gift before you finish needing it for yourself.",
    },
    # 5-card deep reading
    "centre": {
        "lens":  "the heart of the question",
        "tense": "presence",
        "voice": "At the centre of the spread, the {tone_name} {seal_name} holds the heart of what you asked.",
        "verb_phase": "is the still axis around which the others turn",
        "invitation": "Return to this card if any of the others stir you. It is the question's own answer to itself.",
    },
    # mirror spread
    "self": {
        "lens":  "the energy you bring",
        "tense": "presence",
        "voice": "The {tone_name} {seal_name} is the frequency you are emitting.",
        "verb_phase": "is what you are sending into the field",
        "invitation": "Notice the part of you that is loudest right now — that is what others meet first.",
    },
    "other": {
        "lens":  "the energy meeting you",
        "tense": "presence",
        "voice": "The {tone_name} {seal_name} is what is showing up across from you.",
        "verb_phase": "is what is meeting your gaze",
        "invitation": "Listen for what they are saying without saying it.",
    },
    "bond": {
        "lens":  "the field between you",
        "tense": "presence",
        "voice": "Between the two of you, the {tone_name} {seal_name} forms the third presence.",
        "verb_phase": "is the energy you are weaving together",
        "invitation": "Tend the field. Both of you are responsible for what it becomes.",
    },
    # single card / generic
    "card": {
        "lens":  "the answer the cards offer",
        "tense": "presence",
        "voice": "The {tone_name} {seal_name} is the card the deck offered for this moment.",
        "verb_phase": "is the energy speaking now",
        "invitation": "Sit with what arrives. The deck answers what is asked.",
    },
}


def _lenses(lang: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """POSITION_LENSES in the request language (English for 'en')."""
    lang = lang or current_lang()
    return localized(POSITION_LENSES, "oracle_deck", "POSITION_LENSES", lang)


def _lens_meta(position: str, lang: Optional[str] = None) -> Dict[str, str]:
    lenses = _lenses(lang)
    return lenses.get(position, lenses["card"])


# ─── Card builder ────────────────────────────────────────────────────

def _short_reading(sig: Dict, position: str = "card") -> str:
    """A 2-sentence card-face headline. Lens-aware."""
    lang = current_lang()
    if lang != "en":
        return oi.short_reading(lang, sig, _lens_meta(position, lang)["lens"])
    tone = sig["tone"]
    seal = sig["solar_seal"]
    lens_meta = POSITION_LENSES.get(position, POSITION_LENSES["card"])
    lens = lens_meta["lens"]
    return (
        f"{tone['name']} {seal['name']} arrives as {lens} — "
        f"{seal['essence']} expressed through {tone['essence']}."
    )


def _medium_reading(sig: Dict, position: str = "card") -> str:
    """A 4-5 sentence reading that adapts to the spread position.
    Position rewrites the tense and lens; the seal+tone supply the substance.
    """
    lang = current_lang()
    if lang != "en":
        return oi.medium_reading(lang, sig, _lens_meta(position, lang))
    tone = sig["tone"]
    seal = sig["solar_seal"]
    lens_meta = POSITION_LENSES.get(position, POSITION_LENSES["card"])
    voice = lens_meta["voice"].format(
        tone_name=tone["name"], seal_name=seal["name"],
    )
    verb = lens_meta["verb_phase"]

    # Build 4 sentences combining the lens, the seal essence, the tone question, and the invitation
    sentences = [
        voice,
        f"It carries the essence of {seal['essence']}. {seal['theme']}",
        f"In its {tone['name'].lower()} expression, this card {verb}, asking: "
        f"“{tone['question']}”",
        lens_meta["invitation"],
    ]
    return " ".join(sentences)


def _card(kin: int, position: str, position_meaning: str, deep: bool) -> Dict:
    """Format a drawn kin into a card payload.

    Note: an oracle card is *the kin itself*, not a person born on a date.
    So we use kin_to_signature() (kin-driven) and then attach narrative
    layers directly when `deep` is requested.
    """
    base = kin_to_signature(kin)
    seal = base["solar_seal"]
    tone = base["tone"]
    card = {
        "position": position,
        "position_meaning": position_meaning,
        "position_lens": _lens_meta(position)["lens"],
        "kin": kin,
        "headline": base["headline"],
        "maya_form": base["maya_form"],
        "tone": tone,
        "solar_seal": seal,
        "chromatic_family": base["chromatic_family"],
        "earth_family": base["earth_family"],
        "core_question": tone["question"],
        "short_reading":  _short_reading(base, position),
        "medium_reading": _medium_reading(base, position),
        "colour": seal["colour"],
    }

    if deep:
        # Reuse the full narrative the natal page already builds.
        # We synthesise a fake birth date that resolves to this kin so the
        # narrative builder works without being rewritten — the date is
        # never shown to the user.
        # Easier: just attach the layers directly without a date.
        from mayan_calculator import (
            oracle_for, wave_spell_of, build_narrative,
            CASTLE_MEANINGS, CHROMATIC_MEANINGS, EARTH_FAMILY_VOICES,
        )
        sig_local = dict(base)
        sig_local["castle"] = ((kin - 1) // 52) + 1
        sig_local["castle_name"] = (
            ["Red Eastern", "White Northern", "Blue Western",
             "Yellow Southern", "Green Central"][sig_local["castle"] - 1]
        )
        sig_local["chromatic_meaning"] = CHROMATIC_MEANINGS.get(
            sig_local["chromatic_family"], {}
        )
        sig_local["earth_family_voice"] = EARTH_FAMILY_VOICES.get(
            sig_local["earth_family"], ""
        )
        oracle = oracle_for(kin)
        wave = wave_spell_of(kin)
        narrative = build_narrative(sig_local, oracle, wave)
        card["wave_spell"] = wave
        card["oracle"] = oracle
        card["narrative"] = narrative

    return card


# ─── Spreads ─────────────────────────────────────────────────────────

SPREADS = {
    "single": {
        "label": "Quick Card",
        "positions": [{"key": "card", "meaning": "The card for this question"}],
    },
    "three_card": {
        "label": "Past · Present · Future",
        "positions": [
            {"key": "past",    "meaning": "What you are moving from"},
            {"key": "present", "meaning": "Where you stand now"},
            {"key": "future",  "meaning": "What is emerging"},
        ],
    },
    "deep": {
        # 5-card "Five Directions" reading: heart-of-question + 4 directions.
        "label": "Deep Reading",
        "positions": [
            {"key": "centre", "meaning": "The heart of the question"},
            {"key": "east",   "meaning": "What is being born"},
            {"key": "north",  "meaning": "What is being learned"},
            {"key": "west",   "meaning": "What is being released"},
            {"key": "south",  "meaning": "What is being given"},
        ],
    },
    "compass": {
        "label": "Four Directions",
        "positions": [
            {"key": "east",  "meaning": "Initiation — what is being born"},
            {"key": "north", "meaning": "Refinement — what is being learned"},
            {"key": "west",  "meaning": "Transformation — what is being released"},
            {"key": "south", "meaning": "Offering — what is being given"},
        ],
    },
    "mirror": {
        "label": "Mirror — Self · Other · Bond",
        "positions": [
            {"key": "self",  "meaning": "The energy you are bringing"},
            {"key": "other", "meaning": "The energy meeting you"},
            {"key": "bond",  "meaning": "The field between you"},
        ],
    },
}


def _spreads(lang: Optional[str] = None) -> Dict:
    """SPREADS with labels / position meanings in the request language.
    Position `key`s stay English: they are identifiers."""
    lang = lang or current_lang()
    return localized(SPREADS, "oracle_deck", "SPREADS", lang)


def list_spreads() -> List[Dict]:
    return [{"id": k, **v} for k, v in _spreads().items()]


def draw(
    question: str,
    spread: str = "single",
    anchor_kin: Optional[int] = None,
    deep: bool = True,
    when: Optional[date] = None,
    mode: str = "stateless",
) -> Dict:
    """
    Draw a spread.

    Modes:
      • 'stateless'  — seed = hash(question, anchor, day). Reproducible for the
                       day. Used for "Ask the Oracle" and "Daily Card" so users
                       can't spam-draw within the same day. (Default.)
      • 'random'     — seed from os.urandom for a true single-shot pull. Used
                       when the caller wants every draw to be fresh (e.g. when
                       writing to the reading journal and treating each pull
                       as a separate moment).

    Args:
        question:      The question being asked. May be "" for general daily draws.
        spread:        'single' | 'three_card' | 'compass' | 'mirror'.
        anchor_kin:    Optional natal kin of the asker. Personalises the seed.
        deep:          If True, attach full narrative + oracle + wave to each card.
        when:          Override the day used in seeding (default: today UTC).
        mode:          'stateless' (default, deterministic) or 'random' (true random).
    """
    if spread not in SPREADS:
        raise ValueError(f"Unknown spread: {spread}")

    day_iso = (when or datetime.now(timezone.utc).date()).isoformat()
    lang = current_lang()
    spec = _spreads(lang)[spread]
    n = len(spec["positions"])

    if mode == "random":
        import os
        seed = int.from_bytes(os.urandom(16), "big")
    else:
        seed = _make_seed(question or "(unspoken)", anchor_kin, day_iso)

    kins = _draw_kins(seed, n)

    cards = [
        _card(kin, pos["key"], pos["meaning"], deep=deep)
        for kin, pos in zip(kins, spec["positions"])
    ]

    if lang != "en":
        guidance_text = oi.T[lang]["guidance_random" if mode == "random" else "guidance_stateless"]
    else:
        guidance_text = (
            "Each pull is a fresh moment — the cards came alive just for you, just now."
            if mode == "random"
            else "These cards are stable for today. Re-asking the same question "
                 "tomorrow will draw fresh cards. Sit with what arrives — the "
                 "deck answers what is asked, not always what is wanted."
        )

    return {
        "spread": spread,
        "spread_label": spec["label"],
        "question": question,
        "anchor_kin": anchor_kin,
        "drawn_for_day": day_iso,
        "mode": mode,
        "cards": cards,
        "guidance": guidance_text,
    }


# ─── Daily Card helper ───────────────────────────────────────────────

def daily_card(user_id: str, anchor_kin: Optional[int] = None, deep: bool = True) -> Dict:
    """
    The card of the day for a specific user — stable for the calendar day.
    Each user gets a different daily card; tomorrow brings a new one.
    """
    day_iso = datetime.now(timezone.utc).date().isoformat()
    seed = _make_seed("(daily)", anchor_kin, day_iso, salt=user_id or "anon")
    kin = _draw_kins(seed, 1)[0]
    lang = current_lang()
    meaning = oi.T[lang]["daily_meaning"] if lang != "en" else "Today's energy"
    card = _card(kin, "card", meaning, deep=deep)
    return {
        "drawn_for_day": day_iso,
        "kin": kin,
        "card": card,
    }
