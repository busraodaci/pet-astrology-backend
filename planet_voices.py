"""
Planet voices — what each natal point represents in a life.

Used by sabian.py and other interpretation modules to translate a generic
symbol into a placement-specific reading. Each planet has:

    domain:    one-word name for "what this point governs"
    metaphor:  the planet's poetic role in a life
    question:  the question this planet is always asking
    expressed: how this planet wants to be lived
"""

PLANET_VOICES = {
    "Sun": {
        "domain":    "essential self",
        "metaphor":  "the central fire of who you are",
        "question":  "Who am I, at my core?",
        "expressed": "shines through what you cannot help but be",
    },
    "Moon": {
        "domain":    "inner life",
        "metaphor":  "the private weather of your heart",
        "question":  "What do I quietly need to feel safe?",
        "expressed": "moves in the rhythms beneath your daily face",
    },
    "Mercury": {
        "domain":    "thought and voice",
        "metaphor":  "the courier of your mind",
        "question":  "How do I think, learn, and put it into words?",
        "expressed": "lives in your conversations, your reading, your writing",
    },
    "Venus": {
        "domain":    "love and value",
        "metaphor":  "the pull of what you find beautiful and worthy",
        "question":  "What do I love, and how do I love it?",
        "expressed": "shows up in your taste, your relationships, your aesthetic",
    },
    "Mars": {
        "domain":    "drive and action",
        "metaphor":  "the fire that gets you out of bed",
        "question":  "Where am I willing to fight for what I want?",
        "expressed": "moves through your courage, anger, desire and effort",
    },
    "Jupiter": {
        "domain":    "growth and meaning",
        "metaphor":  "the wide horizon you reach toward",
        "question":  "Where does my life want to expand?",
        "expressed": "opens through your beliefs, travels, teachers and risks",
    },
    "Saturn": {
        "domain":    "structure and responsibility",
        "metaphor":  "the architect of what you are building",
        "question":  "What am I here to commit to and master?",
        "expressed": "lives in your discipline, your boundaries, the long arc",
    },
    "Uranus": {
        "domain":    "awakening and disruption",
        "metaphor":  "the lightning that breaks old containers",
        "question":  "Where is my authentic self refusing to be tamed?",
        "expressed": "shows up in your sudden insights, rebellions and reinventions",
    },
    "Neptune": {
        "domain":    "dissolution and dreaming",
        "metaphor":  "the ocean that carries spirit, fog and longing",
        "question":  "Where do I dissolve to find what is real?",
        "expressed": "breathes through your art, your prayer, your romance and your escapes",
    },
    "Pluto": {
        "domain":    "transformation and power",
        "metaphor":  "the underworld river of your remaking",
        "question":  "What must I release so that what is true can live?",
        "expressed": "burns in your obsessions, your shadow work, your rebirths",
    },
    "North Node": {
        "domain":    "soul direction",
        "metaphor":  "the compass needle of your becoming",
        "question":  "What growth did I incarnate to embody?",
        "expressed": "feels unfamiliar at first, then unmistakably home",
    },
    "South Node": {
        "domain":    "ancestral inheritance",
        "metaphor":  "what you already know how to do",
        "question":  "What am I done over-relying on?",
        "expressed": "comes easy but secretly drains you when overused",
    },
    "Chiron": {
        "domain":    "the sacred wound",
        "metaphor":  "the place where you were broken open into healing",
        "question":  "What hurt of mine becomes a gift for others?",
        "expressed": "shows up in the help you give from your own healed places",
    },
    "Ascendant": {
        "domain":    "first appearance",
        "metaphor":  "the door of you that strangers walk through first",
        "question":  "What do people meet before they meet me?",
        "expressed": "lives in your body, your style, your initial vibe",
    },
    "Midheaven": {
        "domain":    "public calling",
        "metaphor":  "the high noon of your visible life",
        "question":  "What am I being called to be seen as?",
        "expressed": "shows up in your career, your reputation, your public role",
    },
}


def voice(point: str) -> dict:
    """Return the voice dict for a natal point, with safe fallback."""
    return PLANET_VOICES.get(point, {
        "domain": point.lower(),
        "metaphor": f"your {point.lower()}",
        "question": f"What does my {point.lower()} ask of me?",
        "expressed": "expresses through whatever this point governs in your life",
    })
