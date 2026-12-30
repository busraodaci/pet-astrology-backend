"""
Aspect interpretations — bespoke library for the most important aspect
combinations + smart generic fallback for everything else.

Strategy:
    • Hand-written entries for the high-value pairs:
        - Sun × every other planet × 5 aspects
        - Moon × every other planet × 5 aspects
        - Saturn × every personal planet × 5 aspects
        - Pluto × every personal planet × 5 aspects
        - Key outer-outer combos (Saturn-Pluto, Jupiter-Saturn, Uranus-Neptune)
    • Generic fallback for any combo not bespoke — built dynamically from
      planet voices + aspect nature, so even uncovered combos read sensibly.

Key shape: (planet_a, aspect, planet_b) where (a, b) is alphabetised so we
don't have to write both orderings.
"""

from typing import Dict, Optional, Tuple

from planet_voices import voice as planet_voice
from i18n import current_lang, lower
from locales import localized
import natal_i18n as nl


# ─── Aspect "natures" ───────────────────────────────────────────────
ASPECT_NATURE = {
    "Conjunction":    "neutral",       # depends on planets
    "Sextile":        "harmonious",
    "Square":         "growth",        # owner rule: hard aspects are growth points
    "Trine":          "harmonious",
    "Opposition":     "growth",
    "Quincunx":       "growth",
    "Semisextile":    "neutral",
    "Semisquare":     "growth",
    "Sesquiquadrate": "growth",
}

# English generic-template clauses: each is a full clause after
# "Your X (…) and your Y (…): ", so every planet pair reads grammatically.
ASPECT_TEXTURE = {
    "Conjunction":    "these two work as one — in your life they are hard to tell apart",
    "Sextile":        "an easy doorway links them — a little effort opens real flow between them",
    "Square":         "two needs that each want right of way — a growth point where small, conscious choices build strength",
    "Trine":          "they flow together naturally — the gift is already there; the question is whether you use it",
    "Opposition":     "they sit at two ends of a see-saw — balance comes from giving each side its turn, and from a bridge you build between the two",
    "Quincunx":       "they don't line up on their own — small, regular adjustments help them work together",
    "Semisextile":    "a subtle thread links them — barely felt, but real",
    "Semisquare":     "a light, steady nudge links them — small sparks worth noticing",
    "Sesquiquadrate": "a slow-building nudge links them — it rewards adjusting early",
}


def _key(a: str, asp: str, b: str) -> Tuple[str, str, str]:
    """Canonical aspect key (alphabetical planet order)."""
    p1, p2 = sorted([a, b])
    return (p1, asp, p2)


# ─── Bespoke library ────────────────────────────────────────────────
# Naming: planets stored alphabetised so lookup is consistent.

