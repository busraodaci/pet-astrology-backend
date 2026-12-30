"""
Mayan Tzolkin reference data.

The Tzolkin is a 260-day sacred count formed by the interplay of:
    • 13 Galactic Tones — qualitative wave numbers (1..13)
    • 20 Solar Seals / Day Signs — archetypal qualities cycling 1..20

Their product (13 × 20 = 260) forms the Tzolkin year. Every person has a
"Galactic Signature" = (Tone, Day Sign) at birth, often expressed as a single
Kin number from 1 to 260.

This data file follows the José Argüelles "Dreamspell" naming convention,
which is the most widely used in modern Mayan/galactic-consciousness apps.
"""

# ─── 13 Galactic Tones ────────────────────────────────────────────────
# Each tone carries a quality and a defining question.
GALACTIC_TONES = [
    # tone 1
    {"number": 1,  "name": "Magnetic",
     "essence": "purpose",
     "action":  "to attract",
     "power":   "unify",
     "question": "What is my purpose?",
     "theme":   "The seed of intention, the still point at the centre. Begin."},
    # tone 2
    {"number": 2,  "name": "Lunar",
     # Dreamspell: action polarise, power stabilise, essence "challenge";
     # shown as "polarity" (owner rule: no challenge wording in readings).
     "essence": "polarity",
     "action":  "to polarise",
     "power":   "stabilise",
     "question": "Which two sides am I here to bring into balance?",
     "theme":   "Polarity surfaces. The two opposites that must be brought into honest dialogue."},
    # tone 3
    {"number": 3,  "name": "Electric",
     "essence": "service",
     "action":  "to bond",
     "power":   "activate",
     "question": "How can I best serve?",
     "theme":   "Activation. The current flows once you let yourself be of use."},
    # tone 4
    {"number": 4,  "name": "Self-Existing",
     "essence": "form",
     "action":  "to define",
     "power":   "measure",
     "question": "What is the form?",
     "theme":   "Foundations are drawn. The dream takes shape."},
    # tone 5
    {"number": 5,  "name": "Overtone",
     "essence": "radiance",
     "action":  "to empower",
     "power":   "command",
     "question": "How can I best empower myself?",
     "theme":   "The centre of the wave. Command the inner kingdom."},
    # tone 6
    {"number": 6,  "name": "Rhythmic",
     "essence": "equality",
     "action":  "to organise",
     "power":   "balance",
     "question": "How can I extend my equality to others?",
     "theme":   "Living rhythm. Sustainable balance through honest organisation."},
    # tone 7
    {"number": 7,  "name": "Resonant",
     "essence": "attunement",
     "action":  "to channel",
     "power":   "inspire",
     "question": "How can I attune my service to others?",
     "theme":   "The mystical centre. Listen for the song beneath the song."},
    # tone 8
    {"number": 8,  "name": "Galactic",
     "essence": "integrity",
     "action":  "to model",
     "power":   "harmonise",
     "question": "Do I live what I believe?",
     "theme":   "Integrity lived out. Embody the truth the wave is teaching."},
    # tone 9
    {"number": 9,  "name": "Solar",
     "essence": "intention",
     "action":  "to pulse",
     "power":   "realise",
     "question": "How do I attain my purpose?",
     "theme":   "Pulsing realisation. The intention crystallises into act."},
    # tone 10
    {"number": 10, "name": "Planetary",
     "essence": "manifestation",
     "action":  "to produce",
     "power":   "perfect",
     "question": "How do I perfect what I do?",
     "theme":   "Manifestation. What you have grown is now visible."},
    # tone 11
    {"number": 11, "name": "Spectral",
     "essence": "liberation",
     "action":  "to dissolve",
     "power":   "release",
     "question": "How do I release and let go?",
     "theme":   "Dissolution. The structures that no longer serve fall away."},
    # tone 12
    {"number": 12, "name": "Crystal",
     "essence": "cooperation",
     "action":  "to universalise",
     "power":   "dedicate",
     "question": "How do I dedicate myself to all?",
     "theme":   "The crystal council. Wisdom shared, gifts pooled."},
    # tone 13
    {"number": 13, "name": "Cosmic",
     "essence": "presence",
     "action":  "to endure",
     "power":   "transcend",
     "question": "How do I transcend?",
     "theme":   "The wave completes. Pure presence, the gift of having walked the cycle."},
]


