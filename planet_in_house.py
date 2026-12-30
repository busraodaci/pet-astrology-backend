"""
Planet × House interpretations — 144 entries.

The "WHERE" axis of natal chart interpretation. Each entry says where in
your life this planet's energy plays out — which arena of experience.

Combined with planet × sign (the "HOW" axis) at render time:
   planet × sign  →  HOW the energy expresses (what flavour)
   planet × house →  WHERE the energy expresses (which life area)

Style: 2-3 sentences, plus 2-4 keyword tags. Voice consistent with
planet_in_sign.py — consciousness-aware, growth-edge.
"""

from typing import Dict

from i18n import current_lang
from locales import localized
import natal_i18n as nl


# House themes (used as glue for fallbacks and headlines)
HOUSE_THEMES = {
    1:  "self / first impression / body",
    2:  "resources / values / what you own",
    3:  "communication / siblings / local life",
    4:  "home / roots / inner foundation",
    5:  "creativity / play / children / romance",
    6:  "work / wellbeing / daily routine / service",
    7:  "partnership / one-to-one others",
    8:  "shared resources / depth / transformation",
    9:  "meaning / travel / higher learning",
    10: "career / public role / vocation",
    11: "community / friendships / future",
    12: "inner life / dissolution / hidden depths",
}


# Indexed [planet][house]
INTERPRETATIONS: Dict[str, Dict[int, Dict]] = {

    # ═══ SUN — where you shine ═════════════════════════════════════════
    "Sun": {
        1:  {"title": "Sun in 1st House",  "text": "Identity is unmistakable — you walk into rooms as yourself. Self-definition is non-negotiable; people meet your essence quickly. The growth edge: making space for the rest of the room.", "keywords": ["strong identity", "self-defined", "visible"]},
        2:  {"title": "Sun in 2nd House",  "text": "Identity is built through what you value and what you build. Resources, talents, the body itself become extensions of self. The work: distinguishing what you actually love from what you've simply held on to.", "keywords": ["embodied identity", "value-anchored", "earner"]},
        3:  {"title": "Sun in 3rd House",  "text": "Identity expressed through voice, learning, and immediate environment. Siblings, neighbours, daily writing matter more than they look. The work: not getting lost in chatter; finding your particular truth.", "keywords": ["communicator", "curious", "local"]},
        4:  {"title": "Sun in 4th House",  "text": "Identity rooted in home, family, and inner foundation. You shine when tending to what is yours; private life is where the real you lives. The work: claiming visibility too — your gift is not only for the inside circle.", "keywords": ["rooted self", "private", "ancestral"]},
        5:  {"title": "Sun in 5th House",  "text": "Identity expressed through play, art, romance, and the joy of creation. You shine when you're making something, performing, or in love. The work: continuing to play even after responsibility lands.", "keywords": ["creative shine", "playful", "expressive"]},
        6:  {"title": "Sun in 6th House",  "text": "Identity built through daily devotion — work, wellbeing, the rhythms of self-care. You shine in the small acts done well. The growth edge: letting yourself rest without shame.", "keywords": ["devoted self", "useful", "service-shine"]},
        7:  {"title": "Sun in 7th House",  "text": "Identity formed in the encounter with the other. Partners are mirrors; you find yourself by being met. The work: knowing yourself in solitude too — not only through the gaze of another.", "keywords": ["partner-defined", "relational shine", "diplomatic"]},
        8:  {"title": "Sun in 8th House",  "text": "Identity built through transformation and depth. You shine in the underworld places others avoid — grief, taboo, sex, shared resources. The work: emerging into ordinary daylight too.", "keywords": ["depth-self", "transformer", "intense"]},
        9:  {"title": "Sun in 9th House",  "text": "Identity oriented toward meaning, journey, and the larger view. Travel, philosophy, teaching shape who you are. The growth edge: integrating what you learn rather than always seeking the next horizon.", "keywords": ["seeker-self", "expansive", "philosophical"]},
        10: {"title": "Sun in 10th House", "text": "Identity is public — your role in the world is part of who you are. Career and vocation feel like callings. The work: a self that is real even off the public stage.", "keywords": ["vocation", "visible", "ambitious"]},
        11: {"title": "Sun in 11th House", "text": "Identity formed in community and the larger field. You shine through groups, causes, friendships — the future you're building together. The work: being a person, not only a contribution.", "keywords": ["collective shine", "humanitarian", "future-facing"]},
        12: {"title": "Sun in 12th House", "text": "Identity lived behind the veil — in inner life, art, devotion, the unseen. You may shine more privately than publicly. The work: trusting that what is hidden still counts; visibility on your own terms.", "keywords": ["hidden shine", "mystical", "behind-the-scenes"]},
    },

    # ═══ MOON — where your inner life lives ════════════════════════════
    "Moon": {
        1:  {"title": "Moon in 1st House",  "text": "Your moods show on your face — feeling and identity entwined. People sense your inner weather without you saying. The work: containers strong enough to hold what you feel.", "keywords": ["visible feeling", "moody", "emotional presence"]},
        2:  {"title": "Moon in 2nd House",  "text": "Emotional safety is built through resources, body, things you can touch. Comfort is not a luxury but a need. The work: distinguishing security from accumulation.", "keywords": ["embodied feeling", "comfort-seeking", "value-rooted"]},
        3:  {"title": "Moon in 3rd House",  "text": "You feel through conversation and writing. Siblings, neighbours, the daily tongue carry strong emotional charge. The work: finding stillness inside the verbal life.", "keywords": ["verbal feeling", "sibling-bonded", "talkative heart"]},
        4:  {"title": "Moon in 4th House",  "text": "Moon at home (in 4th house, its natural domain). Family, home, ancestry, and the inner foundation are core. You feel deeply tied to roots — even if those roots were complicated.", "keywords": ["rooted feeling", "home-bonded", "ancestral"]},
        5:  {"title": "Moon in 5th House",  "text": "You feel through creativity, romance, play, children. Joy is emotional nourishment; expression is how you process. The work: protecting your inner life from performance.", "keywords": ["creative feeling", "playful", "romantic heart"]},
        6:  {"title": "Moon in 6th House",  "text": "You feel through service and routine. Daily acts of care are how love is expressed. The shadow: emotions get organized into to-do lists; the work is letting feeling be just feeling.", "keywords": ["service-feeling", "routine-anchored", "caretaker"]},
        7:  {"title": "Moon in 7th House",  "text": "Emotional life is shaped by partnership. You feel most yourself when paired; alone time can feel like a slight emptiness. The work: emotional self-sourcing alongside the bonds.", "keywords": ["partner-feeling", "relational heart", "intimate"]},
        8:  {"title": "Moon in 8th House",  "text": "You feel deeply, privately, transformatively. Emotional intensity is your medium; surface feeling bores you. The work: not equating love with the depth of suffering.", "keywords": ["depth feeling", "intense", "transformative emotion"]},
        9:  {"title": "Moon in 9th House",  "text": "Emotional fulfillment through meaning, travel, and worldview. You feel at home in unfamiliar places. The work: anchoring inside one place long enough to feel its richness.", "keywords": ["philosophical heart", "wandering", "meaning-fed"]},
        10: {"title": "Moon in 10th House", "text": "Inner life touches public role — your moods affect how you're seen. Vocation has emotional weight. The work: a private inner sanctuary not visible to the world.", "keywords": ["public feeling", "vocational heart", "visible mood"]},
        11: {"title": "Moon in 11th House", "text": "You feel through friends, groups, and shared visions. Belonging to a community is a deep need. The work: emotional intimacy beyond the friendly circle.", "keywords": ["community-fed", "friend-bonded", "collective heart"]},
        12: {"title": "Moon in 12th House", "text": "Emotional life lived in the hidden chambers. Solitude, art, prayer feed you. You may have inherited family pain you can't quite name. The work: bringing what's unconscious into the light without losing the mystery.", "keywords": ["hidden feeling", "mystical heart", "ancestral carrier"]},
    },

    # ═══ MERCURY — where your mind plays ═══════════════════════════════
    "Mercury": {
        1:  {"title": "Mercury in 1st House",  "text": "Identity expressed through speech, writing, and quick mind. People know you by what you say. The work: silence as a chosen tool, not a failure of words.", "keywords": ["verbal identity", "quick-witted"]},
        2:  {"title": "Mercury in 2nd House",  "text": "Mind applied to resources, body, value. You can talk yourself into wealth or out of it. The work: matching value words to actual experience.", "keywords": ["financial mind", "embodied thinker"]},
        3:  {"title": "Mercury in 3rd House",  "text": "Mercury at home. The mind is at its native ground — fast, curious, restless. Writing, learning, local conversation are essential.", "keywords": ["native communicator", "agile mind"]},
        4:  {"title": "Mercury in 4th House",  "text": "Mind tied to home, family, inheritance. You may write the family story or transmit ancestral knowledge. The work: silence at home as well as conversation.", "keywords": ["family communicator", "inherited mind"]},
        5:  {"title": "Mercury in 5th House",  "text": "Mind expressed through creativity, play, romance, children. The mental life is performative, witty, sometimes flirty. The work: depth alongside charm.", "keywords": ["creative mind", "playful intellect"]},
        6:  {"title": "Mercury in 6th House",  "text": "Mind applied to work, wellbeing, craft, routine. You think best when organising. The shadow: over-thinking the body; the gift: practical mastery.", "keywords": ["practical mind", "service intellect"]},
        7:  {"title": "Mercury in 7th House",  "text": "You think through dialogue. Partnerships are how you sharpen ideas; you may marry someone like a mirror to your mind. The work: original thought before the conversation.", "keywords": ["relational mind", "dialoguer"]},
        8:  {"title": "Mercury in 8th House",  "text": "Mind investigates depth, taboo, the hidden. Research, psychology, financial strategy native. The work: knowing when to stop investigating and rest.", "keywords": ["investigative mind", "psychological"]},
        9:  {"title": "Mercury in 9th House",  "text": "Mind built for big-picture thinking — philosophy, travel, teaching. Foreign languages and ideas attract. The work: precision alongside the panorama.", "keywords": ["philosophical mind", "polyglot"]},
        10: {"title": "Mercury in 10th House", "text": "Public mind — your thoughts shape your career. Writing, speaking, teaching as vocation. The work: a private mind that doesn't have to perform.", "keywords": ["public thinker", "vocational mind"]},
        11: {"title": "Mercury in 11th House", "text": "Mind tuned to community, future, networks. Group thinking energises you. The work: independent thought alongside collective brainstorming.", "keywords": ["community mind", "future-thinker"]},
        12: {"title": "Mercury in 12th House", "text": "Mind that hears the unconscious — the room's, the dream's, the ancestor's. Subtle and image-based. The work: translating to spoken language without losing the mystery.", "keywords": ["dream mind", "intuitive thinker"]},
    },

    # ═══ VENUS — where you love and find beauty ════════════════════════
    "Venus": {
        1:  {"title": "Venus in 1st House",  "text": "You charm the room you walk into. Beauty is part of your first impression; relating is woven into identity. The work: a self beneath the appeal.", "keywords": ["magnetic presence", "graceful"]},
        2:  {"title": "Venus in 2nd House",  "text": "Venus at home (traditional). Love through the senses, value through what is beautiful. Often a gift for art, money, or sensual pleasure. The work: enough is a real word.", "keywords": ["sensual love", "value-rich"]},
        3:  {"title": "Venus in 3rd House",  "text": "Love through conversation, neighbours, siblings, daily writing. Words are erotic. The work: deep love inside the busy verbal life.", "keywords": ["verbal love", "charming communicator"]},
        4:  {"title": "Venus in 4th House",  "text": "Love rooted in home and family. You make beautiful spaces; lineage matters. The work: love that includes self even on private days.", "keywords": ["domestic love", "family beauty"]},
        5:  {"title": "Venus in 5th House",  "text": "Love expressed through romance, art, play, children. You take pleasure seriously. The work: love that lasts past the spark.", "keywords": ["romantic love", "creative pleasure"]},
        6:  {"title": "Venus in 6th House",  "text": "Love through care, tending, useful kindness. Service is your love language. The work: receiving care without flinching.", "keywords": ["service love", "caring devotion"]},
        7:  {"title": "Venus in 7th House",  "text": "Venus at home (traditional). Love expressed through partnership, fairness, beauty in pairs. Marriage and committed bonds are core. The work: keeping a self inside the bond.", "keywords": ["partnership love", "diplomatic affection"]},
        8:  {"title": "Venus in 8th House",  "text": "Love through depth, transformation, shared resources. Trust slowly given; intimacy total when given. The work: not confusing intensity with love itself.", "keywords": ["transformative love", "deep intimacy"]},
        9:  {"title": "Venus in 9th House",  "text": "Love through journey, philosophy, foreign worlds. Long-distance relationships, cross-cultural attraction. The work: being chosen, not just choosing.", "keywords": ["philosophical love", "wanderer's heart"]},
        10: {"title": "Venus in 10th House", "text": "Love woven into public life. You may meet partners through work; status and aesthetics matter. The work: privacy in love, not just public couple.", "keywords": ["public love", "vocational beauty"]},
        11: {"title": "Venus in 11th House", "text": "Love through friendship and shared causes. Friends can become lovers; community is the medium. The work: one-to-one intimacy beside the group.", "keywords": ["friend-love", "humanitarian heart"]},
        12: {"title": "Venus in 12th House", "text": "Love through devotion, art, prayer, and what is hidden. You may keep love private. The work: letting love into ordinary daylight, not only sacred enclosure.", "keywords": ["secret love", "devotional beauty"]},
    },

    # ═══ MARS — where you fight for what you want ══════════════════════
    "Mars": {
        1:  {"title": "Mars in 1st House",  "text": "Will is visible. You move through the world with force and will not be ignored. The work: choosing your battles instead of meeting all available friction.", "keywords": ["forceful presence", "warrior identity"]},
        2:  {"title": "Mars in 2nd House",  "text": "Drive applied to resources — earning, defending, building wealth. Possessiveness can flare. The work: knowing the difference between fighting FOR what is yours and fighting against perceived threat.", "keywords": ["resource warrior", "value-defender"]},
        3:  {"title": "Mars in 3rd House",  "text": "Action through words. Sharp tongue, fierce arguer, productive writer. The work: silence as a tool, not just verbal sparring.", "keywords": ["sharp speech", "verbal action"]},
        4:  {"title": "Mars in 4th House",  "text": "Drive applied to home, family, ancestry. You may fight to protect roots — or to escape them. The work: peace inside the home, not only the world.", "keywords": ["domestic warrior", "ancestral force"]},
        5:  {"title": "Mars in 5th House",  "text": "Action expressed through creativity, romance, play, sport. Pursuit is part of pleasure. The work: protecting children/creations from the heat of your drive.", "keywords": ["creative force", "passionate"]},
        6:  {"title": "Mars in 6th House",  "text": "Drive expressed through work and daily discipline. Stamina, productivity, possible workaholism. The work: rest as also valid.", "keywords": ["industrious", "work warrior"]},
        7:  {"title": "Mars in 7th House",  "text": "Action through partnership — sometimes harmonious, often heated. You may attract or be attracted to fierce partners. The work: passion without combat.", "keywords": ["relational warrior", "passionate partner"]},
        8:  {"title": "Mars in 8th House",  "text": "Drive applied to depth, taboo, shared resources, transformation. Sex, power, money carry charge. The work: surrender as part of strength.", "keywords": ["depth warrior", "transformative drive"]},
        9:  {"title": "Mars in 9th House",  "text": "Drive applied to travel, philosophy, big projects of belief. Crusades possible. The work: completing journeys, not only starting them.", "keywords": ["philosophical force", "crusader"]},
        10: {"title": "Mars in 10th House", "text": "Drive applied to career and public role. Ambitious, visible, sometimes controversial. The work: matching drive to actual call, not just rank.", "keywords": ["ambitious warrior", "public force"]},
        11: {"title": "Mars in 11th House", "text": "Action for the collective. You fight for friends, causes, future. The work: not burning out for visions slow to land.", "keywords": ["collective warrior", "humanitarian force"]},
        12: {"title": "Mars in 12th House", "text": "Drive expressed through art, healing, hidden work. Direct action feels coarse. The shadow: anger turned inward; the work: finding the action that respects the subtlety.", "keywords": ["hidden force", "artistic drive"]},
    },

    # ═══ JUPITER — where you grow ══════════════════════════════════════
    "Jupiter": {
        1:  {"title": "Jupiter in 1st House",  "text": "Growth visible in your person — generous presence, broad smile, classic 'fortunate' placement. The shadow: excess in the body / personality.", "keywords": ["fortunate presence", "expansive self"]},
        2:  {"title": "Jupiter in 2nd House",  "text": "Growth through resources and value. Often financial luck or generosity. The work: enough is a real teaching.", "keywords": ["abundance", "generous earner"]},
        3:  {"title": "Jupiter in 3rd House",  "text": "Growth through learning, writing, conversation. You grow through your siblings and neighbourhood. The work: depth inside the breadth.", "keywords": ["learning grower", "verbal abundance"]},
        4:  {"title": "Jupiter in 4th House",  "text": "Growth through home and family. Big house, big family, big ancestral story. The work: not over-feeding what should be lean.", "keywords": ["family expansion", "rooted growth"]},
        5:  {"title": "Jupiter in 5th House",  "text": "Growth through creativity, play, romance, children. Joy is a teacher. The work: balancing pleasure with practice.", "keywords": ["creative abundance", "joyful growth"]},
        6:  {"title": "Jupiter in 6th House",  "text": "Growth through work and service. Often expansive vocation in helping fields. The shadow: overwork; the gift: meaningful labor.", "keywords": ["service growth", "abundant work"]},
        7:  {"title": "Jupiter in 7th House",  "text": "Growth through partnership. Marriage to someone wise, foreign, or larger-than-life. The work: receiving the partner's gift without enlarging it into worship.", "keywords": ["partnership growth", "relational expansion"]},
        8:  {"title": "Jupiter in 8th House",  "text": "Growth through depth, transformation, shared resources. Insurance, inheritance, healing work. The shadow: over-dependence on others' resources; the gift: psychological depth.", "keywords": ["depth growth", "transformative wealth"]},
        9:  {"title": "Jupiter in 9th House",  "text": "Jupiter at home. Growth through travel, philosophy, teaching, foreign lands. Native expansion. The work: arriving as well as leaving.", "keywords": ["native expansion", "philosophical growth"]},
        10: {"title": "Jupiter in 10th House", "text": "Growth through public role and career. Often a 'fortunate' vocation. The shadow: outsizing the role; the gift: visible success that benefits many.", "keywords": ["public expansion", "vocational growth"]},
        11: {"title": "Jupiter in 11th House", "text": "Growth through community, friends, causes. Network as wealth. The work: protecting friendship from instrumentality.", "keywords": ["community abundance", "humanitarian growth"]},
        12: {"title": "Jupiter in 12th House", "text": "Growth through inner life, retreat, mystical practice. Hidden generosity, behind-the-scenes giving. The work: bringing some of the inner abundance into ordinary day.", "keywords": ["hidden growth", "mystical abundance"]},
    },

    # ═══ SATURN — where you commit and master ══════════════════════════
    "Saturn": {
        1:  {"title": "Saturn in 1st House",  "text": "Discipline visible in the body and personality. Often physically reserved, mature beyond age. The work: lightening the load you carry as identity.", "keywords": ["self-discipline", "mature presence"]},
        2:  {"title": "Saturn in 2nd House",  "text": "Discipline applied to resources, body, value. Slow building; lessons in self-worth. The work: knowing you are not what you've earned.", "keywords": ["resource discipline", "earned worth"]},
        3:  {"title": "Saturn in 3rd House",  "text": "Discipline applied to mind and speech. Slow learner who becomes deep teacher. Sibling responsibilities possible. The work: trusting your own thinking.", "keywords": ["disciplined mind", "structured speech"]},
        4:  {"title": "Saturn in 4th House",  "text": "Discipline applied to home and ancestry. Heavy family lineage, possible father absence/severity. The work: building a home you genuinely belong to, even if you had to invent it.", "keywords": ["ancestral structure", "self-built home"]},
        5:  {"title": "Saturn in 5th House",  "text": "Discipline applied to creativity, romance, children. Late-blooming joy; serious play. The work: letting the child within breathe without the inner critic running rehearsals.", "keywords": ["disciplined creativity", "earned joy"]},
        6:  {"title": "Saturn in 6th House",  "text": "Saturn at home (joy). Discipline native in work, self-care, craft. Mastery through daily practice. The shadow: worrying about being good enough; the gift: reliable competence.", "keywords": ["native work-discipline", "craft mastery"]},
        7:  {"title": "Saturn in 7th House",  "text": "Discipline applied to partnership. Late marriage, age difference, or commitment-as-vocation. The work: love that isn't bartered for security.", "keywords": ["committed partnership", "relational discipline"]},
        8:  {"title": "Saturn in 8th House",  "text": "Discipline applied to depth, intimacy, shared resources. Slow trust; serious money. The work: surrender alongside structure.", "keywords": ["depth discipline", "earned trust"]},
        9:  {"title": "Saturn in 9th House",  "text": "Discipline applied to philosophy and meaning. You earn your worldview through testing. Authority through long-arc learning. The work: humility before mystery.", "keywords": ["earned wisdom", "philosophical discipline"]},
        10: {"title": "Saturn in 10th House", "text": "Saturn at home (joy in 10th). Native call to public role, career, mastery. Authority comes naturally — and weighs accordingly. The work: a self off the public stage.", "keywords": ["vocational mastery", "earned authority"]},
        11: {"title": "Saturn in 11th House", "text": "Discipline applied to community and future vision. You are the responsible elder of the friend group. The work: receiving from the community as well as serving it.", "keywords": ["community elder", "structured vision"]},
        12: {"title": "Saturn in 12th House", "text": "Discipline applied to inner life and what is hidden. Spiritual practice as structure. The shadow: withdrawing too far, trying to control what can only be trusted; the gift: mysticism with form.", "keywords": ["hidden discipline", "structured spirit"]},
    },

    # ═══ URANUS — where you break through ═══════════════════════════════
    "Uranus": {
        1:  {"title": "Uranus in 1st House",  "text": "Identity is unconventional, unpredictable, electric. You can't be a category. The work: stability the rebel can rest inside.", "keywords": ["unconventional self", "electric presence"]},
        2:  {"title": "Uranus in 2nd House",  "text": "Sudden shifts in resources, value, body. Income can be unconventional (tech, gig, breakthrough). The work: ground inside the volatility.", "keywords": ["unstable wealth", "value disruptor"]},
        3:  {"title": "Uranus in 3rd House",  "text": "Mind that strikes like lightning. Original speech and writing. A restless, fast mind. The work: stillness alongside the spark.", "keywords": ["lightning mind", "original speech"]},
        4:  {"title": "Uranus in 4th House",  "text": "Disrupted roots — moving often, unconventional family, sudden home shifts. The work: making home portable, made of practice rather than place.", "keywords": ["disrupted roots", "wandering home"]},
        5:  {"title": "Uranus in 5th House",  "text": "Unconventional creativity, sudden romance, surprising children. Play feels electric. The work: showing up to the work even without inspiration's lightning.", "keywords": ["electric creativity", "unconventional romance"]},
        6:  {"title": "Uranus in 6th House",  "text": "Unconventional work, unusual daily rhythms, breakthroughs in routine. The shadow: restlessness with routine; the gift: innovating ordinary work.", "keywords": ["work disruptor", "unconventional routines"]},
        7:  {"title": "Uranus in 7th House",  "text": "Sudden partnerships, unconventional marriages, breakthrough relating. Need for autonomy inside love. The work: staying through the steady-state.", "keywords": ["unconventional partnership", "free relating"]},
        8:  {"title": "Uranus in 8th House",  "text": "Sudden transformations, unusual intimacy, breakthrough in shared resources. Taboos broken honestly. The work: integrating the lightning before the next bolt.", "keywords": ["transformative break", "taboo lightning"]},
        9:  {"title": "Uranus in 9th House",  "text": "Sudden travel, unconventional philosophy, breakthrough teaching. You may invent your own faith. The work: not chasing novelty as substitute for truth.", "keywords": ["philosophical lightning", "free thinker"]},
        10: {"title": "Uranus in 10th House", "text": "Unconventional career, sudden public shifts, breakthrough vocation. The shadow: instability in public role; the gift: pioneering work that opens doors for others.", "keywords": ["pioneering career", "public disruption"]},
        11: {"title": "Uranus in 11th House", "text": "Uranus at home. Native vision; community as innovation. Friends from many worlds. The work: rooted relationships alongside open networks.", "keywords": ["native visionary", "innovative community"]},
        12: {"title": "Uranus in 12th House", "text": "Sudden insights from the unconscious. Mystical breakthroughs, surprising spiritual experiences. The work: integrating without dissociating.", "keywords": ["mystical insight", "hidden lightning"]},
    },

    # ═══ NEPTUNE — where you dissolve ═══════════════════════════════════
    "Neptune": {
        1:  {"title": "Neptune in 1st House",  "text": "Identity is fluid, dreamlike, hard to pin. People project on you. The work: a self firm enough to receive the projections without becoming them.", "keywords": ["fluid identity", "mystic presence"]},
        2:  {"title": "Neptune in 2nd House",  "text": "Resources blurred — money mysteries, value confusion, possible unrealistic finances. The work: clear seeing where wealth meets meaning.", "keywords": ["fluid resources", "value mystic"]},
        3:  {"title": "Neptune in 3rd House",  "text": "Imaginative mind, poetic speech, blurred details. Dream-like communication. The work: precision alongside imagination.", "keywords": ["poetic mind", "image speaker"]},
        4:  {"title": "Neptune in 4th House",  "text": "Family with mystery — unclear story, idealised or hidden parent, ancestral mysticism. The work: clarity about your own roots, story by story.", "keywords": ["mystical roots", "family mystery"]},
        5:  {"title": "Neptune in 5th House",  "text": "Romantic idealism, creative inspiration, dream-children. Art as devotion. The shadow: idealising lovers; the gift: art that opens hearts.", "keywords": ["romantic mystic", "creative inspiration"]},
        6:  {"title": "Neptune in 6th House",  "text": "Service as devotion, caring work, a quiet sensitivity to everyday life. The shadow: blurry boundaries at work; the gift: tending what others can't see.", "keywords": ["caring work", "devotional service"]},
        7:  {"title": "Neptune in 7th House",  "text": "Partner as savior or saint — or as illusion. Romantic idealism. The work: seeing the actual person beneath the projection.", "keywords": ["idealised partner", "mystical bond"]},
        8:  {"title": "Neptune in 8th House",  "text": "Mystical depth, psychic perception, dissolution through intimacy. Possible confusion in shared resources. The work: clarity even in the depths.", "keywords": ["psychic depth", "transformative dissolution"]},
        9:  {"title": "Neptune in 9th House",  "text": "Mystical philosophy, spiritual quest, foreign devotion. You may follow gurus. The work: discernment alongside surrender.", "keywords": ["mystic philosopher", "spiritual seeker"]},
        10: {"title": "Neptune in 10th House", "text": "Public role with a mystical or artistic dimension. Your image can blur, and people may see in you what they hope to see. The work: a clear vocation underneath the haze.", "keywords": ["mystic vocation", "public dream"]},
        11: {"title": "Neptune in 11th House", "text": "Friends as soulmates, community as sangha. Idealised collective. The work: discernment in groups; not all visions land.", "keywords": ["community mystic", "collective dream"]},
        12: {"title": "Neptune in 12th House", "text": "Neptune at home. Native mystic — boundaries permeable from birth. Strong dreams, deep prayer life, oceanic awareness. The work: clear boundaries alongside the openness.", "keywords": ["native mystic", "oceanic awareness"]},
    },

    # ═══ PLUTO — where you transform ════════════════════════════════════
    "Pluto": {
        1:  {"title": "Pluto in 1st House",  "text": "Identity transformed across life. Intense presence; people feel your power. The work: not equating power with control.", "keywords": ["transformative presence", "intense identity"]},
        2:  {"title": "Pluto in 2nd House",  "text": "Resources transformed — fortune lost and rebuilt, value redefined. Money as power. The work: worth not tied to possessions.", "keywords": ["resource transformation", "value power"]},
        3:  {"title": "Pluto in 3rd House",  "text": "Mind that goes deep, words that carry weight. Possible sibling shadow. The work: speaking precisely, since your words have force.", "keywords": ["depth mind", "powerful speech"]},
        4:  {"title": "Pluto in 4th House",  "text": "Family transformed by depth, secrets, generational pain. You may be the one who heals the line. The work: not replicating what you came to transform.", "keywords": ["ancestral healer", "family depth"]},
        5:  {"title": "Pluto in 5th House",  "text": "Creativity, romance, children touched by intensity. Art that disturbs and heals. The work: play alongside the depth.", "keywords": ["transformative creativity", "intense romance"]},
        6:  {"title": "Pluto in 6th House",  "text": "Work and daily care transformed. A healer's path is possible. Crisis as catalyst. The work: gentleness inside the rigour.", "keywords": ["work transformation", "healer"]},
        7:  {"title": "Pluto in 7th House",  "text": "Partnership as transformation. Intense bonds, possible power dynamics, love as alchemy. The work: keeping a self inside the merging.", "keywords": ["transformative bond", "intimate power"]},
        8:  {"title": "Pluto in 8th House",  "text": "Pluto at home. Native depth-worker. Sex, endings and rebirth, taboos, shared resources are your territory. The work: bringing some light into the dark.", "keywords": ["native depth", "transformative force"]},
        9:  {"title": "Pluto in 9th House",  "text": "Belief and meaning transformed across life. Worldview reshaped by experience. The work: holding truth lightly even when it has cost much to find.", "keywords": ["truth transformation", "philosophical depth"]},
        10: {"title": "Pluto in 10th House", "text": "Public role transformed; powerful career possible. Possible authority struggles. The work: power that serves, not power that consumes.", "keywords": ["public power", "vocational transformation"]},
        11: {"title": "Pluto in 11th House", "text": "Community transformed through your presence. Friends through crisis. The work: not making every group political; some friendships are simply friendship.", "keywords": ["community power", "transformative collective"]},
        12: {"title": "Pluto in 12th House", "text": "Hidden depths, secret transformations, the unconscious worked deeply. Karma surfaces. The work: bringing what's underground into honest daylight.", "keywords": ["hidden transformation", "unconscious power"]},
    },

    # ═══ NORTH NODE — where soul direction lands ═══════════════════════
    "North Node": {
        1:  {"title": "North Node in 1st House",  "text": "Soul direction: claim yourself. Stop vanishing into others. South Node 7th: you over-relied on partnership.", "keywords": ["self-claim", "individuation"]},
        2:  {"title": "North Node in 2nd House",  "text": "Soul direction: build your own resources, body, value. South Node 8th: you over-depended on shared resources / others' depth.", "keywords": ["self-resourcing", "embodiment"]},
        3:  {"title": "North Node in 3rd House",  "text": "Soul direction: local mind, daily curiosity, small conversations. South Node 9th: you mistook one big truth for the whole.", "keywords": ["curiosity", "local"]},
        4:  {"title": "North Node in 4th House",  "text": "Soul direction: home, family, inner foundation. South Node 10th: you sought identity through career and public role.", "keywords": ["root work", "private home"]},
        5:  {"title": "North Node in 5th House",  "text": "Soul direction: claim your creative joy. Personal expression. South Node 11th: you hid in the group.", "keywords": ["creative claim", "joy"]},
        6:  {"title": "North Node in 6th House",  "text": "Soul direction: practical service, body care, daily craft. South Node 12th: you dissolved into rescue / withdrawal.", "keywords": ["practical service", "embodied"]},
        7:  {"title": "North Node in 7th House",  "text": "Soul direction: real partnership, fair exchange. South Node 1st: you defaulted to going alone.", "keywords": ["partnership", "exchange"]},
        8:  {"title": "North Node in 8th House",  "text": "Soul direction: surrender, intimacy, shared resources. South Node 2nd: you held too tightly to what was 'mine'.", "keywords": ["surrender", "depth"]},
        9:  {"title": "North Node in 9th House",  "text": "Soul direction: the larger view, journey, meaning. South Node 3rd: you got lost in trivia and proximity.", "keywords": ["meaning", "horizon"]},
        10: {"title": "North Node in 10th House", "text": "Soul direction: claim your vocation, public role. South Node 4th: you over-relied on the safety of home.", "keywords": ["vocation", "public claim"]},
        11: {"title": "North Node in 11th House", "text": "Soul direction: the collective, future vision, community. South Node 5th: you over-relied on personal recognition.", "keywords": ["collective", "future"]},
        12: {"title": "North Node in 12th House", "text": "Soul direction: surrender, dissolution, devotion. South Node 6th: you over-relied on order and being useful.", "keywords": ["surrender", "spirit"]},
    },

    # ═══ SOUTH NODE — the familiar room you return to by habit; read with
    # the North Node in the opposite house. ════════════════════════════
    "South Node": {
        1:  {"title": "South Node in 1st House",  "text": "Familiar ground: your own will, your own way, doing it yourself. It is a real strength, and also the place you return to by habit. The North Node in the 7th house asks you to let partners and other viewpoints shape what you do.", "keywords": ["self-reliance", "familiar ground"]},
        2:  {"title": "South Node in 2nd House",  "text": "Familiar ground: your own money, comforts and what you already have. It is a real strength, and also the place you return to by habit. The North Node in the 8th house asks you to share, to trust and to let things change together with others.", "keywords": ["security", "familiar ground"]},
        3:  {"title": "South Node in 3rd House",  "text": "Familiar ground: facts, conversation and the well-known daily circle. It is a real strength, and also the place you return to by habit. The North Node in the 9th house asks you to look for meaning, travel further and choose a belief to live by.", "keywords": ["information", "familiar ground"]},
        4:  {"title": "South Node in 4th House",  "text": "Familiar ground: home, family and the private, protected life. It is a real strength, and also the place you return to by habit. The North Node in the 10th house asks you to step into a public role and build something the world can see.", "keywords": ["home", "familiar ground"]},
        5:  {"title": "South Node in 5th House",  "text": "Familiar ground: personal fun, romance and being at the centre. It is a real strength, and also the place you return to by habit. The North Node in the 11th house asks you to give your talents to friends, a community and a shared future.", "keywords": ["self-expression", "familiar ground"]},
        6:  {"title": "South Node in 6th House",  "text": "Familiar ground: work, routines, being useful and fixing things. It is a real strength, and also the place you return to by habit. The North Node in the 12th house asks you to rest, trust what cannot be planned and make room for the inner life.", "keywords": ["usefulness", "familiar ground"]},
        7:  {"title": "South Node in 7th House",  "text": "Familiar ground: partners, agreements and adapting to others. It is a real strength, and also the place you return to by habit. The North Node in the 1st house asks you to find out what you want and act on it yourself.", "keywords": ["adapting", "familiar ground"]},
        8:  {"title": "South Node in 8th House",  "text": "Familiar ground: intensity, crisis and what is shared with others. It is a real strength, and also the place you return to by habit. The North Node in the 2nd house asks you to build your own values and find calm in simple things.", "keywords": ["intensity", "familiar ground"]},
        9:  {"title": "South Node in 9th House",  "text": "Familiar ground: big beliefs, far horizons and having the answer. It is a real strength, and also the place you return to by habit. The North Node in the 3rd house asks you to ask questions, listen and stay curious about what is close by.", "keywords": ["conviction", "familiar ground"]},
        10: {"title": "South Node in 10th House", "text": "Familiar ground: career, status and the public role. It is a real strength, and also the place you return to by habit. The North Node in the 4th house asks you to tend your home, your roots and your private feelings.", "keywords": ["status", "familiar ground"]},
        11: {"title": "South Node in 11th House", "text": "Familiar ground: groups, causes and blending into the crowd. It is a real strength, and also the place you return to by habit. The North Node in the 5th house asks you to step forward, create and claim your own joy.", "keywords": ["the group", "familiar ground"]},
        12: {"title": "South Node in 12th House", "text": "Familiar ground: retreat, imagination and fading into the background. It is a real strength, and also the place you return to by habit. The North Node in the 6th house asks you to give your care a daily shape: routines, the body, useful work.", "keywords": ["retreat", "familiar ground"]},
    },

    # ═══ CHIRON — where the wound becomes medicine ═════════════════════
    "Chiron": {
        1:  {"title": "Chiron in 1st House",  "text": "Wound: the body, the first impression, the very fact of being. Gift: helping others reclaim their right to be.", "keywords": ["body wound", "presence healer"]},
        2:  {"title": "Chiron in 2nd House",  "text": "Wound: around worth, money, embodiment. Gift: helping others meet their value.", "keywords": ["worth wound", "value healer"]},
        3:  {"title": "Chiron in 3rd House",  "text": "Wound: in voice, learning, sibling space. Gift: helping others find their words.", "keywords": ["voice wound", "communication healer"]},
        4:  {"title": "Chiron in 4th House",  "text": "Wound: in family, mothering, belonging. Gift: creating safety others have never known.", "keywords": ["family wound", "safety healer"]},
        5:  {"title": "Chiron in 5th House",  "text": "Wound: around being seen, creative expression, romance, children. Gift: holding others' creative emergence.", "keywords": ["visibility wound", "creative healer"]},
        6:  {"title": "Chiron in 6th House",  "text": "Wound: in body, work, daily routine. Gift: tending what others have written off.", "keywords": ["body wound", "service healer"]},
        7:  {"title": "Chiron in 7th House",  "text": "Wound: in partnership, fairness. Gift: holding space for hard-to-speak relational truths.", "keywords": ["partnership wound", "relational healer"]},
        8:  {"title": "Chiron in 8th House",  "text": "Wound: in trust, intimacy, power. Gift: walking others through their underworld.", "keywords": ["trust wound", "depth healer"]},
        9:  {"title": "Chiron in 9th House",  "text": "Wound: in faith, meaning, belonging to a tradition. Gift: helping others find their own truth.", "keywords": ["faith wound", "meaning healer"]},
        10: {"title": "Chiron in 10th House", "text": "Wound: in authority, achievement, being taken seriously. Gift: holding others' ambitions with compassion.", "keywords": ["authority wound", "vocational healer"]},
        11: {"title": "Chiron in 11th House", "text": "Wound: in belonging / being different. Gift: making space for other outsiders.", "keywords": ["belonging wound", "community healer"]},
        12: {"title": "Chiron in 12th House", "text": "Wound: spiritual lostness, ancestral pain. Gift: presence for others in their own lostness.", "keywords": ["spiritual wound", "compassion healer"]},
    },
}


def interpret_planet_in_house(planet: str, house: int) -> Dict:
    """Look up a (planet, house) combo in the request language, with fallback."""
    lang = current_lang()
    table = localized(INTERPRETATIONS, "planet_in_house", "INTERPRETATIONS", lang)
    if planet in table and house in table[planet]:
        return dict(table[planet][house])
    if lang != "en":
        kw = dict(planet=nl.planet(lang, planet), n=nl.house_n(lang, house),
                  area=nl.house_area(lang, house) or "")
        return {
            "title": nl.t(lang, "house_fallback_title", **kw),
            "text": nl.t(lang, "house_fallback_text", **kw),
            "keywords": [kw["planet"], nl.house_label(lang, house)],
        }
    return {
        "title": f"{planet} in {house}{_ord(house)} House",
        "text": (
            f"{planet} expresses through the life area of {HOUSE_THEMES.get(house, '')}. "
            f"Read it together with the sign placement for the full picture."
        ),
        "keywords": [planet.lower(), f"{house}{_ord(house)} house"],
    }


def _ord(n: int) -> str:
    if 10 <= n % 100 <= 20: return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