ASPECTS: Dict[Tuple[str, str, str], Dict] = {

    # ═══ SUN × MOON ═══════════════════════════════════════════════
    _key("Sun", "Conjunction", "Moon"): {
        "title": "Sun conjunction Moon",
        "meaning": "Identity and inner life fused. Conscious self and emotional self speak with one voice — what you say is what you feel. Born around a New Moon, you carry the seed-energy of beginning.",
        "keywords": ["unified self", "new moon native"],
    },
    _key("Sun", "Sextile", "Moon"): {
        "title": "Sun sextile Moon",
        "meaning": "Conscious will and emotional life cooperate easily. You can act on what you feel and feel through what you do without much friction.",
        "keywords": ["integrated", "cooperative"],
    },
    _key("Sun", "Square", "Moon"): {
        "title": "Sun square Moon",
        "meaning": "Your Sun (who you are) and Moon (what you need) meet at a right angle. What you want and what you need often ask separate questions, so choices take a moment longer. The gift: a self that knows both sides. The growth: hearing both voices before deciding.",
        "keywords": ["two inner voices", "growth through listening"],
    },
    _key("Sun", "Trine", "Moon"): {
        "title": "Sun trine Moon",
        "meaning": "Conscious self and emotional self are in natural harmony. You're at home in yourself in a way many people spend a lifetime seeking.",
        "keywords": ["self-coherence", "inner peace"],
    },
    _key("Sun", "Opposition", "Moon"): {
        "title": "Sun opposition Moon",
        "meaning": "Born around a Full Moon, your Sun (who you are) faces your Moon (what you need). You see yourself most clearly in relation to others, and you often notice both sides of a story. The gift: perspective. The growth: letting both halves belong to you, not only to the people around you.",
        "keywords": ["full moon native", "seeing both sides"],
    },

    # ═══ SUN × MERCURY ════════════════════════════════════════════
    # Sun-Mercury can only conjunct (Mercury never more than 28° from Sun)
    _key("Mercury", "Conjunction", "Sun"): {
        "title": "Sun conjunction Mercury",
        "meaning": "Mind and identity entwined — you think out who you are, and you are what you think. Speech and writing carry strong personal signature.",
        "keywords": ["thinker-self", "verbal identity"],
    },

    # ═══ SUN × VENUS ═════════════════════════════════════════════
    # Venus also stays close to Sun; usually only conjunction
    _key("Sun", "Conjunction", "Venus"): {
        "title": "Sun conjunction Venus",
        "meaning": "Identity expressed through love, beauty, and value. You shine when you're appreciating or being appreciated. Often natural charm; sometimes vanity to watch.",
        "keywords": ["charm", "love-shine"],
    },

    # ═══ SUN × MARS ══════════════════════════════════════════════
    _key("Mars", "Sextile", "Sun"): {
        "title": "Sun sextile Mars",
        "meaning": "Will and drive cooperate easily. You take action on your own behalf without much hesitation — courage feels native.",
        "keywords": ["energetic", "self-starter"],
    },
    _key("Mars", "Square", "Sun"): {
        "title": "Sun square Mars",
        "meaning": "Your Sun (who you are) meets Mars (how you act) at a right angle. You act quickly on what matters to you, and you feel it keenly when your will is blocked. The gift: courage and stamina. The growth: aiming that fire at what you are building, not at whoever happens to be in the way.",
        "keywords": ["quick fire", "strong will"],
    },
    _key("Mars", "Trine", "Sun"): {
        "title": "Sun trine Mars",
        "meaning": "Will and action flow together. You get things done because you want to. Athletic, brave, sometimes overconfident.",
        "keywords": ["confident drive", "athletic"],
    },
    _key("Mars", "Opposition", "Sun"): {
        "title": "Sun opposition Mars",
        "meaning": "Your Sun (who you are) faces Mars (how you act). Your drive often shows up in dialogue with other people's drive, and strong partners bring it out. The gift: honest energy in relationships. The growth: owning your own fire, so a difference of wills becomes a fair exchange.",
        "keywords": ["relational fire", "meeting strong wills"],
    },
    _key("Mars", "Conjunction", "Sun"): {
        "title": "Sun conjunction Mars",
        "meaning": "Your Sun (who you are) and Mars (how you act) speak in one breath. You can't be passive about who you are: strong-willed, direct and very much alive. The gift: courage and initiative. The growth: choosing where your fire goes.",
        "keywords": ["fierce identity", "initiative"],
    },

    # ═══ SUN × JUPITER ═══════════════════════════════════════════
    _key("Jupiter", "Conjunction", "Sun"): {
        "title": "Sun conjunction Jupiter",
        "meaning": "Your Sun (who you are) and Jupiter (room to grow) speak in one breath: generous, hopeful and larger than life. Optimism comes naturally. The gift: a spirit that lifts others. The growth: telling expansion apart from purpose.",
        "keywords": ["generous spirit", "expansive self"],
    },
    _key("Jupiter", "Sextile", "Sun"): {
        "title": "Sun sextile Jupiter",
        "meaning": "Confidence and growth come easily — opportunities arrive when you reach.",
        "keywords": ["opportunity", "natural optimism"],
    },
    _key("Jupiter", "Square", "Sun"): {
        "title": "Sun square Jupiter",
        "meaning": "Your Sun (who you are) meets Jupiter (room to grow) at a right angle. Your hopes run a size larger than the week, and plans can outgrow the time you have. The gift: generous vision. The growth: finding the true scale, one promise you can keep at a time.",
        "keywords": ["big vision", "learning true scale"],
    },
    _key("Jupiter", "Trine", "Sun"): {
        "title": "Sun trine Jupiter",
        "meaning": "Native generosity and faith. Your shine widens the room. Often the 'lucky one' — though luck is just an old habit of expecting good.",
        "keywords": ["generous", "fortunate"],
    },
    _key("Jupiter", "Opposition", "Sun"): {
        "title": "Sun opposition Jupiter",
        "meaning": "Your Sun (who you are) faces Jupiter (room to grow). Confidence may swing between modest and grand, often mirrored by the people around you. The gift: a large, open-hearted outlook. The growth: a steady, right-sized sense of yourself on ordinary days.",
        "keywords": ["open horizons", "finding balance"],
    },

    # ═══ SUN × SATURN ════════════════════════════════════════════
    _key("Saturn", "Conjunction", "Sun"): {
        "title": "Sun conjunction Saturn",
        "meaning": "Identity built on responsibility from young. Often serious child. Authority earned. Lifelong work: warmth alongside the weight you carry well.",
        "keywords": ["mature self", "earned authority"],
    },
    _key("Saturn", "Sextile", "Sun"): {
        "title": "Sun sextile Saturn",
        "meaning": "Discipline cooperates with identity. You can commit, build, finish — not as effort, just as how you are.",
        "keywords": ["disciplined", "steady"],
    },
    _key("Saturn", "Square", "Sun"): {
        "title": "Sun square Saturn",
        "meaning": "Your Sun (who you are) meets Saturn (what you build) at a right angle. You hold yourself to high standards, and the inner voice that checks your work can be louder than needed. The gift: real, earned mastery. The growth: giving yourself permission as well as discipline.",
        "keywords": ["high standards", "earned confidence"],
    },
    _key("Saturn", "Trine", "Sun"): {
        "title": "Sun trine Saturn",
        "meaning": "Discipline and self-expression in natural harmony. You build what you say you'll build. Reliable in the deepest sense.",
        "keywords": ["dependable", "long-arc builder"],
    },
    _key("Saturn", "Opposition", "Sun"): {
        "title": "Sun opposition Saturn",
        "meaning": "Your Sun (who you are) faces Saturn (what you build). Early authority figures and rules may have shaped how you see yourself, both for and against. The gift: maturity and backbone. The growth: becoming your own authority, with rules you chose.",
        "keywords": ["own authority", "maturity"],
    },

    # ═══ SUN × URANUS ════════════════════════════════════════════
    _key("Sun", "Conjunction", "Uranus"): {
        "title": "Sun conjunction Uranus",
        "meaning": "Your Sun (who you are) and Uranus (the urge to be free) speak in one breath: electric, unconventional, hard to tame. Being different is less a rebellion than a plain truth. The gift: originality. The growth: a steady core, so change serves you rather than becoming your whole identity.",
        "keywords": ["unconventional self", "original"],
    },
    _key("Sun", "Sextile", "Uranus"): {
        "title": "Sun sextile Uranus",
        "meaning": "Original streak in your character that activates with small permission. Innovation comes naturally when you let it.",
        "keywords": ["original", "innovative"],
    },
    _key("Sun", "Square", "Uranus"): {
        "title": "Sun square Uranus",
        "meaning": "Your Sun (who you are) meets Uranus (the urge to be free) at a right angle. You resist fitting other people's expectations, and life brings sudden turns that ask you to rethink. The gift: originality. The growth: a steady base that can hold the lightning.",
        "keywords": ["original", "independent"],
    },
    _key("Sun", "Trine", "Uranus"): {
        "title": "Sun trine Uranus",
        "meaning": "Authentic self-expression flows. Genius shows up as ease. You can't be anything other than yourself, and it works for you.",
        "keywords": ["authentic", "innovative ease"],
    },
    _key("Sun", "Opposition", "Uranus"): {
        "title": "Sun opposition Uranus",
        "meaning": "Your Sun (who you are) faces Uranus (the urge to be free). You often meet people who refuse to be predictable, and they wake up your own need for space. The gift: relationships with room to breathe. The growth: freedom for both of you, agreed out loud.",
        "keywords": ["freedom in relationships", "awakening"],
    },

    # ═══ SUN × NEPTUNE ═══════════════════════════════════════════
    _key("Neptune", "Conjunction", "Sun"): {
        "title": "Sun conjunction Neptune",
        "meaning": "Your Sun (who you are) and Neptune (imagination) speak in one breath. Your sense of self reaches towards something larger, such as art, devotion or a dream, and a clear sense of who you are may take time to form. The gift: a rare imagination. The growth: giving the dream a shape.",
        "keywords": ["imaginative self", "open boundaries"],
    },
    _key("Neptune", "Sextile", "Sun"): {
        "title": "Sun sextile Neptune",
        "meaning": "Spiritual sensitivity supports your identity rather than dissolving it. Art, dream-life, compassion are accessible.",
        "keywords": ["spiritually-attuned", "creative"],
    },
    _key("Neptune", "Square", "Sun"): {
        "title": "Sun square Neptune",
        "meaning": "Your Sun (who you are) meets Neptune (imagination) at a right angle. Your sense of self is fluid and easy for others to dream onto, and the pull to drift away from the ordinary can be strong. The gift: imagination and empathy. The growth: clear seeing, especially of yourself.",
        "keywords": ["imaginative", "fluid identity"],
    },
    _key("Neptune", "Trine", "Sun"): {
        "title": "Sun trine Neptune",
        "meaning": "Self and spirit harmonise. Compassion, art, mysticism are native. You can dissolve into something larger and still come back.",
        "keywords": ["compassionate", "spiritual ease"],
    },
    _key("Neptune", "Opposition", "Sun"): {
        "title": "Sun opposition Neptune",
        "meaning": "Your Sun (who you are) faces Neptune (imagination). You move between a firm, practical self and a porous, dreaming one. The gift: access to both worlds. The growth: holding both poles, with a clear shape around the dream.",
        "keywords": ["spirit and form", "dreaming self"],
    },

    # ═══ SUN × PLUTO ═════════════════════════════════════════════
    _key("Pluto", "Conjunction", "Sun"): {
        "title": "Sun conjunction Pluto",
        "meaning": "Intense self — you can't be small. Identity burns through transformations across life. People feel your power before they meet you.",
        "keywords": ["transformative self", "intense presence"],
    },
    _key("Pluto", "Sextile", "Sun"): {
        "title": "Sun sextile Pluto",
        "meaning": "Power available when you reach. Self-renewal capacity, deep psychological insight without forcing.",
        "keywords": ["empowered", "depth-capable"],
    },
    _key("Pluto", "Square", "Sun"): {
        "title": "Sun square Pluto",
        "meaning": "Your Sun (who you are) and Pluto (depth and change) meet at a right angle. You don't do things by halves, and life may ask you to rebuild yourself more than once. The gift: real resilience. The growth: holding your strength calmly, neither hiding it nor pushing with it.",
        "keywords": ["deep resilience", "self-renewal"],
    },
    _key("Pluto", "Trine", "Sun"): {
        "title": "Sun trine Pluto",
        "meaning": "Native depth and power. You can hold what others can't. Transformations come through you rather than crushing you.",
        "keywords": ["depth ease", "natural power"],
    },
    _key("Pluto", "Opposition", "Sun"): {
        "title": "Sun opposition Pluto",
        "meaning": "Your Sun (who you are) faces Pluto (what runs deep). Close relationships carry great intensity, and influence flows strongly in both directions. The gift: bonds that change you for the better. The growth: equality through honest sharing of power.",
        "keywords": ["intense bonds", "shared power"],
    },

    # ═══ MOON × MERCURY ══════════════════════════════════════════
    _key("Mercury", "Conjunction", "Moon"): {
        "title": "Moon conjunction Mercury",
        "meaning": "You think with your feelings and feel with your thinking. Often a great storyteller; emotionally articulate.",
        "keywords": ["emotional intelligence", "storyteller"],
    },
    _key("Mercury", "Sextile", "Moon"): {
        "title": "Moon sextile Mercury",
        "meaning": "Feelings and thoughts cooperate — you can speak what you feel and understand what you think.",
        "keywords": ["articulate", "self-aware"],
    },
    _key("Mercury", "Square", "Moon"): {
        "title": "Moon square Mercury",
        "meaning": "Your Moon (what you need) meets Mercury (how you think) at a right angle. You may think about feelings at length, or feel your way through thoughts. The gift: emotional intelligence with words. The growth: giving each one a moment of its own before mixing them.",
        "keywords": ["thinking heart", "words for feelings"],
    },
    _key("Mercury", "Trine", "Moon"): {
        "title": "Moon trine Mercury",
        "meaning": "Native emotional articulacy. You name what you feel; this is rare and valuable.",
        "keywords": ["emotionally articulate", "natural therapist"],
    },
    _key("Mercury", "Opposition", "Moon"): {
        "title": "Moon opposition Mercury",
        "meaning": "Your Moon (what you need) faces Mercury (how you think). Head and heart often take opposite sides, and it can feel as if others don't quite follow you. The gift: you can translate between logic and feeling. The growth: building that bridge inside before building it outside.",
        "keywords": ["head and heart", "translator"],
    },

    # ═══ MOON × VENUS ════════════════════════════════════════════
    _key("Moon", "Conjunction", "Venus"): {
        "title": "Moon conjunction Venus",
        "meaning": "Heart and feeling fused — gentle, loving, sometimes self-soothing through pleasure.",
        "keywords": ["gentle heart", "loving"],
    },
    _key("Moon", "Sextile", "Venus"): {
        "title": "Moon sextile Venus",
        "meaning": "Affection flows naturally. Friendly, warm, easy to be with — and easy to love.",
        "keywords": ["warm-hearted", "lovable"],
    },
    _key("Moon", "Square", "Venus"): {
        "title": "Moon square Venus",
        "meaning": "Your Moon (what you need) meets Venus (what you love) at a right angle. What delights you and what comforts you are not always the same thing. The gift: a rich, layered sense of love. The growth: letting both the need and the pleasure have a place.",
        "keywords": ["need and delight", "layered love"],
    },
    _key("Moon", "Trine", "Venus"): {
        "title": "Moon trine Venus",
        "meaning": "Inner life graceful, easily loving, easily loved.",
        "keywords": ["graceful heart", "easeful love"],
    },
    _key("Moon", "Opposition", "Venus"): {
        "title": "Moon opposition Venus",
        "meaning": "Your Moon (what you need) faces Venus (what you love). In relationships it can seem that each person wants what the other finds hard to give. The gift: a keen sense of what love asks for. The growth: naming needs and wishes plainly, so they can meet halfway.",
        "keywords": ["need and desire", "relational mirror"],
    },

    # ═══ MOON × MARS ═════════════════════════════════════════════
    _key("Mars", "Conjunction", "Moon"): {
        "title": "Moon conjunction Mars",
        "meaning": "Your Moon (what you need) and Mars (how you act) speak in one breath. Feelings arrive fast and strong, with passion and protectiveness close behind. The gift: emotional courage. The growth: feeling fully without acting on every feeling.",
        "keywords": ["passionate heart", "quick fire"],
    },
    _key("Mars", "Sextile", "Moon"): {
        "title": "Moon sextile Mars",
        "meaning": "You can act on what you feel — emotional courage available.",
        "keywords": ["emotional courage", "active heart"],
    },
    _key("Mars", "Square", "Moon"): {
        "title": "Moon square Mars",
        "meaning": "Your Moon (what you need) meets Mars (how you act) at a right angle. Feelings turn into action fast, and sparks fly quickly when you are tired or unheard. The gift: emotional courage. The growth: steering the fire instead of being carried by it.",
        "keywords": ["quick fire", "emotional courage"],
    },
    _key("Mars", "Trine", "Moon"): {
        "title": "Moon trine Mars",
        "meaning": "Feelings and action harmonise. You're moved by what you feel and don't second-guess it.",
        "keywords": ["passionate", "embodied feeling"],
    },
    _key("Mars", "Opposition", "Moon"): {
        "title": "Moon opposition Mars",
        "meaning": "Your Moon (what you need) faces Mars (how you act). Moods move between a slow simmer and sudden heat, and you may notice the heat in other people first. The gift: passion and protectiveness. The growth: owning your own fire and choosing when to use it.",
        "keywords": ["passion", "protective heat"],
    },

    # ═══ MOON × SATURN ═══════════════════════════════════════════
    _key("Moon", "Conjunction", "Saturn"): {
        "title": "Moon conjunction Saturn",
        "meaning": "Emotional life formed under structure or scarcity. Often early loneliness or premature responsibility. Work: letting yourself be cared for.",
        "keywords": ["emotional discipline", "self-parenting"],
    },
    _key("Moon", "Sextile", "Saturn"): {
        "title": "Moon sextile Saturn",
        "meaning": "Feelings supported by structure. You can hold yourself and others through hard things.",
        "keywords": ["emotionally reliable", "containing"],
    },
    _key("Moon", "Square", "Saturn"): {
        "title": "Moon square Saturn",
        "meaning": "Your Moon (what you need) meets Saturn (what you build) at a right angle. You may look after your needs by being self-sufficient, and the voice asking 'is this enough?' can be loud. The gift: emotional steadiness that others lean on. The growth: receiving care without having to earn it.",
        "keywords": ["self-reliant heart", "learning to receive"],
    },
    _key("Moon", "Trine", "Saturn"): {
        "title": "Moon trine Saturn",
        "meaning": "Emotional maturity native. You feel deeply and hold what you feel.",
        "keywords": ["emotionally mature", "steady"],
    },
    _key("Moon", "Opposition", "Saturn"): {
        "title": "Moon opposition Saturn",
        "meaning": "Your Moon (what you need) faces Saturn (what you build). Duty and comfort often pull from opposite ends, and early care may have come with a sense of responsibility. The gift: deep reliability. The growth: receiving care without flinching, and giving it without losing yourself.",
        "keywords": ["duty and care", "reliable"],
    },

    # ═══ MOON × URANUS ═══════════════════════════════════════════
    _key("Moon", "Conjunction", "Uranus"): {
        "title": "Moon conjunction Uranus",
        "meaning": "Inner life unpredictable to self and others. Sudden mood shifts, unconventional emotional needs. Work: roots inside the lightning.",
        "keywords": ["volatile heart", "emotional independence"],
    },
    _key("Moon", "Square", "Uranus"): {
        "title": "Moon square Uranus",
        "meaning": "Your Moon (what you need) meets Uranus (the urge to be free) at a right angle. You want closeness and freedom in the same week, and home life may have known sudden changes. The gift: emotional independence. The growth: closeness that leaves room, and freedom that stays in touch.",
        "keywords": ["closeness and freedom", "adaptable heart"],
    },
    _key("Moon", "Trine", "Uranus"): {
        "title": "Moon trine Uranus",
        "meaning": "Emotional originality flows. Unconventional bonds work for you.",
        "keywords": ["emotional original", "free heart"],
    },

    # ═══ MOON × NEPTUNE ══════════════════════════════════════════
    _key("Moon", "Conjunction", "Neptune"): {
        "title": "Moon conjunction Neptune",
        "meaning": "Boundless emotional sensitivity. You feel everything — yours, theirs, the room's. Work: containers that hold the ocean.",
        "keywords": ["empath", "boundary-permeable heart"],
    },
    _key("Moon", "Square", "Neptune"): {
        "title": "Moon square Neptune",
        "meaning": "Your Moon (what you need) meets Neptune (imagination) at a right angle. Feelings can be soft-edged and hard to name, and you pick up the mood of a room easily. The gift: deep empathy and imagination. The growth: naming what you feel, so it is yours and not the room's.",
        "keywords": ["empathic", "soft-edged feelings"],
    },
    _key("Moon", "Trine", "Neptune"): {
        "title": "Moon trine Neptune",
        "meaning": "Spiritual emotion native. You feel into the unseen and come back with something useful.",
        "keywords": ["spiritual feeling", "intuitive heart"],
    },

    # ═══ MOON × PLUTO ════════════════════════════════════════════
    _key("Moon", "Conjunction", "Pluto"): {
        "title": "Moon conjunction Pluto",
        "meaning": "Your Moon (what you need) and Pluto (what runs deep) speak in one breath. Feelings reach all the way down, and early experiences may have left a strong imprint. The gift: emotional depth and the power to renew. The growth: letting feelings move, so depth never turns into weight.",
        "keywords": ["emotional depth", "renewal"],
    },
    _key("Moon", "Square", "Pluto"): {
        "title": "Moon square Pluto",
        "meaning": "Your Moon (what you need) meets Pluto (what runs deep) at a right angle. Feelings run deep and strong, and you may want to keep them close and under control. The gift: emotional depth and loyalty. The growth: feeling fully while letting others feel freely too.",
        "keywords": ["deep feeling", "loyal heart"],
    },
    _key("Moon", "Trine", "Pluto"): {
        "title": "Moon trine Pluto",
        "meaning": "Native emotional depth and resilience. You can go through and come back, and bring others with you.",
        "keywords": ["emotional depth ease", "transformative heart"],
    },
    _key("Moon", "Opposition", "Pluto"): {
        "title": "Moon opposition Pluto",
        "meaning": "Your Moon (what you need) faces Pluto (what runs deep). Closeness matters intensely to you, and you often feel the undercurrents in a room before anyone names them. The gift: rare perception. The growth: closeness between equals. Say what you need out loud, so no one has to guess or hold on too tightly.",
        "keywords": ["intense closeness", "reading undercurrents"],
    },

    # ═══ MERCURY × MARS ══════════════════════════════════════════
    _key("Mars", "Conjunction", "Mercury"): {
        "title": "Mercury conjunction Mars",
        "meaning": "Sharp, fast, sometimes cutting mind. Argues well, debates fiercely. Work: deciding when to speak and when to hold.",
        "keywords": ["sharp mind", "debater"],
    },
    _key("Mars", "Square", "Mercury"): {
        "title": "Mercury square Mars",
        "meaning": "Your Mercury (how you think) meets Mars (how you act) at a right angle. Thoughts move fast and words come out sharp, especially in a debate. The gift: a quick, decisive mind. The growth: treating words as choices, so they land the way you mean them.",
        "keywords": ["sharp mind", "quick words"],
    },
    _key("Mars", "Trine", "Mercury"): {
        "title": "Mercury trine Mars",
        "meaning": "Mind and action work together. You think clearly under pressure and act on what you decide.",
        "keywords": ["decisive", "active mind"],
    },

    # ═══ VENUS × MARS ════════════════════════════════════════════
    _key("Mars", "Conjunction", "Venus"): {
        "title": "Venus conjunction Mars",
        "meaning": "Your Venus (what you love) and Mars (how you act) speak in one breath: magnetic and passionate, with a sense of theatre in romance. The gift: warmth that draws people in. The growth: telling attraction and lasting connection apart.",
        "keywords": ["magnetic", "passionate"],
    },
    _key("Mars", "Sextile", "Venus"): {
        "title": "Venus sextile Mars",
        "meaning": "Attraction and action cooperate. You go after what you love, gently.",
        "keywords": ["pursued love", "gentle passion"],
    },
    _key("Mars", "Square", "Venus"): {
        "title": "Venus square Mars",
        "meaning": "Your Venus (what you love) meets Mars (how you act) at a right angle. What attracts you and what you go after don't always point the same way. The gift: lively, magnetic passion. The growth: bringing tenderness and desire into the same bond.",
        "keywords": ["lively passion", "tender and bold"],
    },
    _key("Mars", "Trine", "Venus"): {
        "title": "Venus trine Mars",
        "meaning": "Love and drive harmonise. You love passionately and act lovingly. Charisma native.",
        "keywords": ["charismatic", "harmonious passion"],
    },
    _key("Mars", "Opposition", "Venus"): {
        "title": "Venus opposition Mars",
        "meaning": "Your Venus (what you love) faces Mars (how you act). Relationships can have a push-pull rhythm of coming close and stepping back. The gift: chemistry that stays alive. The growth: letting both the softness and the spark live in one bond.",
        "keywords": ["push-pull rhythm", "chemistry"],
    },

    # ═══ JUPITER × SATURN ════════════════════════════════════════
    _key("Jupiter", "Conjunction", "Saturn"): {
        "title": "Jupiter conjunction Saturn",
        "meaning": "Expansion and structure fused — you build big AND lasting. Generational / great-conjunction generation.",
        "keywords": ["builder of lasting things", "balanced growth"],
    },
    _key("Jupiter", "Sextile", "Saturn"): {
        "title": "Jupiter sextile Saturn",
        "meaning": "Optimism and discipline cooperate. You can dream and execute.",
        "keywords": ["dream + execute", "balanced"],
    },
    _key("Jupiter", "Square", "Saturn"): {
        "title": "Jupiter square Saturn",
        "meaning": "Jupiter (room to grow) meets Saturn (what you build) at a right angle. Hope and caution take turns at the wheel, so plans can run too big or too small. The gift: vision with a reality check built in. The growth: a realistic scale, set before you begin.",
        "keywords": ["vision and caution", "realistic scale"],
    },
    _key("Jupiter", "Trine", "Saturn"): {
        "title": "Jupiter trine Saturn",
        "meaning": "Native ability to dream big AND build solidly. Quietly powerful — you achieve without forcing. Often present in long-form successes.",
        "keywords": ["substantive achievement", "quiet power"],
    },
    _key("Jupiter", "Opposition", "Saturn"): {
        "title": "Jupiter opposition Saturn",
        "meaning": "Jupiter (room to grow) faces Saturn (what you build). Life moves in seasons of opening and seasons of consolidation. The gift: knowing when to grow and when to build. The growth: trusting the rhythm instead of choosing one side.",
        "keywords": ["growing and building", "seasons of life"],
    },

    # ═══ SATURN × URANUS ═════════════════════════════════════════
    _key("Saturn", "Square", "Uranus"): {
        "title": "Saturn square Uranus",
        "meaning": "Saturn (what you build) meets Uranus (the urge to be free) at a right angle, a generational aspect you carry personally. Tradition and change both have a voice in you. The gift: you can renew what works. The growth: structures that serve freedom, and freedom that respects what works.",
        "keywords": ["tradition and renewal", "generational"],
    },

    # ═══ SATURN × NEPTUNE ════════════════════════════════════════
    _key("Neptune", "Square", "Saturn"): {
        "title": "Saturn square Neptune",
        "meaning": "Saturn (what you build) meets Neptune (imagination) at a right angle. Dreams want form, and forms want to soften. The gift: disciplined imagination. The growth: knowing where to commit and where to let go.",
        "keywords": ["form and dream", "disciplined imagination"],
    },

    # ═══ SATURN × PLUTO ══════════════════════════════════════════
    _key("Pluto", "Conjunction", "Saturn"): {
        "title": "Saturn conjunction Pluto",
        "meaning": "Generational. Power-structures transformed. Personally: deep psychological discipline, surviving systemic crises with grace.",
        "keywords": ["transformative discipline", "structural rebirth"],
    },
    _key("Pluto", "Square", "Saturn"): {
        "title": "Saturn square Pluto",
        "meaning": "Saturn (what you build) meets Pluto (what runs deep) at a right angle, a generational aspect of structures ending and being renewed. Personally it points to deep inner work and old fears brought into the light. The gift: the strength to rebuild. The growth: renewing structures, inside and out, with patience.",
        "keywords": ["deep renewal", "rebuilding"],
    },
    _key("Pluto", "Trine", "Saturn"): {
        "title": "Saturn trine Pluto",
        "meaning": "Powerful, durable transformation. You can dismantle and rebuild on long timelines.",
        "keywords": ["enduring transformation", "patient power"],
    },
    _key("Pluto", "Opposition", "Saturn"): {
        "title": "Saturn opposition Pluto",
        "meaning": "Saturn (what you build) faces Pluto (what runs deep). Questions of authority and influence run through your life, often with strong authority figures early on and, later, a role as one. The gift: power that is earned. The growth: using it openly and fairly.",
        "keywords": ["earned authority", "responsibility"],
    },

    # ═══ URANUS × NEPTUNE ════════════════════════════════════════
    _key("Neptune", "Conjunction", "Uranus"): {
        "title": "Uranus conjunction Neptune",
        "meaning": "Generational signature (~1989-94). Born into a moment of awakening + dissolution. Personally: paradigm-shifting vision, mystical breakthroughs.",
        "keywords": ["paradigm shift native", "generational"],
    },

    # ═══ URANUS × PLUTO ══════════════════════════════════════════
    _key("Pluto", "Square", "Uranus"): {
        "title": "Uranus square Pluto",
        "meaning": "Uranus (the urge to be free) meets Pluto (what runs deep) at a right angle, a generational aspect of deep change. Personally it points to turning points that invite you to become more fully yourself. The gift: the courage to change. The growth: meeting change by choice, one step at a time.",
        "keywords": ["authentic change", "generational"],
    },

    # ═══ NEPTUNE × PLUTO ═════════════════════════════════════════
    _key("Neptune", "Sextile", "Pluto"): {
        "title": "Neptune sextile Pluto",
        "meaning": "Generational. Spiritual dissolution and structural transformation cooperate.",
        "keywords": ["spiritual transformation native"],
    },

    # ═══ VENUS × SATURN ══════════════════════════════════════════
    _key("Saturn", "Conjunction", "Venus"): {
        "title": "Venus conjunction Saturn",
        "meaning": "Love taken seriously. Often late marriage, age difference, or commitment as vocation. Work: warmth alongside the structure.",
        "keywords": ["serious love", "committed"],
    },
    _key("Saturn", "Square", "Venus"): {
        "title": "Venus square Saturn",
        "meaning": "Venus (what you love) meets Saturn (what you build) at a right angle. Love can feel like something to get right, and you may show it more through reliability than through words. The gift: love that lasts because it was chosen. The growth: letting in care you didn't have to earn.",
        "keywords": ["lasting love", "learning to receive"],
    },
    _key("Saturn", "Trine", "Venus"): {
        "title": "Venus trine Saturn",
        "meaning": "Love mature, durable, lasting. Quiet partnership genius.",
        "keywords": ["lasting love", "mature partnership"],
    },

    # ═══ VENUS × PLUTO ═══════════════════════════════════════════
    _key("Pluto", "Conjunction", "Venus"): {
        "title": "Venus conjunction Pluto",
        "meaning": "Love intense, transformative, sometimes obsessive. Total or nothing. Work: depth without losing self.",
        "keywords": ["intense love", "transformative bonds"],
    },
    _key("Pluto", "Sextile", "Venus"): {
        "title": "Venus sextile Pluto",
        "meaning": "Magnetic, compelling presence in love. Depth comes naturally. Sexuality can be powerful and conscious.",
        "keywords": ["magnetic", "depth ease"],
    },
    _key("Pluto", "Square", "Venus"): {
        "title": "Venus square Pluto",
        "meaning": "Venus (what you love) meets Pluto (what runs deep) at a right angle. You love with great intensity, and attraction often goes to depth and to people with a story. The gift: devoted, transforming love. The growth: closeness between equals, where trust replaces holding on.",
        "keywords": ["intense love", "deep devotion"],
    },
    _key("Pluto", "Trine", "Venus"): {
        "title": "Venus trine Pluto",
        "meaning": "Love deep, transformative, beautifully grounded. Native sexual healing.",
        "keywords": ["sacred sexuality", "healing love"],
    },

    # ═══ MERCURY × SATURN ════════════════════════════════════════
    _key("Mercury", "Conjunction", "Saturn"): {
        "title": "Mercury conjunction Saturn",
        "meaning": "Mind structured, slow, deep. Speaks carefully. Early caution in speaking or learning often becomes later mastery.",
        "keywords": ["disciplined mind", "structured speech"],
    },
    _key("Mercury", "Square", "Saturn"): {
        "title": "Mercury square Saturn",
        "meaning": "Mercury (how you think) meets Saturn (what you build) at a right angle. You think carefully and may doubt your ideas until they are proven. The gift: a thorough, reliable mind. The growth: trusting your thinking as valuable before it is perfect.",
        "keywords": ["careful mind", "growing self-trust"],
    },
    _key("Mercury", "Trine", "Saturn"): {
        "title": "Mercury trine Saturn",
        "meaning": "Mind deep and disciplined. Strategic thinker, careful writer.",
        "keywords": ["strategic mind", "deliberate"],
    },

    # ═══ MERCURY × PLUTO ═════════════════════════════════════════
    _key("Mercury", "Conjunction", "Pluto"): {
        "title": "Mercury conjunction Pluto",
        "meaning": "Mind that goes to the bottom. Investigative, sometimes obsessive. Words have power.",
        "keywords": ["investigative mind", "powerful speech"],
    },
}