# ─── 20 Solar Seals (Day Signs) ───────────────────────────────────────
# Order follows the standard Tzolkin sequence (Imix → Ahau).
# Colors cycle Red → White → Blue → Yellow.
SOLAR_SEALS = [
    {"number": 1,  "maya": "Imix",     "name": "Red Dragon",
     "colour": "red",
     "essence": "primal trust",
     "power":   "birth",
     "action":  "to nurture",
     "theme":   "The original mother — primordial waters. The seed of all becoming."},
    {"number": 2,  "maya": "Ik",       "name": "White Wind",
     "colour": "white",
     "essence": "breath, spirit",
     "power":   "communicate",
     "action":  "to inspire",
     "theme":   "Spirit moving through you. Truth-speaking, the unseen current."},
    {"number": 3,  "maya": "Akbal",    "name": "Blue Night",
     "colour": "blue",
     "essence": "intuition, dream",
     "power":   "abundance",
     "action":  "to dream",
     "theme":   "The cosmic abundance held inside the dark. Inner sanctuary."},
    {"number": 4,  "maya": "Kan",      "name": "Yellow Seed",
     "colour": "yellow",
     "essence": "awareness, awakening",
     "power":   "flowering",
     "action":  "to target",
     "theme":   "Patient germination. What is planted with care will flower in its time."},
    {"number": 5,  "maya": "Chicchan", "name": "Red Serpent",
     "colour": "red",
     "essence": "life force, kundalini",
     "power":   "instinct",
     "action":  "to survive",
     "theme":   "The body's wisdom. Sensual intelligence, vital current."},
    {"number": 6,  "maya": "Cimi",     "name": "White World-Bridger",
     "colour": "white",
     "essence": "opportunity, letting go",  # Dreamspell essence: opportunity
     "power":   "equalise",
     "action":  "to surrender",
     "theme":   "The threshold. Worlds end and begin in your hands."},
    {"number": 7,  "maya": "Manik",    "name": "Blue Hand",
     "colour": "blue",
     "essence": "knowing, accomplishment",
     "power":   "healing",
     "action":  "to know",
     "theme":   "Skilled knowing. The hand that mends, makes, completes."},
    {"number": 8,  "maya": "Lamat",    "name": "Yellow Star",
     "colour": "yellow",
     "essence": "harmony, beauty",
     "power":   "elegance",
     "action":  "to beautify",
     "theme":   "The 8-pointed star. Art, harmony, deliberate elegance."},
    {"number": 9,  "maya": "Muluc",    "name": "Red Moon",
     "colour": "red",
     "essence": "universal water",
     "power":   "purify",
     "action":  "to flow",
     "theme":   "The body of remembering. Tides of feeling, deep cleansing."},
    {"number": 10, "maya": "Oc",       "name": "White Dog",
     "colour": "white",
     "essence": "loyalty, heart",
     "power":   "love",
     "action":  "to guide",
     "theme":   "Faithful guide between worlds. Heart-knowledge, unconditional love."},
    {"number": 11, "maya": "Chuen",    "name": "Blue Monkey",
     "colour": "blue",
     "essence": "playful magic",
     "power":   "illusion",
     "action":  "to play",
     "theme":   "The trickster artist. Sacred play that reveals the unreal."},
    {"number": 12, "maya": "Eb",       "name": "Yellow Human",
     "colour": "yellow",
     "essence": "free will, wisdom",
     "power":   "influence",
     "action":  "to choose",
     "theme":   "The wisdom road. Conscious choice, the gift of the human."},
    {"number": 13, "maya": "Ben",      "name": "Red Skywalker",
     "colour": "red",
     "essence": "exploration, prophecy",
     "power":   "wakefulness",
     "action":  "to explore",
     "theme":   "The pillar between earth and sky. Pioneer of new spaces."},
    {"number": 14, "maya": "Ix",       "name": "White Wizard",
     "colour": "white",
     "essence": "timelessness, magic",
     "power":   "enchantment",
     "action":  "to enchant",
     "theme":   "The receptive shaman. Stillness deeper than thought."},
    {"number": 15, "maya": "Men",      "name": "Blue Eagle",
     "colour": "blue",
     "essence": "vision, mind",
     "power":   "create",
     "action":  "to envision",
     "theme":   "The high view. Pattern across vast horizons."},
    {"number": 16, "maya": "Cib",      "name": "Yellow Warrior",
     "colour": "yellow",
     "essence": "intelligence, courage",
     "power":   "questioning",
     "action":  "to question",
     "theme":   "Fearless inquiry. The brave mind that walks through fear."},
    {"number": 17, "maya": "Caban",    "name": "Red Earth",
     "colour": "red",
     "essence": "evolution, synchronicity",
     "power":   "navigation",
     "action":  "to evolve",
     "theme":   "The living planet. Synchronistic guidance, evolutionary pulse."},
    {"number": 18, "maya": "Etznab",   "name": "White Mirror",
     "colour": "white",
     "essence": "endlessness, reflection",
     "power":   "discernment",
     "action":  "to reflect",
     "theme":   "The flawless mirror. What is, exactly as it is."},
    {"number": 19, "maya": "Cauac",    "name": "Blue Storm",
     "colour": "blue",
     "essence": "transformation, catalysis",
     "power":   "self-generation",
     "action":  "to catalyse",
     "theme":   "The cleansing storm. Friction that births the new."},
    {"number": 20, "maya": "Ahau",     "name": "Yellow Sun",
     "colour": "yellow",
     "essence": "enlightenment, life",
     "power":   "ascend",
     "action":  "to enlighten",
     "theme":   "The completed flame. Source-light, full presence."},
]


