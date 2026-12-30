"""
Pet Lens — adapts the human-centric astrological interpretation copy so it
reads naturally for an animal subject.

We don't rewrite the 144×144 sign/house entries. Instead we apply targeted
substitutions to the synthesis line and chart-headline text so concepts
that don't map cleanly to animals (career, marriage, vocation, etc.) read
as the animal-life equivalent (territory, bond, role-in-the-home).

Pure-Python; deterministic; no AI.
"""

import re
from typing import Dict, List, Optional


# ─── Vocabulary swaps ───────────────────────────────────────────────
# Tuples of (regex_pattern, replacement). Patterns are case-insensitive
# at the leading-character level so capitalisation is preserved by hand
# in the replacement.
#
# Order matters — apply longer / more-specific phrases first so we don't
# munge them with shorter patterns afterwards.

# Human concept → animal-life equivalent
PET_VOCAB = [
    # Career / vocation cluster
    (r"\bcareer and public role\b",        "role in the home and public presence"),
    (r"\bcareer, public role and vocation\b", "role in the home, presence in the world"),
    (r"\bcareer\b",                        "role in the home"),
    (r"\bvocation\b",                      "purpose"),
    (r"\bprofession(s|al)?\b",             "purpose"),
    (r"\bjob\b",                           "daily role"),
    (r"\bworkplace\b",                     "home environment"),

    # Relationship / marriage cluster — translate to bond / companionship
    (r"\bmarriage\b",                      "primary bond"),
    (r"\bromance\b",                       "affection"),
    (r"\bromantic partner(s)?\b",          "primary companion"),
    (r"\bpartnership\b",                   "primary bond"),
    (r"\bone-to-one others?\b",            "primary companion"),
    (r"\bdating\b",                        "social bonding"),

    # Money / resources cluster — translate to physical comfort
    (r"\bmoney\b",                         "physical comfort"),
    (r"\bfinances?\b",                     "physical comfort"),
    (r"\bincome\b",                        "daily provisions"),
    (r"\bwealth\b",                        "abundance of comfort"),

    # Daily-mind cluster — animals communicate, not write
    (r"\bvoice, learning and the daily mind\b",
        "communication, curiosity and the daily routines"),
    (r"\bspeech\b",                        "vocalisation"),
    (r"\bwriting\b",                       "expression"),
    (r"\bcorrespondence\b",                "interaction with the household"),

    # Higher-mind cluster — pets don't go to college; soften
    (r"\bhigher learning\b",               "exploration"),
    (r"\beducation\b",                     "learning through experience"),

    # Children — animals have no children of their own
    (r"\bchildren\b",                      "playful bonds"),

    # Friend network → pack / household
    (r"\bcommunity, friends and the future\b",
        "the household, pack-bonds and what's coming"),

    # Pronouns — soften "you" in synthesis line where it sounds too human.
    # We DO NOT do this globally because much of the copy works for animals
    # too. The natal_interpreter applies targeted swaps only to its own
    # synthesis paragraph.
]


def _apply_swaps(text: str, swaps=PET_VOCAB) -> str:
    """Apply the regex substitution list, case-insensitive."""
    if not text:
        return text
    out = text
    for pattern, repl in swaps:
        out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
    return out


# ─── Synthesis-line adapter ────────────────────────────────────────

def adapt_synthesis(text: str, subject_name: Optional[str] = None) -> str:
    """Adapt a per-placement synthesis paragraph for a pet subject.

    The copy reads as if addressing the owner about their pet:
      "Your Sun — vitality… — expresses through Leo's medium of pride."
    is left untouched (it works as 'your pet's Sun').
    Vocabulary swaps still translate human concepts to animal equivalents.
    """
    if not text:
        return text
    # Leave the "Your Sun" / "Your Moon" pattern alone — it reads as
    # "your pet's Sun" naturally enough. Just apply vocab swaps.
    return _apply_swaps(text)


# ─── House area adapter ────────────────────────────────────────────
# The natal_interpreter has a _HOUSE_AREA dict keyed by house number.
# For pets we override a few entries that don't translate cleanly.

PET_HOUSE_AREA = {
    1:  "self and how this animal first appears",
    2:  "physical comfort, body and what they value",
    3:  "communication, curiosity and the daily routines",
    4:  "home, family and the inner den",
    5:  "play, affection and creative expression",
    6:  "daily care, wellbeing and routine",
    7:  "primary companion and one-to-one bonds",
    8:  "depth, instincts and shared resources",
    9:  "exploration, meaning and broader experience",
    10: "role in the home and public presence",
    11: "the household, pack-bonds and what's coming",
    12: "inner life, dreams and what is hidden",
}


def pet_house_area(house: int, default: str) -> str:
    """Return the pet-flavoured house area, falling back to the default."""
    if not house:
        return default
    return PET_HOUSE_AREA.get(int(house), default)


# ─── Headline adapter ──────────────────────────────────────────────

def adapt_headline(text: str) -> str:
    """Apply pet vocabulary swaps to a single chart headline string."""
    return _apply_swaps(text)


def adapt_headlines(headlines: List[str]) -> List[str]:
    return [adapt_headline(h) for h in (headlines or [])]


# ─── Voice helpers ─────────────────────────────────────────────────

def subject_pronoun(name: Optional[str] = None) -> str:
    """Return the subject pronoun for narrative — name if available, else 'they'."""
    return name or "they"