# ─── Lookup ─────────────────────────────────────────────────────────

def lookup(p1: str, aspect: str, p2: str) -> Optional[Dict]:
    """Find a bespoke entry for this aspect (request language), canonical key order."""
    canonical = _key(p1, aspect, p2)
    table = localized(ASPECTS, "aspect_interpretations", "ASPECTS", current_lang())
    if canonical in table:
        return table[canonical]
    return None


def _generic_interpretation(p1: str, aspect: str, p2: str) -> Dict:
    """Build a sensible fallback when no bespoke entry exists.

    Combines planet voices + aspect texture so even uncovered combos
    read as a coherent paragraph.
    """
    lang = current_lang()
    if lang != "en":
        v1 = nl.voice(lang, p1) or {"domain": nl.planet(lang, p1), "question": ""}
        v2 = nl.voice(lang, p2) or {"domain": nl.planet(lang, p2), "question": ""}
        n1, n2, an = nl.planet(lang, p1), nl.planet(lang, p2), nl.aspect(lang, aspect)
        texture = nl.ASPECT_TEXTURE[lang].get(aspect, "")
        an_l = an if lang in ("zh", "hi") else lower(lang, an)
        if lang == "hi":      # "सूर्य–चंद्रमा केंद्र"
            title = f"{n1}–{n2} {an}"
        elif lang == "cs":    # "Slunce a Měsíc: kvadratura" (no case changes)
            title = f"{n1} a {n2}: {an_l}"
        else:
            title = ("" if lang == "zh" else " ").join([n1, an_l, n2])
        return {
            "title": title,
            "meaning": nl.t(lang, "aspect_generic", p1=n1, p2=n2, d1=v1["domain"],
                            d2=v2["domain"], q1=v1["question"], texture=texture),
            "keywords": [v1["domain"], v2["domain"], an_l],
        }

    v1 = planet_voice(p1)
    v2 = planet_voice(p2)
    texture = ASPECT_TEXTURE.get(aspect, ASPECT_TEXTURE["Semisextile"])

    text = (
        f"Your {p1} ({v1['domain']}) and your {p2} ({v2['domain']}): {texture}. "
        f"Where {p1} asks \"{v1['question']}\", {p2} answers in the language "
        f"of {v2['domain']} — and the other way round. Read the two voices "
        f"together: the aspect is the conversation between them."
    )
    return {
        "title": f"{p1} {aspect.lower()} {p2}",
        "meaning": text,
        "keywords": [v1["domain"], v2["domain"], aspect.lower()],
    }


