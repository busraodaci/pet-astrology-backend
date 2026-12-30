"""
Egyptian Decans data — the 36 'faces' of the zodiac.

Each decan is a 10° slice of the ecliptic, totaling 36 × 10° = 360°.
Originated in ancient Egypt (~2100 BCE) as a star calendar; later
absorbed into Hellenistic astrology and carried into Hermetic /
Picatrix tradition.

Each decan carries:
    • number          (1..36, Aries 1° → Pisces 30°)
    • sign + position (which 10° of which sign)
    • egyptian_name   (best-known transliteration; spellings vary)
    • face            (English archetypal name — the part the deck speaks)
    • ruler           (Chaldean order: Mars, Sun, Venus, Mercury, Moon,
                       Saturn, Jupiter — cycling through the 36)
    • theme           (3-4 sentences describing the energy)
    • shadow          (one-line shadow expression)
    • gift            (one-line gift expression)
    • pet_resonance   (how this decan's energy shows up in pet bonds)

Names (R2-17): ONE published list, used as-is — E. A. Wallis Budge,
The Gods of the Egyptians (1904), vol. 2, pp. 304–308, the decan names in
the zodiacal correspondence given there (Septet / Sopdet = Sirius opens
Cancer, as in the Hellenistic tradition that began the year with Sothis).
Budge's diacritics are dropped for display. 36 distinct names; the earlier
mixed list (duplicates, Sopdet three times) was retired. Neugebauer &
Parker, Egyptian Astronomical Texts III (1969), is the modern scholarly
edition; their transliterations differ in spelling (e.g. spdt, knmt) and
could replace these one-for-one if preferred. Budge (1904) is public domain.
The `face` archetypes, themes and pet texts are this app's own writing,
not ancient doctrine.
"""

# Chaldean order of planetary rulers, cycling through 36 decans.
# Starts at Aries 1st decan = Mars and rotates: Mars, Sun, Venus, Mercury,
# Moon, Saturn, Jupiter — repeat.
CHALDEAN_RULERS = [
    "Mars", "Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter",
]

# 12 signs in canonical order
SIGNS_ORDER = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]


# ─── 36 Decans ────────────────────────────────────────────────────────
# Order: Aries 1, Aries 2, Aries 3, Taurus 1, Taurus 2, ..., Pisces 3.