# ─── Earth families and colour families (Dreamspell) ─────────────────
# Argüelles, Dreamspell (1990) / 13 Moon calendar: the 20 seals form
#   • five EARTH FAMILIES of four seals, one of each colour:
#       Polar 20,5,10,15 (receives) · Cardinal 1,6,11,16 (catalyses) ·
#       Core 2,7,12,17 (transduces) · Signal 3,8,13,18 (transmits) ·
#       Gateway 4,9,14,19 (opens)
#   • four COLOUR FAMILIES of five seals (seal mod 4):
#       Red 1,5,9,13,17 initiates · White 2,6,10,14,18 refines ·
#       Blue 3,7,11,15,19 transforms · Yellow 4,8,12,16,20 ripens
# Legacy naming kept for the API/app: `chromatic_family` carries the EARTH
# family key (polar…gateway) and `earth_family` the COLOUR (Red…Yellow).
# Before 2026-12-29 the earth families were shifted by one seal.
CHROMATIC_FAMILIES = {   # = Dreamspell earth families
    "polar":    [20, 5, 10, 15],   # Ahau, Chicchan, Oc, Men
    "cardinal": [1, 6, 11, 16],    # Imix, Cimi, Chuen, Cib
    "core":     [2, 7, 12, 17],    # Ik, Manik, Eb, Caban
    "signal":   [3, 8, 13, 18],    # Akbal, Lamat, Ben, Etznab
    "gateway":  [4, 9, 14, 19],    # Kan, Muluc, Ix, Cauac
}

EARTH_FAMILIES = {       # = Dreamspell colour families
    "Red":    [1, 5, 9, 13, 17],
    "White":  [2, 6, 10, 14, 18],
    "Blue":   [3, 7, 11, 15, 19],
    "Yellow": [4, 8, 12, 16, 20],
}

_EARTH_BY_SEAL = {n: k for k, ms in CHROMATIC_FAMILIES.items() for n in ms}
_COLOUR_BY_SEAL = {n: k for k, ms in EARTH_FAMILIES.items() for n in ms}