def interpret(p1: str, aspect: str, p2: str) -> Dict:
    """
    Public lookup. Returns the bespoke entry if available; otherwise
    builds a generic interpretation that still reads sensibly.
    """
    # Names may arrive from clients as 'square' / 'north_node'.
    import natal_shape
    p1, p2 = natal_shape.title_point(p1), natal_shape.title_point(p2)
    aspect = natal_shape.aspect_name(aspect)
    found = lookup(p1, aspect, p2)
    if found:
        return found
    return _generic_interpretation(p1, aspect, p2)


def annotate_aspect_list(aspects: list, field: str = "interpretation") -> list:
    """Attach a bespoke/generic NATAL interpretation to each aspect.

    The natal library speaks about one person's inner life ("your Sun and
    your Moon"), so it is only used for natal aspects ({planet1, planet2}).
    Synastry aspects ({person1_planet, person2_planet}) get the two-person
    reading from synastry_i18n instead ("your Sun and their Moon"), and an
    aspect that already carries `field` (e.g. set by calculate_synastry with
    the relationship type) is left as it is. Transit aspects get their
    timed text from transit_interpretations, not from here.
    """
    lang = None
    for a in aspects:
        if isinstance(a.get(field), dict):
            continue
        asp = a.get("aspect") or a.get("type", "")
        if not asp:
            continue
        if a.get("person1_planet") and a.get("person2_planet"):
            import synastry_i18n as si
            lang = lang or current_lang()
            a[field] = si.pair_reading(lang, "general", a["person1_planet"],
                                       a["person2_planet"], natal_shape_aspect(asp))
            continue
        p1 = a.get("planet1") or a.get("transit_planet")
        p2 = a.get("planet2") or a.get("natal_planet")
        if p1 and p2:
            a[field] = interpret(p1, asp, p2)
    return aspects


def natal_shape_aspect(asp: str) -> str:
    import natal_shape
    return natal_shape.aspect_name(asp)
