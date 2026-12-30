"""
Planet × Sign interpretations — 144 entries.

The "HOW" axis of natal chart interpretation. Each entry captures the
psychology of a planet expressed through a sign's medium. Combined with
planet × house (the "WHERE" axis) at render time.

Style: 2-3 sentences, plus 3-5 keyword tags. Voice is consciousness-aware
(growth-edge framing, not deterministic).
"""

from typing import Dict

from i18n import current_lang
from locales import localized
import natal_i18n as nl


# Indexed as [planet][sign]
INTERPRETATIONS: Dict[str, Dict[str, Dict]] = {

    # ═══ SUN — essential identity, core fire ═══════════════════════════
    "Sun": {
        "Aries": {
            "title": "Sun in Aries",
            "text": "Identity expressed as raw initiation. You shine when you're starting things — first to step, first to speak, first to risk. The growth edge is learning when to also stay.",
            "keywords": ["pioneer", "courage", "directness", "self-starter"],
        },
        "Taurus": {
            "title": "Sun in Taurus",
            "text": "Identity rooted in the body, the senses, and what lasts. You shine when you build slowly and well — gardens, voices, homes, stable presence. Let what is yours be enough; refusing to be rushed is part of your gift.",
            "keywords": ["embodied", "patient", "sensual", "reliable"],
        },
        "Gemini": {
            "title": "Sun in Gemini",
            "text": "Identity built from curiosity and conversation. You shine through agility — translating worlds, holding multiple truths, connecting people who would not otherwise meet. The work is choosing depth alongside the breadth.",
            "keywords": ["curious", "verbal", "versatile", "connector"],
        },
        "Cancer": {
            "title": "Sun in Cancer",
            "text": "Identity built around belonging, memory, and care. You shine when you make people feel safe — the home you create, the food you cook, the way you remember everyone's birthday. Protective shell hides a tender core.",
            "keywords": ["nurturing", "intuitive", "protective", "sentimental"],
        },
        "Leo": {
            "title": "Sun in Leo",
            "text": "Identity expressed as warm radiance. You shine when you're seen and when you generously make others feel seen. The work is letting your light come from within, not from applause.",
            "keywords": ["radiant", "generous", "creative", "noble"],
        },
        "Virgo": {
            "title": "Sun in Virgo",
            "text": "Identity refined through service and precision. You shine in the small daily acts done well — the email that arrived in time, the body fed thoughtfully. The growth edge is letting yourself be loved before perfecting.",
            "keywords": ["devoted", "meticulous", "modest", "useful"],
        },
        "Libra": {
            "title": "Sun in Libra",
            "text": "Identity formed in the field between people. You shine through grace, fairness, and the capacity to hold both sides. The work is having a self even when alone — choosing your own preference before reading the room.",
            "keywords": ["diplomatic", "aesthetic", "fair", "relational"],
        },
        "Scorpio": {
            "title": "Sun in Scorpio",
            "text": "Identity forged through depth and transformation. You shine where most people look away — taboos, intensities, the underbelly of things. Power comes from learning what to release; loyalty is your sacred bond.",
            "keywords": ["intense", "perceptive", "transformative", "loyal"],
        },
        "Sagittarius": {
            "title": "Sun in Sagittarius",
            "text": "Identity oriented toward meaning and horizon. You shine through journeys — physical, intellectual, spiritual — and through the truth-telling that follows. The work is staying long enough to integrate, not just keep moving.",
            "keywords": ["seeker", "honest", "expansive", "philosophical"],
        },
        "Capricorn": {
            "title": "Sun in Capricorn",
            "text": "Identity built across long arcs of effort. You shine through what you patiently construct — careers, families, traditions worth keeping. The growth edge is letting joy and tenderness be part of the build.",
            "keywords": ["disciplined", "ambitious", "steady", "responsible"],
        },
        "Aquarius": {
            "title": "Sun in Aquarius",
            "text": "Identity organised around vision and the collective. You shine when you see what isn't here yet and pull it forward — sometimes ahead of your time. The work is staying connected to your own heart while serving the larger field.",
            "keywords": ["visionary", "humanitarian", "independent", "innovative"],
        },
        "Pisces": {
            "title": "Sun in Pisces",
            "text": "Identity dissolves into the larger sea — and somehow stays itself. You shine through compassion, art, and the porousness that lets you feel others fully. The work is keeping a boundary firm enough to remain.",
            "keywords": ["compassionate", "imaginative", "spiritual", "porous"],
        },
    },

    # ═══ MOON — inner life, emotional weather ══════════════════════════
    "Moon": {
        "Aries": {
            "title": "Moon in Aries",
            "text": "You feel things fast and process them through action. Emotional safety comes from being able to move; sitting with feelings is a learned skill. The gift: courage that surprises others; quick recovery from blow.",
            "keywords": ["impulsive feeling", "quick to anger, quick to forgive", "needs autonomy"],
        },
        "Taurus": {
            "title": "Moon in Taurus",
            "text": "You feel safest in body — fed, warm, in a place you know. Stability is a need, not a luxury. The shadow: change feels personal even when it isn't.",
            "keywords": ["grounded", "loyal", "comfort-seeking", "slow to shift"],
        },
        "Gemini": {
            "title": "Moon in Gemini",
            "text": "You process feeling by talking it through, sometimes before you know what you feel. Multiple emotional currents live in you at once; this is not fickle, just busy. Reading and writing are emotional self-care.",
            "keywords": ["verbal feeler", "curious", "needs variety", "talks to think"],
        },
        "Cancer": {
            "title": "Moon in Cancer",
            "text": "Moon at home. Feelings are tidal — strong, recurring, deeply remembered. You hold others' emotions easily; the lifelong work is knowing which feelings are yours and which you absorbed.",
            "keywords": ["empathic", "tidal", "memory-rich", "nurturing"],
        },
        "Leo": {
            "title": "Moon in Leo",
            "text": "You feel warmly, dramatically, generously. Emotional safety comes from being seen and loved out loud. The shadow: needing reassurance can hide what you actually feel underneath.",
            "keywords": ["warm-hearted", "loyal", "needs recognition", "playful"],
        },
        "Virgo": {
            "title": "Moon in Virgo",
            "text": "You feel through analysis — emotions become questions to be solved. Safety comes from order and being useful. The growth edge: feelings don't always need fixing; sometimes they just need company.",
            "keywords": ["analytical heart", "self-improving", "service-oriented", "modest"],
        },
        "Libra": {
            "title": "Moon in Libra",
            "text": "Your inner weather depends on the room. Conflict feels like bad weather; harmony feels like home. The work is having a separate emotional life from the people you're trying to please.",
            "keywords": ["relational", "peace-seeking", "fair", "people-attuned"],
        },
        "Scorpio": {
            "title": "Moon in Scorpio",
            "text": "You feel deeply and don't bother with the shallow end. Emotional intensity is your native medium — others may experience you as too much, but you are accurate. Trust is sacred and slow.",
            "keywords": ["intense", "loyal", "private", "transformative"],
        },
        "Sagittarius": {
            "title": "Moon in Sagittarius",
            "text": "You need emotional space to roam. Feelings stabilise through movement, learning, big-picture meaning. The shadow: discomfort gets reframed as 'I just need to travel' a little too often.",
            "keywords": ["restless heart", "philosophical", "freedom-loving", "honest"],
        },
        "Capricorn": {
            "title": "Moon in Capricorn",
            "text": "You feel through duty and structure. Emotions are real but not in charge — competence is your security blanket. The lifelong work is letting yourself be cared for, not just being the caretaker.",
            "keywords": ["composed", "responsible", "self-contained", "loyal"],
        },
        "Aquarius": {
            "title": "Moon in Aquarius",
            "text": "You feel a step removed, observing your own emotions from a distance. This is not coldness — it's a survival adaptation that became a gift. The growth edge: letting yourself be in messy feeling, not just understand it.",
            "keywords": ["detached", "humanitarian", "unconventional", "objective"],
        },
        "Pisces": {
            "title": "Moon in Pisces",
            "text": "You feel everything — yours, theirs, the room's, the planet's. Boundaries are a learned skill, not a given. The gift: an emotional intelligence that can heal what it touches.",
            "keywords": ["empathic", "imaginative", "spiritual", "boundary-permeable"],
        },
    },

    # ═══ MERCURY — thought, voice, learning ════════════════════════════
    "Mercury": {
        "Aries": {
            "title": "Mercury in Aries",
            "text": "You think fast and speak first. Direct, sometimes blunt, always alive. The shadow: speaking before listening; the gift: breaking through circular conversations with one clean sentence.",
            "keywords": ["direct", "quick", "decisive", "pioneer-mind"],
        },
        "Taurus": {
            "title": "Mercury in Taurus",
            "text": "You think slowly, deliberately, and once you arrive somewhere you stay. Words are weighed before spoken. Others underestimate the depth here — they shouldn't.",
            "keywords": ["deliberate", "practical", "stable", "sensory thinker"],
        },
        "Gemini": {
            "title": "Mercury in Gemini",
            "text": "Mercury at home. The mind is wired for connection — it sees patterns across topics, languages, disciplines. The growth edge: settling into one thing long enough to fully know it.",
            "keywords": ["versatile", "witty", "curious", "verbal"],
        },
        "Cancer": {
            "title": "Mercury in Cancer",
            "text": "You think through feeling. Memory shapes thought; you remember conversations word for word. Communication is intimate, image-rich, often told as story.",
            "keywords": ["intuitive thinker", "sentimental", "image-rich", "storyteller"],
        },
        "Leo": {
            "title": "Mercury in Leo",
            "text": "You think with style and warmth. Ideas are dramatic, narrative, performed — even small explanations have shape. The shadow: certainty that overshoots; the gift: making the listener feel addressed personally.",
            "keywords": ["expressive", "creative", "confident", "performer"],
        },
        "Virgo": {
            "title": "Mercury in Virgo",
            "text": "Mercury at home. Precision is native — the mind sees flaws and fixes before others notice. The growth edge: letting the perfect sentence be unsaid in favor of the true one.",
            "keywords": ["precise", "analytical", "discerning", "language-careful"],
        },
        "Libra": {
            "title": "Mercury in Libra",
            "text": "You think in pairs and balances — every position has its counter, every argument its mirror. Diplomatic by default. The work is choosing a side when it actually matters.",
            "keywords": ["diplomatic", "fair-minded", "harmonising", "two-sided"],
        },
        "Scorpio": {
            "title": "Mercury in Scorpio",
            "text": "You think in undercurrents — what's said is read against what wasn't said. Investigative, penetrating, sometimes intimidating. Words feel weaponized when you're hurt.",
            "keywords": ["investigative", "deep", "secretive", "incisive"],
        },
        "Sagittarius": {
            "title": "Mercury in Sagittarius",
            "text": "You think in vistas and big arcs. Detail bores you; meaning thrills you. The growth edge: footnotes matter; truth lives in the precise as well as the panoramic.",
            "keywords": ["philosophical", "honest", "visionary", "broad-stroke"],
        },
        "Capricorn": {
            "title": "Mercury in Capricorn",
            "text": "You think in long timelines and concrete steps. Words are tools — used when needed, not for decoration. Authority comes naturally, sometimes too quickly.",
            "keywords": ["strategic", "structured", "practical", "authoritative"],
        },
        "Aquarius": {
            "title": "Mercury in Aquarius",
            "text": "You think in systems and across them. Ideas come fast and often ahead of consensus. The shadow: certainty about being misunderstood; the gift: pulling future thought into the present.",
            "keywords": ["systemic", "innovative", "objective", "ahead-of-time"],
        },
        "Pisces": {
            "title": "Mercury in Pisces",
            "text": "You think in images, dreams, and oceans of association. Logical proofs feel beside the point. The work is translating what you intuit into language others can follow.",
            "keywords": ["imaginative", "intuitive", "image-thinker", "poetic"],
        },
    },

    # ═══ VENUS — love, beauty, value ════════════════════════════════════
    "Venus": {
        "Aries": {
            "title": "Venus in Aries",
            "text": "You love directly, eagerly, sometimes recklessly. Pursuit is part of pleasure; reciprocity learned later. Beauty is bold — primary colours, first kisses, bold lines.",
            "keywords": ["direct love", "passionate", "spontaneous", "pioneer in love"],
        },
        "Taurus": {
            "title": "Venus in Taurus",
            "text": "Venus at home. Love through the senses — touch, taste, presence, slow time. You are loyal because real intimacy takes years to build. Beauty: tactile, natural, unhurried.",
            "keywords": ["sensual", "loyal", "patient", "rooted love"],
        },
        "Gemini": {
            "title": "Venus in Gemini",
            "text": "You love through curiosity and conversation. The mind is the erotic organ; pillow talk is foreplay. The growth edge: depth survives only when you stop scanning for the next interesting thing.",
            "keywords": ["curious love", "playful", "communicative", "intellectual chemistry"],
        },
        "Cancer": {
            "title": "Venus in Cancer",
            "text": "You love by nourishing — feeding, holding, remembering. Tenderness is not optional. The shadow: confusing care with control, or staying too long in someone you've outgrown.",
            "keywords": ["nurturing love", "sentimental", "homemaker", "loyal"],
        },
        "Leo": {
            "title": "Venus in Leo",
            "text": "You love generously and want to be loved out loud. Romance is theatre, in the best sense — gestures matter. Beauty: dramatic, warm, golden, unembarrassed.",
            "keywords": ["dramatic love", "generous", "loyal", "expressive"],
        },
        "Virgo": {
            "title": "Venus in Virgo",
            "text": "You love through small acts of care — the noticed detail, the brought tea, the remembered preference. The shadow: criticism leaks into love; the gift: devotion that quietly outlasts noise.",
            "keywords": ["devoted", "service-love", "discerning", "modest"],
        },
        "Libra": {
            "title": "Venus in Libra",
            "text": "Venus at home. Love expressed as art — relationships shaped with grace, attention, beauty. The work is loving from your own centre, not from the wish to keep peace.",
            "keywords": ["graceful love", "harmonising", "aesthetic", "partnership-oriented"],
        },
        "Scorpio": {
            "title": "Venus in Scorpio",
            "text": "You love at the depths or not at all. Intensity is not optional. Trust is sacred; betrayal is permanent. Beauty: dark, mysterious, alive.",
            "keywords": ["intense love", "loyal", "transformative", "all-or-nothing"],
        },
        "Sagittarius": {
            "title": "Venus in Sagittarius",
            "text": "You love freedom alongside the beloved — the relationship that lets you keep growing. Long-distance, cross-cultural, philosophical love resonates. The growth edge: staying past the easy phase.",
            "keywords": ["freedom-loving", "adventurous", "honest", "expansive"],
        },
        "Capricorn": {
            "title": "Venus in Capricorn",
            "text": "You love through commitment and the long view. You take love seriously; first dates are often interviews. The work is allowing yourself softness inside the structure.",
            "keywords": ["committed", "mature love", "loyal", "achieving"],
        },
        "Aquarius": {
            "title": "Venus in Aquarius",
            "text": "You love through friendship first — partners are companions before lovers. Unconventional bonds, open structures, ideas of connection appeal. The work is staying in the warmth, not just the concept.",
            "keywords": ["friendship-love", "unconventional", "humanitarian", "free"],
        },
        "Pisces": {
            "title": "Venus in Pisces",
            "text": "Venus exalted. You love mystically — the beloved is also a doorway to the divine. Beauty dissolves you. The shadow: idealisation that misses the actual person; the gift: love that heals what it touches.",
            "keywords": ["mystical love", "compassionate", "romantic", "boundary-permeable"],
        },
    },

    # ═══ MARS — drive, action, desire ═══════════════════════════════════
    "Mars": {
        "Aries": {
            "title": "Mars in Aries",
            "text": "Mars at home. Action native — you move first and ask later. Anger arrives clean and clears fast. The growth edge: choosing your battles instead of fighting all available battles.",
            "keywords": ["pioneer action", "direct", "courageous", "fast"],
        },
        "Taurus": {
            "title": "Mars in Taurus",
            "text": "You act slowly and finish. Stamina over speed. Anger smoulders rather than flares — but once aimed, doesn't unbend. The work is starting before you feel ready.",
            "keywords": ["enduring", "deliberate", "stubborn", "embodied force"],
        },
        "Gemini": {
            "title": "Mars in Gemini",
            "text": "You act through words. The pen, the argument, the well-placed call. Energy moves between projects; commitment to one is the discipline. Verbal sparring counts as exercise.",
            "keywords": ["verbal action", "agile", "multitasker", "rhetorical"],
        },
        "Cancer": {
            "title": "Mars in Cancer",
            "text": "You act sideways — through care, indirect influence, protecting what you love. Anger comes out as tears, withdrawal, or fierce defence of family. The work is direct asks.",
            "keywords": ["protective force", "indirect", "tenacious", "moody fighter"],
        },
        "Leo": {
            "title": "Mars in Leo",
            "text": "You act with theatrical force — public, warm, hard to ignore. Pride drives effort; recognition fuels stamina. The shadow: ego mistaken for purpose; the gift: leadership that warms a room.",
            "keywords": ["dramatic action", "creative", "loyal warrior", "proud"],
        },
        "Virgo": {
            "title": "Mars in Virgo",
            "text": "You act through precision and small-scale mastery. Anger arrives as critique. Effort is sustained, methodical, perfectionist. The work is finishing before perfect.",
            "keywords": ["precise action", "service-driven", "skilled", "discerning fighter"],
        },
        "Libra": {
            "title": "Mars in Libra",
            "text": "You act in service of fairness and partnership. Conflict gets diplomatic before it gets physical. The shadow: passive-aggression when direct conflict felt unsafe; the gift: bringing balance to broken systems.",
            "keywords": ["fair fight", "diplomatic action", "partnership-driven", "indirect"],
        },
        "Scorpio": {
            "title": "Mars in Scorpio",
            "text": "Mars at home (traditional). You act with concentrated, transformative force. Underneath, controlled anger that goes deep when it goes. Sex, power, transformation — your native ground.",
            "keywords": ["intense action", "strategic", "passionate", "transformative force"],
        },
        "Sagittarius": {
            "title": "Mars in Sagittarius",
            "text": "You act in pursuit of meaning. Crusades, journeys, big projects of belief. Energy moves toward horizons. The growth edge: completing the journey, not just starting another.",
            "keywords": ["adventurer's drive", "honest", "philosophical", "wide-ranging"],
        },
        "Capricorn": {
            "title": "Mars in Capricorn",
            "text": "Mars exalted. Action perfectly disciplined — long-range strategy, patient execution, ambition that doesn't blink. Anger cold and methodical. The work is letting humanity into the plan.",
            "keywords": ["strategic action", "disciplined", "ambitious", "enduring"],
        },
        "Aquarius": {
            "title": "Mars in Aquarius",
            "text": "You act for the collective and against unjust structure. Reform is your fight. Anger comes detached, principled, often sudden. The work is staying with one cause long enough to win it.",
            "keywords": ["humanitarian action", "rebellious", "principled", "innovative"],
        },
        "Pisces": {
            "title": "Mars in Pisces",
            "text": "You act through imagination and indirect channels. Direct confrontation feels coarse; you'd rather flow around. The shadow: action delayed by mood; the gift: art and healing that change the field.",
            "keywords": ["imaginative action", "compassionate", "elusive", "artistic drive"],
        },
    },

    # ═══ JUPITER — growth, meaning, expansion ══════════════════════════
    "Jupiter": {
        "Aries": {
            "title": "Jupiter in Aries",
            "text": "You grow through bold initiative and risk. Faith expands when you take the leap. Excess shows as recklessness, but the gift is enthusiasm that gets things started.",
            "keywords": ["pioneering growth", "courageous faith", "leadership"],
        },
        "Taurus": {
            "title": "Jupiter in Taurus",
            "text": "You grow through what you can touch — abundance, beauty, slow accumulation. Faith comes from material steadiness. The shadow is excess and stubbornness; the gift is generous, embodied prosperity.",
            "keywords": ["abundant", "embodied faith", "resourceful"],
        },
        "Gemini": {
            "title": "Jupiter in Gemini",
            "text": "You grow through learning and conversation. Faith expands across many channels at once. The work is depth — wisdom is more than information collected.",
            "keywords": ["learning growth", "verbal", "polymath"],
        },
        "Cancer": {
            "title": "Jupiter in Cancer",
            "text": "Jupiter exalted. You grow through caring deeply and creating safety for others. Family, home, ancestry expand your meaning. Generous heart, sometimes overflowing.",
            "keywords": ["nurturing growth", "expansive heart", "abundant care"],
        },
        "Leo": {
            "title": "Jupiter in Leo",
            "text": "You grow through generous self-expression. Faith feels theatrical — life is a stage and you trust the spotlight. The shadow: vanity; the gift: a warmth that pulls others into their own light.",
            "keywords": ["generous", "creative growth", "warm-hearted"],
        },
        "Virgo": {
            "title": "Jupiter in Virgo",
            "text": "You grow through service, study, and improvement. Meaning lives in the small daily disciplines. The work is letting bigness through — you can be useful AND vast.",
            "keywords": ["service growth", "discerning faith", "meticulous"],
        },
        "Libra": {
            "title": "Jupiter in Libra",
            "text": "You grow through relationships and beauty. Partnership is a teacher. Faith comes from the encounter with the other. The shadow is dependency; the gift is wisdom from many mirrors.",
            "keywords": ["relational growth", "diplomatic", "aesthetic"],
        },
        "Scorpio": {
            "title": "Jupiter in Scorpio",
            "text": "You grow through depth dives and transformations. Meaning is found at the bottom of things. Faith built through resurrection. The work is trust — letting growth come through ease, not just intensity.",
            "keywords": ["transformative growth", "deep faith", "investigative"],
        },
        "Sagittarius": {
            "title": "Jupiter in Sagittarius",
            "text": "Jupiter at home. You grow through journeys, philosophy, and the search for truth. Native optimism, native teacher. The growth edge: staying present, not always reaching for more.",
            "keywords": ["seeker", "philosophical growth", "expansive vision"],
        },
        "Capricorn": {
            "title": "Jupiter in Capricorn",
            "text": "You grow through structure, commitment, and patience. Faith is earned through achievement. The shadow: meaning conflated with success; the gift: substantial, lasting accomplishments.",
            "keywords": ["disciplined growth", "structured faith", "achievement"],
        },
        "Aquarius": {
            "title": "Jupiter in Aquarius",
            "text": "You grow through community, humanitarian causes, and breakthrough ideas. Faith expands through serving the larger field. Future-leaning, sometimes ahead of consensus.",
            "keywords": ["collective growth", "innovative faith", "humanitarian"],
        },
        "Pisces": {
            "title": "Jupiter in Pisces",
            "text": "Jupiter at home (traditional). You grow through compassion, art, and spiritual practice. Faith comes through dissolving ego boundaries. Mystic, healer, artist.",
            "keywords": ["mystical growth", "compassionate faith", "imaginative"],
        },
    },

    # ═══ SATURN — structure, responsibility, mastery ═══════════════════
    "Saturn": {
        "Aries": {
            "title": "Saturn in Aries",
            "text": "Discipline applied to courage. You learn to act despite fear, to start despite uncertainty. Self-doubt is the lifelong opponent; integrity is the prize.",
            "keywords": ["disciplined courage", "self-mastery", "patient action"],
        },
        "Taurus": {
            "title": "Saturn in Taurus",
            "text": "Discipline applied to body and resources. You build slowly, securely. The work is letting yourself enjoy what you've built without anxiety.",
            "keywords": ["embodied discipline", "patient builder", "resource mastery"],
        },
        "Gemini": {
            "title": "Saturn in Gemini",
            "text": "Discipline applied to thought and speech. You learn to think rigorously, write carefully, choose words. The shadow is over-thinking; the gift is clarity others borrow.",
            "keywords": ["disciplined mind", "structured speech", "rigorous"],
        },
        "Cancer": {
            "title": "Saturn in Cancer",
            "text": "Discipline applied to feeling and family. You may have grown up parenting yourself; learning to receive care is the work. Eventually you become the safe elder others lean on.",
            "keywords": ["emotional structure", "self-parenting", "loyal"],
        },
        "Leo": {
            "title": "Saturn in Leo",
            "text": "Discipline applied to creativity and self-expression. You may suppress your light early, then build it consciously. Authority becomes earned, not assumed.",
            "keywords": ["disciplined creativity", "earned authority", "humility"],
        },
        "Virgo": {
            "title": "Saturn in Virgo",
            "text": "Discipline applied to discipline itself. The detail-mind paired with structural thinking. Self-care, craft, practical mastery. The shadow is perfectionism freezing into paralysis.",
            "keywords": ["meticulous mastery", "skilled service", "practical"],
        },
        "Libra": {
            "title": "Saturn in Libra",
            "text": "Saturn exalted. Discipline applied to relationships and fairness. You learn commitment, justice, the ethics of the encounter. Late-bloomer in love, but builds to last.",
            "keywords": ["relational discipline", "fairness", "committed partnership"],
        },
        "Scorpio": {
            "title": "Saturn in Scorpio",
            "text": "Discipline applied to depth and power. You learn to hold intensity without burning out. Trust is slow; betrayal teaches structure. Sex, money, transformation — all earned.",
            "keywords": ["depth mastery", "controlled intensity", "transformative discipline"],
        },
        "Sagittarius": {
            "title": "Saturn in Sagittarius",
            "text": "Discipline applied to belief and meaning. You build a worldview by testing it. Authority through earned philosophical depth. The shadow: dogma as comfort.",
            "keywords": ["disciplined belief", "philosophical mastery", "tested faith"],
        },
        "Capricorn": {
            "title": "Saturn in Capricorn",
            "text": "Saturn at home. Discipline native — life is a long arc and you understand long arcs. Authority comes naturally, sometimes too soon. Lifelong mastery; loosening is the work.",
            "keywords": ["natural discipline", "ambition", "structural mastery"],
        },
        "Aquarius": {
            "title": "Saturn in Aquarius",
            "text": "Saturn at home (traditional). Discipline applied to systems and community. You build collective structures — institutions that outlast individuals. Reformer with patience.",
            "keywords": ["systemic discipline", "patient reform", "community-builder"],
        },
        "Pisces": {
            "title": "Saturn in Pisces",
            "text": "Discipline applied to dissolution. You learn structure for spirit — practice, devotion, art. The shadow is rigidity around the formless; the gift is grounded mysticism.",
            "keywords": ["spiritual discipline", "structured imagination", "grounded mystic"],
        },
    },

    # ═══ URANUS — awakening, disruption (generational) ═════════════════
    "Uranus": {
        "Aries":     {"title": "Uranus in Aries",     "text": "A generation that breaks the rules of beginning. Restless individuality, sudden self-assertion. Personal level: you were born wired for fast change in identity itself.", "keywords": ["pioneer break", "individuality"]},
        "Taurus":    {"title": "Uranus in Taurus",    "text": "A generation rewriting what we value — money, body, ownership. Personal level: sudden shifts in what feels like security; learn to hold lightly.", "keywords": ["value disruption", "embodied change"]},
        "Gemini":    {"title": "Uranus in Gemini",    "text": "A generation that breaks how we communicate. Personal level: a mind that catches signals others miss; a restless, quick-switching mind that thrives on variety.", "keywords": ["mental innovation", "communication revolution"]},
        "Cancer":    {"title": "Uranus in Cancer",    "text": "A generation rewriting family and home. Personal level: unconventional roots, surprising emotional shifts, freedom needed inside intimacy.", "keywords": ["family disruption", "emotional independence"]},
        "Leo":       {"title": "Uranus in Leo",       "text": "A generation breaking how we shine. Personal level: creative expression must remain authentic — false performance becomes intolerable.", "keywords": ["creative rebellion", "authentic shine"]},
        "Virgo":     {"title": "Uranus in Virgo",     "text": "A generation that disrupts work, wellbeing, and service. Personal level: innovation in daily systems; intolerance of empty routine.", "keywords": ["work innovation", "systemic critique"]},
        "Libra":     {"title": "Uranus in Libra",     "text": "A generation rewriting relationship contracts. Personal level: unconventional partnerships; need for autonomy inside love.", "keywords": ["relationship reform", "unconventional partnership"]},
        "Scorpio":   {"title": "Uranus in Scorpio",   "text": "A generation breaking taboos around sex, endings, power. Personal level: sudden transformations; refusal to keep secrets that should be told.", "keywords": ["taboo break", "transformation lightning"]},
        "Sagittarius":{"title": "Uranus in Sagittarius","text": "A generation revolutionising belief and education. Personal level: convictions formed and reformed; teacher who refuses dogma.", "keywords": ["belief revolution", "free thinker"]},
        "Capricorn": {"title": "Uranus in Capricorn", "text": "A generation breaking institutional structure. Personal level: tension between tradition and innovation; you build new structures or refuse old ones.", "keywords": ["structural break", "reformer"]},
        "Aquarius":  {"title": "Uranus in Aquarius",  "text": "Uranus at home. A generation embodying its native frequency. Personal level: collective vision native; the future arrives through you sometimes uninvited.", "keywords": ["native visionary", "collective awakening"]},
        "Pisces":    {"title": "Uranus in Pisces",    "text": "A generation breaking the boundaries between worlds. Personal level: mystical insight arrives suddenly; spiritual paradigms shift unannounced.", "keywords": ["mystical breakthrough", "boundary dissolution"]},
    },

    # ═══ NEPTUNE — dissolution, dreaming (generational) ════════════════
    "Neptune": {
        "Aries":     {"title": "Neptune in Aries",     "text": "Generation: dissolved into bold idealism. Personal level: dreams of being first; spiritual courage that grows with use.", "keywords": ["pioneering dream", "spiritual courage"]},
        "Taurus":    {"title": "Neptune in Taurus",    "text": "Generation: dissolved into material idealism. Personal level: yearning for embodied beauty; physical world as gateway.", "keywords": ["embodied vision", "sensual mysticism"]},
        "Gemini":    {"title": "Neptune in Gemini",    "text": "Generation: dissolved through ideas and information. Personal level: poetic mind; truth and fiction blur in language.", "keywords": ["poetic mind", "mental mysticism"]},
        "Cancer":    {"title": "Neptune in Cancer",    "text": "Generation: dissolved into family myth. Personal level: emotional permeability; ancestral dreams visit your sleep.", "keywords": ["ancestral dream", "emotional ocean"]},
        "Leo":       {"title": "Neptune in Leo",       "text": "Generation: dissolved through creative spectacle. Personal level: artistic expression as devotion; performance as prayer.", "keywords": ["creative vision", "artistic devotion"]},
        "Virgo":     {"title": "Neptune in Virgo",     "text": "Generation: dissolved into service. Personal level: spirituality through daily craft; caring, devoted work; a lasting wish to be good enough.", "keywords": ["service mysticism", "healing detail"]},
        "Libra":     {"title": "Neptune in Libra",     "text": "Generation: dissolved into ideal relationship. Personal level: romantic idealism; love as spiritual path; risk of projection.", "keywords": ["romantic mysticism", "relational dream"]},
        "Scorpio":   {"title": "Neptune in Scorpio",   "text": "Generation: dissolved into the depths. Personal level: psychic perception; transformation through surrender; deep merging.", "keywords": ["depth mysticism", "transformative dissolution"]},
        "Sagittarius":{"title": "Neptune in Sagittarius","text": "Generation: dissolved into expansive vision. Personal level: spiritual seeker; visionary; risk of guru-following.", "keywords": ["expansive dream", "spiritual seeker"]},
        "Capricorn": {"title": "Neptune in Capricorn", "text": "Generation: dissolved into idealised structure. Personal level: spiritual discipline; mysticism with form; tradition as prayer.", "keywords": ["structured mysticism", "disciplined dream"]},
        "Aquarius":  {"title": "Neptune in Aquarius",  "text": "Generation: dissolved into collective idealism. Personal level: humanitarian vision; technology as spiritual tool; community as sangha.", "keywords": ["collective dream", "humanitarian mysticism"]},
        "Pisces":    {"title": "Neptune in Pisces",    "text": "Neptune at home. Generation: dissolved into oceanic awareness. Personal level: native mystic; boundaries permeable from birth; healing presence.", "keywords": ["native mystic", "oceanic awareness"]},
    },

    # ═══ PLUTO — transformation, power (generational) ═══════════════════
    "Pluto": {
        "Aries":     {"title": "Pluto in Aries",     "text": "Generation: transformed identity itself. Personal level: deep need for self-renewal; will tested early.", "keywords": ["identity transformation", "willpower"]},
        "Taurus":    {"title": "Pluto in Taurus",    "text": "Generation: transformed how we hold value. Personal level: deep struggles with possession, body, security — and deep mastery there.", "keywords": ["value transformation", "embodied power"]},
        "Gemini":    {"title": "Pluto in Gemini",    "text": "Generation: transformed how we think and communicate. Personal level: powerful mind; words can wound or heal; mental shadow work.", "keywords": ["mental power", "communication shadow"]},
        "Cancer":    {"title": "Pluto in Cancer",    "text": "Generation: transformed family and nation. Personal level: ancestral wounds active; mother-line healing; emotional power.", "keywords": ["ancestral power", "emotional transformation"]},
        "Leo":       {"title": "Pluto in Leo",       "text": "Generation: transformed self-expression and authority. Personal level: deep creative force; pride must be transmuted into purpose.", "keywords": ["creative power", "ego transformation"]},
        "Virgo":     {"title": "Pluto in Virgo",     "text": "Generation: transformed work and daily care. Personal level: profound restorative capacity; perfectionism as shadow; service as power.", "keywords": ["healing power", "service transformation"]},
        "Libra":     {"title": "Pluto in Libra",     "text": "Generation: transformed relationships. Personal level: profound encounters; relational power dynamics; love as transformation.", "keywords": ["relational transformation", "love power"]},
        "Scorpio":   {"title": "Pluto in Scorpio",   "text": "Pluto at home. Generation: transformed taboo itself. Personal level: native depth-worker; can hold what others cannot; sex/endings/power native ground.", "keywords": ["native depth", "transformative force"]},
        "Sagittarius":{"title": "Pluto in Sagittarius","text": "Generation: transformed belief and meaning. Personal level: powerful seeker; truth as transformation; convictions reshape lives.", "keywords": ["truth power", "belief transformation"]},
        "Capricorn": {"title": "Pluto in Capricorn", "text": "Generation: transforming institutions and structure. Personal level: deep ambition; authority must be earned; old power crumbles to new.", "keywords": ["structural power", "authority transformation"]},
        "Aquarius":  {"title": "Pluto in Aquarius",  "text": "Generation: transforming the collective and technology. Personal level: humanitarian power; the future remade through your generation.", "keywords": ["collective transformation", "future power"]},
        "Pisces":    {"title": "Pluto in Pisces",    "text": "Generation: transformed spirit itself. Personal level: dissolution into greater wholeness; mystical power; old religious forms dissolve.", "keywords": ["spiritual transformation", "mystical power"]},
    },

    # ═══ NORTH NODE — soul direction (incarnation purpose) ═════════════
    "North Node": {
        "Aries":      {"title": "North Node in Aries",      "text": "You came here to learn to act for yourself, alone if necessary. Soul-level practice: independence, courage, going first. South Node Libra: stop over-relying on others' approval.", "keywords": ["self-leadership", "courage", "individuation"]},
        "Taurus":     {"title": "North Node in Taurus",     "text": "You came here to learn embodied stability and self-resourcing. Soul-level practice: simplicity, savings, your own values. South Node Scorpio: stop merging with intensity.", "keywords": ["embodiment", "self-worth", "patience"]},
        "Gemini":     {"title": "North Node in Gemini",     "text": "You came here to learn local curiosity and small conversations. Soul-level practice: ask questions, gather many perspectives. South Node Sagittarius: stop preaching the one big truth.", "keywords": ["curiosity", "local mind", "many voices"]},
        "Cancer":     {"title": "North Node in Cancer",     "text": "You came here to learn to feel, to need, to belong. Soul-level practice: home, family, soft places. South Node Capricorn: stop earning love through achievement.", "keywords": ["receiving care", "soft belonging", "feeling"]},
        "Leo":        {"title": "North Node in Leo",        "text": "You came here to learn to shine personally. Soul-level practice: take centre stage, claim creative authority. South Node Aquarius: stop hiding behind the group.", "keywords": ["personal shine", "creative claim", "joy"]},
        "Virgo":      {"title": "North Node in Virgo",      "text": "You came here to learn the art of useful precision. Soul-level practice: practical service, daily discipline. South Node Pisces: stop dissolving into rescue fantasy.", "keywords": ["practical service", "discipline", "discernment"]},
        "Libra":      {"title": "North Node in Libra",      "text": "You came here to learn partnership and fair exchange. Soul-level practice: real listening, real compromise. South Node Aries: stop going it alone as default.", "keywords": ["partnership", "fairness", "listening"]},
        "Scorpio":    {"title": "North Node in Scorpio",    "text": "You came here to learn depth, intimacy, and surrender. Soul-level practice: shadow work, real merging. South Node Taurus: stop hiding behind comfort.", "keywords": ["depth", "intimacy", "transformation"]},
        "Sagittarius":{"title": "North Node in Sagittarius","text": "You came here to learn meaning and the larger view. Soul-level practice: travel, study, big-picture truth. South Node Gemini: stop drowning in trivia.", "keywords": ["meaning", "vision", "philosophy"]},
        "Capricorn":  {"title": "North Node in Capricorn",  "text": "You came here to learn authority, structure, and accountability. Soul-level practice: long-term commitment, mastery. South Node Cancer: stop over-relying on emotional comfort.", "keywords": ["authority", "structure", "long arc"]},
        "Aquarius":   {"title": "North Node in Aquarius",   "text": "You came here to learn to serve the collective. Soul-level practice: community, vision, future. South Node Leo: stop performing for individual recognition.", "keywords": ["collective", "vision", "community"]},
        "Pisces":     {"title": "North Node in Pisces",     "text": "You came here to learn surrender and devotion. Soul-level practice: art, spirit, letting go. South Node Virgo: stop perfectionism.", "keywords": ["surrender", "devotion", "trust"]},
    },

    # ═══ SOUTH NODE — the familiar, over-practised ground (Arroyo, Forrest,
    # Schulman): a real gift that turns into a comfort zone; always read
    # together with the North Node in the opposite sign. ═══════════════
    "South Node": {
        "Aries":      {"title": "South Node in Aries",      "text": "Acting alone, deciding fast and going first already feel natural: an old, well-worn skill. Under pressure, it is the move you fall back on. Keep it as a resource, not a hiding place; the North Node in Libra asks you to let real partnership shape the plan.", "keywords": ["self-reliance", "quick action", "familiar ground"]},
        "Taurus":     {"title": "South Node in Taurus",     "text": "Holding on, keeping things steady and staying with what is comfortable come easily: an old, well-worn strength. When life shakes, you dig in. Keep it as a resource, not a hiding place; the North Node in Scorpio asks you to let things change and to go deeper with others.", "keywords": ["steadiness", "comfort", "holding on"]},
        "Gemini":     {"title": "South Node in Gemini",     "text": "Gathering facts, talking things through and keeping every option open come easily: an old, well-worn skill. When unsure, you collect one more opinion. Keep it as a resource, not a hiding place; the North Node in Sagittarius asks you to choose what you believe and follow it.", "keywords": ["quick mind", "many options", "information"]},
        "Cancer":     {"title": "South Node in Cancer",     "text": "Caring, protecting and staying close to home and family come easily: an old, well-worn gift. When the world feels cold, you retreat into the shell. Keep it as a resource, not a hiding place; the North Node in Capricorn asks you to step out and build something of your own in the wider world.", "keywords": ["care", "belonging", "safe shell"]},
        "Leo":        {"title": "South Node in Leo",        "text": "Shining, leading the room and being loved for what you create come easily: an old, well-worn gift. When doubt arrives, you reach for applause. Keep it as a resource, not a hiding place; the North Node in Aquarius asks you to put your light in the service of a group and a shared future.", "keywords": ["warmth", "self-expression", "recognition"]},
        "Virgo":      {"title": "South Node in Virgo",      "text": "Fixing, organising and noticing what is not quite right come easily: an old, well-worn skill. When things feel uncertain, you make another list. Keep it as a resource, not a hiding place; the North Node in Pisces asks you to trust what you cannot control and let some things stay imperfect.", "keywords": ["precision", "usefulness", "order"]},
        "Libra":      {"title": "South Node in Libra",      "text": "Keeping the peace, seeing every side and fitting in with others come easily: an old, well-worn gift. When conflict looms, you smooth it over. Keep it as a resource, not a hiding place; the North Node in Aries asks you to know what you want and say it first.", "keywords": ["diplomacy", "harmony", "adapting"]},
        "Scorpio":    {"title": "South Node in Scorpio",    "text": "Intensity, reading what is hidden and holding on through a crisis come easily: an old, well-worn strength. When calm feels suspicious, you go looking for depth. Keep it as a resource, not a hiding place; the North Node in Taurus asks you to trust simple, steady pleasures and let peace be enough.", "keywords": ["depth", "intensity", "control"]},
        "Sagittarius":{"title": "South Node in Sagittarius","text": "Big ideas, firm beliefs and the urge to be somewhere else come easily: an old, well-worn gift. When details pile up, you leap to the large view. Keep it as a resource, not a hiding place; the North Node in Gemini asks you to listen, ask questions and stay curious about the person in front of you.", "keywords": ["vision", "conviction", "freedom"]},
        "Capricorn":  {"title": "South Node in Capricorn",  "text": "Responsibility, self-control and earning respect through work come easily: an old, well-worn strength. When feelings rise, you reach for duty. Keep it as a resource, not a hiding place; the North Node in Cancer asks you to let yourself need, rest and be cared for.", "keywords": ["duty", "competence", "self-control"]},
        "Aquarius":   {"title": "South Node in Aquarius",   "text": "Staying detached, thinking for the group and standing slightly apart come easily: an old, well-worn gift. When things get personal, you step back to watch. Keep it as a resource, not a hiding place; the North Node in Leo asks you to step forward, take the stage and let your heart be seen.", "keywords": ["objectivity", "independence", "the group"]},
        "Pisces":     {"title": "South Node in Pisces",     "text": "Sensing moods, dreaming and melting into other people's needs come easily: an old, well-worn gift. When the world asks for clarity, you drift. Keep it as a resource, not a hiding place; the North Node in Virgo asks you to give your care a shape: daily routines, clear limits, useful work.", "keywords": ["empathy", "imagination", "drifting"]},
    },

    # ═══ ASCENDANT — angle readings (only when the birth time is known) ═══
    "Ascendant": {
        "Aries": {"title": "Ascendant in Aries", "text": "You meet the world head-on. People first see energy, directness and a readiness to begin; you tend to act before you explain. The growth edge: letting others catch up.", "keywords": ["direct", "quick start", "courageous first impression"]},
        "Taurus": {"title": "Ascendant in Taurus", "text": "You meet the world calmly and steadily. People first see warmth, patience and an unhurried presence that makes them feel at ease. The growth edge: staying open when change knocks.", "keywords": ["steady", "calm presence", "warm"]},
        "Gemini": {"title": "Ascendant in Gemini", "text": "You meet the world with curiosity. People first see a quick mind, a ready question and a light, sociable manner. The growth edge: letting one conversation go deep.", "keywords": ["curious", "sociable", "quick-witted"]},
        "Cancer": {"title": "Ascendant in Cancer", "text": "You meet the world with care and some caution. People first see gentleness and attentiveness; you read the mood of a room before you step in. The growth edge: letting your own needs be seen too.", "keywords": ["caring", "protective", "attentive"]},
        "Leo": {"title": "Ascendant in Leo", "text": "You meet the world warmly and visibly. People first see confidence, generosity and a natural sense of presence. The growth edge: shining without needing applause to keep going.", "keywords": ["warm", "radiant", "generous"]},
        "Virgo": {"title": "Ascendant in Virgo", "text": "You meet the world thoughtfully. People first see a modest, observant and helpful manner, with an eye for detail. The growth edge: trusting that you are welcome before you are useful.", "keywords": ["observant", "helpful", "precise"]},
        "Libra": {"title": "Ascendant in Libra", "text": "You meet the world graciously. People first see charm, tact and an instinct for fairness and harmony. The growth edge: saying what you want even when it might ruffle the peace.", "keywords": ["gracious", "diplomatic", "harmonising"]},
        "Scorpio": {"title": "Ascendant in Scorpio", "text": "You meet the world with quiet intensity. People first sense depth, focus and a presence that misses little. The growth edge: letting trust grow before you test it.", "keywords": ["intense", "perceptive", "private"]},
        "Sagittarius": {"title": "Ascendant in Sagittarius", "text": "You meet the world with openness and enthusiasm. People first see optimism, humour and a love of the bigger picture. The growth edge: following through on what you so gladly start.", "keywords": ["open", "optimistic", "adventurous"]},
        "Capricorn": {"title": "Ascendant in Capricorn", "text": "You meet the world composed and purposeful. People first see seriousness, reliability and quiet ambition; warmth shows once trust is earned. The growth edge: letting yourself be light sometimes.", "keywords": ["composed", "reliable", "purposeful"]},
        "Aquarius": {"title": "Ascendant in Aquarius", "text": "You meet the world as an original. People first see friendliness with a certain independence, and ideas that are a little ahead of their time. The growth edge: letting people come close as well as admire.", "keywords": ["original", "independent", "friendly"]},
        "Pisces": {"title": "Ascendant in Pisces", "text": "You meet the world softly and intuitively. People first sense gentleness, imagination and a receptive, empathetic manner. The growth edge: keeping your own shape while you tune in to others.", "keywords": ["gentle", "intuitive", "empathetic"]},
    },

    # ═══ MIDHEAVEN — angle readings (only when the birth time is known) ═══
    "Midheaven": {
        "Aries": {"title": "Midheaven in Aries", "text": "Your public path asks for initiative. You are seen at your best when you lead, pioneer and take the first step in your field.", "keywords": ["pioneering career", "leadership", "initiative"]},
        "Taurus": {"title": "Midheaven in Taurus", "text": "Your public path asks for steady building. You are recognised for reliability, a sense of value and work that lasts.", "keywords": ["steady career", "value", "craft"]},
        "Gemini": {"title": "Midheaven in Gemini", "text": "Your public path runs through words and connections. You are seen at your best when you communicate, teach, write or link people and ideas.", "keywords": ["communication", "versatility", "networks"]},
        "Cancer": {"title": "Midheaven in Cancer", "text": "Your public path asks for care. You are recognised for creating safety, looking after people and building something that feels like home.", "keywords": ["caring role", "protection", "belonging"]},
        "Leo": {"title": "Midheaven in Leo", "text": "Your public path asks for visibility. You are seen at your best when you create, perform, lead with heart and let your work carry your signature.", "keywords": ["creative visibility", "leadership", "heart"]},
        "Virgo": {"title": "Midheaven in Virgo", "text": "Your public path asks for skill and service. You are recognised for precision, usefulness and the care you put into doing things well.", "keywords": ["skilled service", "precision", "improvement"]},
        "Libra": {"title": "Midheaven in Libra", "text": "Your public path runs through partnership and fairness. You are seen at your best when you mediate, design, bring balance or work closely with others.", "keywords": ["partnership", "fairness", "aesthetics"]},
        "Scorpio": {"title": "Midheaven in Scorpio", "text": "Your public path asks for depth. You are recognised for courage with what others avoid: research, transformation, trust and hidden resources.", "keywords": ["depth work", "transformation", "trust"]},
        "Sagittarius": {"title": "Midheaven in Sagittarius", "text": "Your public path asks for meaning. You are seen at your best when you teach, explore, publish or open wider horizons for others.", "keywords": ["teaching", "exploration", "vision"]},
        "Capricorn": {"title": "Midheaven in Capricorn", "text": "Your public path asks for mastery. You are recognised for responsibility, structure and the long climb towards real authority in your field.", "keywords": ["mastery", "responsibility", "long arc"]},
        "Aquarius": {"title": "Midheaven in Aquarius", "text": "Your public path asks for innovation. You are seen at your best when you work for the future, for a community or for ideas that change the rules.", "keywords": ["innovation", "community", "future"]},
        "Pisces": {"title": "Midheaven in Pisces", "text": "Your public path asks for imagination and compassion. You are recognised for art, care, spirit or work that helps others feel understood.", "keywords": ["imagination", "compassion", "inspiration"]},
    },

    # ═══ CHIRON — sacred wound, healing gift ═══════════════════════════
    "Chiron": {
        "Aries":      {"title": "Chiron in Aries",      "text": "The wound: 'I am too much / not enough.' The healing gift: courage that meets others' fear.", "keywords": ["identity wound", "courageous healer"]},
        "Taurus":     {"title": "Chiron in Taurus",     "text": "The wound: around worth and resources. The healing gift: helping others meet their own value.", "keywords": ["worth wound", "value healer"]},
        "Gemini":     {"title": "Chiron in Gemini",     "text": "The wound: in voice, learning, sibling space. The healing gift: language that helps others find theirs.", "keywords": ["voice wound", "communication healer"]},
        "Cancer":     {"title": "Chiron in Cancer",     "text": "The wound: in family, mothering, belonging. The healing gift: creating safety others have never known.", "keywords": ["family wound", "safety healer"]},
        "Leo":        {"title": "Chiron in Leo",        "text": "The wound: around being seen and shining. The healing gift: empowering others to claim their light.", "keywords": ["visibility wound", "creative healer"]},
        "Virgo":      {"title": "Chiron in Virgo",      "text": "The wound: 'I'm flawed, unworthy, inadequate.' The healing gift: gentle, precise care for others' bodies and craft.", "keywords": ["adequacy wound", "service healer"]},
        "Libra":      {"title": "Chiron in Libra",      "text": "The wound: in partnership, fairness, attractiveness. The healing gift: holding space for others' hard-to-speak relational truths.", "keywords": ["relational wound", "partnership healer"]},
        "Scorpio":    {"title": "Chiron in Scorpio",    "text": "The wound: in trust, intimacy, power. The healing gift: walking others through their own underworld.", "keywords": ["trust wound", "depth healer"]},
        "Sagittarius":{"title": "Chiron in Sagittarius","text": "The wound: in faith, meaning, belonging to a tradition. The healing gift: helping others find their own truth.", "keywords": ["faith wound", "meaning healer"]},
        "Capricorn":  {"title": "Chiron in Capricorn",  "text": "The wound: in authority, achievement, being taken seriously. The healing gift: holding others' ambitions with compassion.", "keywords": ["authority wound", "achievement healer"]},
        "Aquarius":   {"title": "Chiron in Aquarius",   "text": "The wound: in belonging to community / being different. The healing gift: making space for other outsiders.", "keywords": ["belonging wound", "community healer"]},
        "Pisces":     {"title": "Chiron in Pisces",     "text": "The wound: in faith, dissolution, the experience of being lost. The healing gift: presence for others in their own lostness.", "keywords": ["spiritual wound", "compassion healer"]},
    },
}


def interpret_planet_in_sign(planet: str, sign: str) -> Dict:
    """Look up a (planet, sign) combination in the request language. Returns
    dict with title/text/keywords, or a generic fallback if unknown."""
    lang = current_lang()
    table = localized(INTERPRETATIONS, "planet_in_sign", "INTERPRETATIONS", lang)
    if planet in table and sign in table[planet]:
        return dict(table[planet][sign])
    if lang != "en":
        kw = dict(planet=nl.planet(lang, planet), sign=nl.sign(lang, sign),
                  sign_in=nl.sign_in(lang, sign))
        return {
            "title": nl.t(lang, "sign_fallback_title", **kw),
            "text": nl.t(lang, "sign_fallback_text", **kw),
            "keywords": [kw["planet"], kw["sign"]],
        }
    return {
        "title": f"{planet} in {sign}",
        "text": (
            f"{planet} takes on the qualities of {sign} here."
        ),
        "keywords": [planet.lower(), sign.lower()],
    }