# ─── 5 Castles of Time ───────────────────────────────────────────────
# Each castle is a 52-day initiation chamber within the 260-day Tzolkin.
# Argüelles' Dreamspell maps them onto the 4 directions + the centre.
CASTLE_MEANINGS = {
    1: {
        "name": "Red Eastern Castle of Turning",
        "direction": "East",
        "function": "birth, sourcing, initiating",
        "theme": (
            "The originating fire. This is the chamber where new identities, "
            "ideas and impulses are first ignited. To be seated here is to "
            "carry the spark of beginnings — the courage to start before "
            "the shape is known."
        ),
    },
    2: {
        "name": "White Northern Castle of Crossing",
        "direction": "North",
        "function": "refinement, purification, learning",
        "theme": (
            "The chamber of the wisdom-keepers. Here the raw fire of the East "
            "is tested, refined, taught. To live in this castle is to be a "
            "natural student-teacher — collecting knowing, transmitting clarity."
        ),
    },
    3: {
        "name": "Blue Western Castle of Burning",
        "direction": "West",
        "function": "transformation, releasing, ending-and-renewing",
        "theme": (
            "The chamber of inner alchemy. Whatever was learned in the North "
            "is now burned down to its essence. To sit here is to know "
            "transformation as your native medium — endings are not failures "
            "but doorways."
        ),
    },
    4: {
        "name": "Yellow Southern Castle of Giving",
        "direction": "South",
        "function": "ripening, maturing, offering",
        "theme": (
            "The chamber of fruition. What was forged in the West now ripens "
            "and is offered freely. To dwell here is to be moved by generosity "
            "as a default — sharing the fruit before the tree even knows."
        ),
    },
    5: {
        "name": "Green Central Castle of Enchantment",
        "direction": "Centre",
        "function": "synchronicity, magic, integration",
        "theme": (
            "The hidden fifth direction — the centre of the cross where all "
            "four meet. Here time bends and magic becomes ordinary. To be "
            "seated in the Green Castle is to live close to synchronicity, "
            "the deep integration of the whole journey."
        ),
    },
}


# ─── Chromatic family meanings (5-sign resonance groups) ─────────────
CHROMATIC_MEANINGS = {   # earth-family meanings (keys = CHROMATIC_FAMILIES)
    "polar":    {
        "name": "Polar Earth Family",
        "function": "receiver",
        "theme": "Polar kins receive — they take in the new frequency first and hold it steady, like the poles that set the planet's axis.",
    },
    "cardinal": {
        "name": "Cardinal Earth Family",
        "function": "catalyst",
        "theme": "Cardinal kins catalyse — they set things in motion and turn a received impulse into a living start.",
    },
    "core":     {
        "name": "Core Earth Family",
        "function": "channel",
        "theme": "Core kins transduce — at the heart of the family they translate energy from one form into another and keep it flowing.",
    },
    "signal":   {
        "name": "Signal Earth Family",
        "function": "transmitter",
        "theme": "Signal kins transmit — they are the broadcasters and connectors who make meaning visible to others.",
    },
    "gateway":  {
        "name": "Gateway Earth Family",
        "function": "opener",
        "theme": "Gateway kins open — they are the threshold-keepers who open the way for what comes next.",
    },
}


# ─── Colour family voices (keys = EARTH_FAMILIES) ───────────────────
EARTH_FAMILY_VOICES = {
    "Red":    "the Red colour family, the initiators — fire, impulse, beginning the new",
    "White":  "the White colour family, the refiners — purification, clarity, the quiet shaping force",
    "Blue":   "the Blue colour family, the transformers — alchemy, release, deep change",
    "Yellow": "the Yellow colour family, the ripeners — harvest, sweetness, the gift offered freely",
}


def get_tone(tone_number: int) -> dict:
    """Return tone data for a 1..13 number."""
    if not 1 <= tone_number <= 13:
        raise ValueError(f"tone_number must be 1..13, got {tone_number}")
    return GALACTIC_TONES[tone_number - 1]


def get_solar_seal(seal_number: int) -> dict:
    """Return day-sign data for a 1..20 number."""
    if not 1 <= seal_number <= 20:
        raise ValueError(f"seal_number must be 1..20, got {seal_number}")
    return SOLAR_SEALS[seal_number - 1]


def chromatic_family(seal_number: int) -> str:
    """Dreamspell EARTH family key (polar/cardinal/core/signal/gateway)."""
    return _EARTH_BY_SEAL.get(seal_number, "unknown")


def earth_family(seal_number: int) -> str:
    """Dreamspell COLOUR family (Red/White/Blue/Yellow) — legacy name."""
    return _COLOUR_BY_SEAL.get(seal_number, "unknown")