DECANS = [
    # ── Aries ─────────────────────────────────────────────────────
    {
        "number": 1, "sign": "Aries", "position": 1,
        "egyptian_name": "Khent-kheru",
        "face": "The Pioneer",
        "theme": (
            "The first spark — pure beginning. Where most people hesitate, "
            "the Pioneer steps forward with a courage that is innocent rather "
            "than calculated. They are at home with the unknown and uncomfortable "
            "with the well-trodden."
        ),
        "shadow": "Acts before listening; mistakes impulse for truth.",
        "gift":   "Initiates what no one else dares to begin.",
        "pet_resonance": (
            "Pets sharing this decan often arrive in a person's life precisely "
            "when courage is needed. They will literally lead — into rooms, "
            "onto paths, toward strangers."
        ),
    },
    {
        "number": 2, "sign": "Aries", "position": 2,
        "egyptian_name": "Qet",
        "face": "The Champion",
        "theme": (
            "Confident expression of will. The Pioneer's spark grown into a "
            "flame that warms others. Natural performers, leaders, athletes — "
            "people whose presence makes a room sit up. They radiate self-trust."
        ),
        "shadow": "Mistakes audience for affirmation; performance over presence.",
        "gift":   "Embodies the courage others are still finding.",
        "pet_resonance": (
            "These pets are showy — proud walkers, dramatic stretchers, the "
            "ones that pose. They teach their humans to take up space."
        ),
    },
    {
        "number": 3, "sign": "Aries", "position": 3,
        "egyptian_name": "Sasaqet",
        "face": "The Lover-Warrior",
        "theme": (
            "Where Mars meets Venus. Fierce in love, tender in battle. The "
            "Lover-Warrior fights for what they care about and brings warmth "
            "into hard things. Passionate, sensual, protective."
        ),
        "shadow": "Confuses intensity with intimacy; collateral damage in the name of love.",
        "gift":   "Loves with the whole body; protects without conditions.",
        "pet_resonance": "Fierce loyalty paired with deep affection. Rescuers and snugglers in one.",
    },

    # ── Taurus ────────────────────────────────────────────────────
    {
        "number": 4, "sign": "Taurus", "position": 1,
        "egyptian_name": "Art",
        "face": "The Builder",
        "theme": (
            "Patient, methodical, embodied. The Builder makes things last — "
            "homes, gardens, friendships, careers. They trust slow time. "
            "Where others rush, they shape stone."
        ),
        "shadow": "Stubborn against necessary change; mistakes inertia for stability.",
        "gift":   "Creates what outlasts them.",
        "pet_resonance": "The pet that claims one specific spot and makes it sacred.",
    },
    {
        "number": 5, "sign": "Taurus", "position": 2,
        "egyptian_name": "Khau",
        "face": "The Cultivator",
        "theme": (
            "Tending what the Builder began. The Cultivator nurtures, prunes, "
            "feeds — they read what each thing needs and give it. Often deeply "
            "connected to plants, food, animals, the body."
        ),
        "shadow": "Over-tends; loves a thing into smothering.",
        "gift":   "Grows people, projects, and creatures into their fullness.",
        "pet_resonance": "These pets bloom under attention — and visibly wilt without it.",
    },
    {
        "number": 6, "sign": "Taurus", "position": 3,
        "egyptian_name": "Remen-heru-an-Sah",
        "face": "The Steward",
        "theme": (
            "The disciplined keeper. The Steward holds the lineage, the recipe, "
            "the inherited wisdom. They take responsibility for what was given "
            "to them and pass it on intact. Quiet authority."
        ),
        "shadow": "Hoards out of fear; refuses to release what is finished.",
        "gift":   "Transmits across generations; faithful to what matters.",
        "pet_resonance": "Older souls. Pets who 'feel like' ancestors returning.",
    },

    # ── Gemini ────────────────────────────────────────────────────
    {
        "number": 7, "sign": "Gemini", "position": 1,
        "egyptian_name": "Mestcher-Sah",
        "face": "The Messenger",
        "theme": (
            "The bridge between worlds. The Messenger carries information, "
            "words, signals — they see connections others miss and translate "
            "them. Witty, curious, in motion."
        ),
        "shadow": "Trades depth for breadth; never settles long enough to integrate.",
        "gift":   "Translates across languages — literal, emotional, cosmic.",
        "pet_resonance": "Vocal, expressive pets. Cats that hold conversations; dogs that 'tell stories'.",
    },
    {
        "number": 8, "sign": "Gemini", "position": 2,
        "egyptian_name": "Remen-kher-Sah",
        "face": "The Twin",
        "theme": (
            "Embodiment of polarity. The Twin holds both sides — light and "
            "shadow, mind and feeling, inside and outside — without choosing. "
            "Comfortable with paradox; suspicious of forced clarity."
        ),
        "shadow": "Splits; presents one face to one person, another to another.",
        "gift":   "Sees through false dichotomies; bridges what others polarise.",
        "pet_resonance": "Pets with two distinct moods or 'modes'. Often paired companions.",
    },
    {
        "number": 9, "sign": "Gemini", "position": 3,
        "egyptian_name": "A-Sah",
        "face": "The Witness",
        "theme": (
            "The neutral observer. The Witness sees without taking sides, "
            "names without judging. A natural listener, journalist, therapist. "
            "Their attention itself is a gift."
        ),
        "shadow": "Observes from a safe distance; avoids being seen back.",
        "gift":   "Attention so clear that others find themselves in its mirror.",
        "pet_resonance": "The pet who watches. The one whose gaze undoes you.",
    },

    # ── Cancer ────────────────────────────────────────────────────
    {
        "number": 10, "sign": "Cancer", "position": 1,
        "egyptian_name": "Septet (Sopdet)",
        "face": "The Mother",
        "theme": (
            "Primal nourishment. The Mother feeds — bodies, hearts, projects. "
            "They make safety, hold space, remember everyone's birthday. The "
            "original sanctuary."
        ),
        "shadow": "Gives until empty; expects gratitude as currency.",
        "gift":   "Creates the safety in which other beings can become themselves.",
        "pet_resonance": "Pets who 'mother' their humans — bringing offerings, keeping watch, offering comfort.",
    },
    {
        "number": 11, "sign": "Cancer", "position": 2,
        "egyptian_name": "Tepa-Kenmut",
        "face": "The Vessel",
        "theme": (
            "Container of feeling. The Vessel holds emotion — their own and "
            "others' — without spilling. They are the friend others come to "
            "in crisis, the room where things get processed."
        ),
        "shadow": "Holds too much; becomes a sponge that never wrings out.",
        "gift":   "Transmutes others' pain by simply containing it.",
        "pet_resonance": "Sensitive pets; absorb their human's mood like weather.",
    },
    {
        "number": 12, "sign": "Cancer", "position": 3,
        "egyptian_name": "Kenmut",
        "face": "The Tide",
        "theme": (
            "The rhythm of feeling. The Tide moves in cycles — coming close, "
            "drawing back, returning. Their inner weather is honest, never "
            "manufactured. They teach others the wisdom of cycles."
        ),
        "shadow": "Mistakes mood for personality; rides waves into spirals.",
        "gift":   "Lives by inner rhythm rather than outer schedule.",
        "pet_resonance": "Pets with strong daily/seasonal rhythms. The ones who teach you nap time.",
    },

    # ── Leo ───────────────────────────────────────────────────────
    {
        "number": 13, "sign": "Leo", "position": 1,
        "egyptian_name": "Kher-khept-Kenmut",
        "face": "The Sovereign",
        "theme": (
            "Self-rule. The Sovereign answers only to their own inner authority. "
            "Not arrogant — actually responsible. They know what they're for "
            "and live accordingly. Magnetic without effort."
        ),
        "shadow": "Mistakes control for sovereignty; rules where they should witness.",
        "gift":   "Embodies authority that doesn't need to be granted.",
        "pet_resonance": "Pets who choose their human, not the other way around.",
    },
    {
        "number": 14, "sign": "Leo", "position": 2,
        "egyptian_name": "Ha-tchat",
        "face": "The Radiant",
        "theme": (
            "Generous shine. The Radiant lights up rooms because they don't "
            "hold back. Their joy is contagious. They give credit easily, "
            "share spotlight, lift others into their own warmth."
        ),
        "shadow": "Performs warmth instead of feeling it; runs on validation.",
        "gift":   "Permission for others to also shine.",
        "pet_resonance": "The pet everyone meets at parties. Charisma in fur.",
    },
    {
        "number": 15, "sign": "Leo", "position": 3,
        "egyptian_name": "Pehui-tchat",
        "face": "The Player",
        "theme": (
            "Sacred play. The Player remembers the game. They make creative "
            "fire from anything — boredom, grief, joy, problems. Imagination "
            "as native medium."
        ),
        "shadow": "Avoids depth via constant performance; tires others out.",
        "gift":   "Reminds the world that joy is not optional.",
        "pet_resonance": "The puppy that never quite grew up. Toys, zoomies, mischief.",
    },

    # ── Virgo ─────────────────────────────────────────────────────
    {
        "number": 16, "sign": "Virgo", "position": 1,
        "egyptian_name": "Themat-hert",
        "face": "The Analyst",
        "theme": (
            "Precision attention. The Analyst notices what most miss — "
            "patterns, details, small wrongs and small rights. Often quietly "
            "behind the scenes making things actually work."
        ),
        "shadow": "Critical for criticism's sake; sees flaws faster than gifts.",
        "gift":   "Attention that finds the fix before the breakage.",
        "pet_resonance": "Pets who notice EVERYTHING — every change in routine, every new smell.",
    },
    {
        "number": 17, "sign": "Virgo", "position": 2,
        "egyptian_name": "Themat-khert",
        "face": "The Healer",
        "theme": (
            "Loving attention to the small daily things. The Healer mends — "
            "homes, habits, friendships, broken systems. They believe in the small daily act and "
            "the long arc of repair."
        ),
        "shadow": "Identifies as savior; needs the broken to feel useful.",
        "gift":   "Restores what others have written off.",
        "pet_resonance": "Pets drawn to caregivers; comfort animals; the pets that 'know'.",
    },
    {
        "number": 18, "sign": "Virgo", "position": 3,
        "egyptian_name": "Ustha",
        "face": "The Seer",
        "theme": (
            "Pattern recognition at its most refined. The Seer reads the field — "
            "social, energetic, systemic — and names what's actually happening. "
            "Not psychic, just unusually accurate."
        ),
        "shadow": "Sees so clearly they isolate; loneliness of the analytical mind.",
        "gift":   "Tells the truth that everyone already half-felt.",
        "pet_resonance": "Pets who 'know things' — alert to visitors, weather, the mood of the house.",
    },

    # ── Libra ─────────────────────────────────────────────────────
    {
        "number": 19, "sign": "Libra", "position": 1,
        "egyptian_name": "Bekatha",
        "face": "The Diplomat",
        "theme": (
            "Smoothing the divide. The Diplomat reads the room and finds "
            "the words that let opposing parties hear each other. Charm in "
            "service of actual connection."
        ),
        "shadow": "Avoids conflict to the point of betraying their own truth.",
        "gift":   "Builds bridges where others see only walls.",
        "pet_resonance": "Peace-keeper pets. Mediates between household members.",
    },
    {
        "number": 20, "sign": "Libra", "position": 2,
        "egyptian_name": "Tepa-khentet",
        "face": "The Mirror",
        "theme": (
            "Reflection of the other. The Mirror shows people who they actually "
            "are — sometimes accidentally, sometimes deliberately. Relationships "
            "are their primary classroom."
        ),
        "shadow": "Becomes whoever they're with; loses the original self.",
        "gift":   "In their presence, others meet themselves more fully.",
        "pet_resonance": "Pets who reflect their owner's mood with uncanny precision.",
    },
    {
        "number": 21, "sign": "Libra", "position": 3,
        "egyptian_name": "Khentet-hert",
        "face": "The Mediator",
        "theme": (
            "Wider truth. The Mediator zooms out until both sides are visible "
            "from above — and the conflict reveals itself as a smaller version "
            "of a bigger pattern. Wise without preaching."
        ),
        "shadow": "Gives the right answer to questions no one asked.",
        "gift":   "Holds the whole picture.",
        "pet_resonance": "Calm in chaos. The pet that lowers the temperature of a room.",
    },

    # ── Scorpio ───────────────────────────────────────────────────
    {
        "number": 22, "sign": "Scorpio", "position": 1,
        "egyptian_name": "Khentet-khert",
        "face": "The Diver",
        "theme": (
            "The descent into depth. The Diver does not stop at surface; they "
            "follow the question down. Comfortable with shadow, secrets, the "
            "uncomfortable real."
        ),
        "shadow": "Mistakes intensity for truth; addicted to the depths.",
        "gift":   "Brings back from the bottom what others won't fetch.",
        "pet_resonance": "Pets who hold their humans' grief. Often arrive in dark seasons.",
    },
    {
        "number": 23, "sign": "Scorpio", "position": 2,
        "egyptian_name": "Themes-en-khentet",
        "face": "The Alchemist",
        "theme": (
            "Transformation as native medium. The Alchemist turns one thing "
            "into another — pain into art, anger into action, grief into wisdom. "
            "Their suffering is rarely wasted."
        ),
        "shadow": "Romanticizes suffering; mistakes pain for meaning.",
        "gift":   "Models that change is possible at any depth.",
        "pet_resonance": "Pets adopted from rescue or hardship who become beacons.",
    },
    {
        "number": 24, "sign": "Scorpio", "position": 3,
        "egyptian_name": "Sapt-khennu",
        "face": "The Phoenix",
        "theme": (
            "Endings and renewals. The Phoenix has let go many times in one "
            "life — of old selves, old loves, old certainties. Each ending made "
            "them more themselves. They no longer fear endings."
        ),
        "shadow": "Burns bridges as ritual; keeps starting over.",
        "gift":   "Lives proof that endings are doorways.",
        "pet_resonance": "Pets who outlived a major chapter and witnessed the rebirth.",
    },

    # ── Sagittarius ───────────────────────────────────────────────
    {
        "number": 25, "sign": "Sagittarius", "position": 1,
        "egyptian_name": "Her-ab-uaa",
        "face": "The Archer",
        "theme": (
            "Aimed wisdom. The Archer's questions are always pointed — they "
            "ask what no one else dares, and the question itself moves things. "
            "Curious without being shallow."
        ),
        "shadow": "Aims and forgets to follow through; loves the question, not the work.",
        "gift":   "The right question at the right time.",
        "pet_resonance": "Pets who pull at the leash, eager toward horizons.",
    },
    {
        "number": 26, "sign": "Sagittarius", "position": 2,
        "egyptian_name": "Shesmu",
        "face": "The Pilgrim",
        "theme": (
            "Journey of meaning. The Pilgrim seeks — across cultures, books, "
            "teachers, mountains. They believe truth is found by going. Often "
            "moves countries, traditions, identities."
        ),
        "shadow": "Always going; never arrives; mistakes restlessness for path.",
        "gift":   "Returns from the journey changed and useful to others.",
        "pet_resonance": "The road-trip pet. Adapts anywhere.",
    },
    {
        "number": 27, "sign": "Sagittarius", "position": 3,
        "egyptian_name": "Kenmu",
        "face": "The Teacher",
        "theme": (
            "Disciplined truth. The Teacher has done the journey and now "
            "transmits. Not a guru — a guide. They explain hard things "
            "without making them easy."
        ),
        "shadow": "Teaches when listening would serve better; certainty becomes prison.",
        "gift":   "Their words land because their lives back them up.",
        "pet_resonance": "Old-soul pets. Ones who 'school' their humans.",
    },

    # ── Capricorn ─────────────────────────────────────────────────
    {
        "number": 28, "sign": "Capricorn", "position": 1,
        "egyptian_name": "Semtet",
        "face": "The Architect",
        "theme": (
            "Vision into form. The Architect designs — buildings, businesses, "
            "lives, futures. They think in decades. What looks like ambition "
            "is actually devotion to a long arc."
        ),
        "shadow": "Builds the wrong castle perfectly; forgets to check the foundation.",
        "gift":   "Realises what others only sketched.",
        "pet_resonance": "The reliable pet. Predictable, steady, the foundation of routines.",
    },
    {
        "number": 29, "sign": "Capricorn", "position": 2,
        "egyptian_name": "Tepa-semt",
        "face": "The Mountain",
        "theme": (
            "Endurance. The Mountain stays. Through storms, seasons and changes. "
            "Their slowness is not laziness — it is geology. What they "
            "decide to be, they become permanently."
        ),
        "shadow": "Refuses to bend; turns to stone where flow was needed.",
        "gift":   "A presence others can lean on without warning.",
        "pet_resonance": "The pet who survived everything and is still there.",
    },
    {
        "number": 30, "sign": "Capricorn", "position": 3,
        "egyptian_name": "Sert",
        "face": "The Elder",
        "theme": (
            "Sovereign wisdom earned the long way. The Elder has been broken, "
            "rebuilt, and broken again — and now offers what they know without "
            "needing it received. Authority without anxiety."
        ),
        "shadow": "Gatekeeper of what they paid for; refuses to let others find shortcuts.",
        "gift":   "Permission to age, fail, and rise again.",
        "pet_resonance": "Senior pets. The ones whose silence teaches more than chatter could.",
    },

    # ── Aquarius ──────────────────────────────────────────────────
    {
        "number": 31, "sign": "Aquarius", "position": 1,
        "egyptian_name": "Sasa-sert",
        "face": "The Visionary",
        "theme": (
            "Beauty of the new. The Visionary sees what is possible long "
            "before it is plausible. Dismissed in their time, vindicated later. "
            "They tune into a frequency most aren't picking up yet."
        ),
        "shadow": "Lives in the future at the cost of the present; isolates.",
        "gift":   "Pulls forward what was waiting to arrive.",
        "pet_resonance": "Quirky pets. Unusual breeds, eccentric behaviors, unique souls.",
    },
    {
        "number": 32, "sign": "Aquarius", "position": 2,
        "egyptian_name": "Kher-khept-sert",
        "face": "The Liberator",
        "theme": (
            "Breaking patterns. The Liberator notices the unspoken cage and "
            "names it. Not rebellion — clear seeing. They free others by "
            "refusing to participate in what is unjust."
        ),
        "shadow": "Breaks things and walks away; mistakes disruption for liberation.",
        "gift":   "Permission for others to also leave the cage.",
        "pet_resonance": "Independent pets. Ones who refuse to be 'trained' but train you.",
    },
    {
        "number": 33, "sign": "Aquarius", "position": 3,
        "egyptian_name": "Khukhu",
        "face": "The Oracle",
        "theme": (
            "Collective dream. The Oracle picks up what the group is feeling "
            "before the group does. They speak for the unconscious of the room. "
            "Often artists, healers, or mystics."
        ),
        "shadow": "Channels constantly; can't tell their own thoughts from the room's.",
        "gift":   "Says the thing that lets the field shift.",
        "pet_resonance": "Pets who 'know' before things happen — visitors, storms, a change in the mood of the house.",
    },

    # ── Pisces ────────────────────────────────────────────────────
    {
        "number": 34, "sign": "Pisces", "position": 1,
        "egyptian_name": "Baba",
        "face": "The Mystic",
        "theme": (
            "Disciplined surrender. The Mystic dissolves the small self in "
            "service of something larger. Prayer, art, devotion, deep "
            "presence. Their depth is not chaos — it is practice."
        ),
        "shadow": "Dissolves into others; loses the boundary that protects the gift.",
        "gift":   "Touches the sacred and makes it ordinary.",
        "pet_resonance": "Pets who feel like beings of light. Quiet, devotional, soothing.",
    },
    {
        "number": 35, "sign": "Pisces", "position": 2,
        "egyptian_name": "Khent-heru",
        "face": "The Compassionate",
        "theme": (
            "Ocean of feeling. The Compassionate holds everyone's pain in "
            "their own body and somehow does not break. They love what is "
            "hard to love. Their tenderness is a force."
        ),
        "shadow": "Drowns in others' pain; mistakes empathy for action.",
        "gift":   "Holds the unholdable.",
        "pet_resonance": "Pets who comfort the inconsolable. Therapy animals incarnate.",
    },
    {
        "number": 36, "sign": "Pisces", "position": 3,
        "egyptian_name": "Her-ab-khentu",
        "face": "The Dreamer",
        "theme": (
            "Passionate vision. The Dreamer brings back from sleep, trance, "
            "imagination what is needed in the world. They carry dreams "
            "literally — for themselves, for others, for the collective."
        ),
        "shadow": "Lives in dreams instead of building them; habitual escape.",
        "gift":   "Plants seeds in the soil of imagination.",
        "pet_resonance": "Sleepy, soft pets. The ones whose dreams seem to spill out.",
    },
]


# ─── Helper accessors ───────────────────────────────────────────────

def decan_index_for_longitude(longitude: float) -> int:
    """Ecliptic longitude (0..360) → 1..36 decan number."""
    lon = longitude % 360
    return int(lon // 10) + 1


def get_decan_by_number(n: int) -> dict:
    if not 1 <= n <= 36:
        raise ValueError(f"decan number must be 1..36, got {n}")
    from i18n import current_lang
    from locales import localized
    return localized(DECANS, "egyptian_data", "DECANS", current_lang())[n - 1]


def chaldean_ruler_for_decan(n: int) -> str:
    """Mars/Sun/Venus/Mercury/Moon/Saturn/Jupiter cycling, starting at Aries 1."""
    if not 1 <= n <= 36:
        raise ValueError(f"decan number must be 1..36, got {n}")
    return CHALDEAN_RULERS[(n - 1) % 7]
