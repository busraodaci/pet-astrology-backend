"""
Synastry texts (EN / TR / RU / ZH / CS / HI) for astro_calculator.calculate_synastry.

Two blocks per cross-chart aspect, written for two charts (never the natal
single-chart library, which speaks about one person's inner life):

  interpretation         the relationship lens — what this kind of contact
                         means for a couple, friends, family, colleagues or a
                         pet and its human (relationship_type);
  aspect_interpretation  {title, meaning, keywords}: "your X and their Y".

Grammar: planet names only appear where they need no inflection
(TR "Senin {p} yerleşimin", RU "У тебя {p}, у второго человека — {q}",
ZH no inflection). Owner rules: no "challenging" wording (hard aspects are
growth points), no health claims, no fatalism, deterministic text.
"""

import re
from typing import Dict, List, Optional

import natal_i18n as nl
from planet_voices import voice as planet_voice

# ─── Relationship types ──────────────────────────────────────────────
TYPES = ("romantic", "friendship", "family", "work", "pet_owner", "general")
_ALIASES = {
    "romantic": "romantic", "romance": "romantic", "love": "romantic", "partner": "romantic",
    "partners": "romantic", "couple": "romantic", "spouse": "romantic", "dating": "romantic",
    "friendship": "friendship", "friend": "friendship", "friends": "friendship",
    "family": "family", "parent": "family", "parent_child": "family", "sibling": "family",
    "siblings": "family", "child": "family", "relative": "family",
    "work": "work", "business": "work", "colleague": "work", "colleagues": "work",
    "professional": "work", "coworker": "work",
    "pet_owner": "pet_owner", "pet": "pet_owner", "pet-owner": "pet_owner",
    "general": "general",
}


def normalize_type(relationship_type: Optional[str]) -> str:
    key = str(relationship_type or "").strip().lower().replace(" ", "_")
    return _ALIASES.get(key, "general")


# ─── Aspect classes ──────────────────────────────────────────────────
BINDING = frozenset(("Saturn", "Pluto"))
MALEFICS = frozenset(("Mars", "Saturn", "Pluto"))


def aspect_class(p1: str, p2: str, aspect: str) -> str:
    """flow · steady · blend · bind · growth · subtle (no 'challenging')."""
    pair = {p1, p2}
    if aspect in ("Trine", "Sextile"):
        return "steady" if pair & BINDING else "flow"
    if aspect == "Conjunction":
        if p1 in MALEFICS and p2 in MALEFICS:
            return "growth"
        return "bind" if pair & BINDING else "blend"
    if aspect == "Semisextile":
        return "subtle"
    return "growth"


# ─── Relationship-lens sentences: TYPE_LINES[lang][type][class] ──────
TYPE_LINES: Dict[str, Dict[str, Dict[str, str]]] = {
    "en": {
        "romantic": {
            "flow": "As a couple, this is an easy current: affection and understanding come naturally here.",
            "steady": "As a couple, this contact brings steadiness: it builds trust slowly and helps love last.",
            "blend": "As a couple, these energies merge: this is where you feel most bound up in each other.",
            "bind": "As a couple, this contact carries weight and loyalty: it can feel serious at times, and it rewards patience and commitment.",
            "growth": "As a couple, this is a growth point: the friction asks you both to listen and adjust, and it teaches you a lot about each other.",
            "subtle": "As a couple, this is a quiet thread you may notice more as time goes on.",
        },
        "friendship": {
            "flow": "In your friendship, this is easy common ground: time together feels natural and light.",
            "steady": "In your friendship, this contact makes you dependable for each other — the kind of friendship that lasts.",
            "blend": "In your friendship, you strongly recognise yourselves in each other here.",
            "bind": "In your friendship, this contact gives the bond weight: you take each other seriously and show up for each other.",
            "growth": "In your friendship, this is a growth point: you see things differently here, and honest talk turns that into respect.",
            "subtle": "In your friendship, this is a quiet thread that adds a little extra understanding.",
        },
        "family": {
            "flow": "In your family bond, this is a place of easy understanding: you feel at home with each other here.",
            "steady": "In your family bond, this contact brings reliability: you can count on each other.",
            "blend": "In your family bond, you share this theme closely, and family patterns show strongly here.",
            "bind": "In your family bond, this contact carries duty and loyalty: it can feel heavy at times, and it grows deep roots.",
            "growth": "In your family bond, this is a growth point: old patterns can rub here, and patience and clear words help you both grow.",
            "subtle": "In your family bond, this is a quiet thread of shared understanding.",
        },
        "work": {
            "flow": "Working together, this is easy cooperation: you complement each other without much effort.",
            "steady": "Working together, this contact brings reliability and a shared sense of responsibility.",
            "blend": "Working together, your approaches merge, so you can push the same goal strongly.",
            "bind": "Working together, this contact brings structure and seriousness: roles and agreements matter here.",
            "growth": "Working together, this is a growth point: different working styles meet here, and clear agreements turn friction into progress.",
            "subtle": "Working together, this is a quiet thread that helps small things run smoothly.",
        },
        "general": {
            "flow": "This is an easy current between you: understanding comes naturally here.",
            "steady": "This contact brings steadiness: trust between you builds slowly and lasts.",
            "blend": "These energies merge between you: here you strongly colour each other.",
            "bind": "This contact carries weight and loyalty: it rewards patience.",
            "growth": "This is a growth point between you: the friction teaches you both to listen and adjust.",
            "subtle": "This is a quiet thread between you that you may notice over time.",
        },
    },
    "tr": {
        "romantic": {
            "flow": "Bir çift olarak burada kolay bir akış var: sevgi ve anlayış kendiliğinden geliyor.",
            "steady": "Bir çift olarak bu temas size istikrar getiriyor: güveni yavaş yavaş inşa ediyor ve sevginin kalıcı olmasına yardım ediyor.",
            "blend": "Bir çift olarak bu enerjiler kaynaşıyor: birbirinize en çok bağlı hissettiğiniz yer burası.",
            "bind": "Bir çift olarak bu temas ağırlık ve sadakat taşıyor: zaman zaman ciddi hissettirebilir, sabrı ve bağlılığı ödüllendirir.",
            "growth": "Bir çift olarak bu bir gelişim noktası: buradaki sürtünme ikinizden de dinlemenizi ve uyum sağlamanızı istiyor ve size birbiriniz hakkında çok şey öğretiyor.",
            "subtle": "Bir çift olarak bu, zaman geçtikçe daha çok fark edebileceğiniz sessiz bir bağ.",
        },
        "friendship": {
            "flow": "Arkadaşlığınızda burası kolay bir ortak zemin: birlikte geçen zaman doğal ve hafif hissettiriyor.",
            "steady": "Arkadaşlığınızda bu temas sizi birbiriniz için güvenilir kılıyor — uzun yıllar süren türden bir dostluk.",
            "blend": "Arkadaşlığınızda burada birbirinizde kendinizi güçlü biçimde tanıyorsunuz.",
            "bind": "Arkadaşlığınızda bu temas bağa ağırlık katıyor: birbirinizi ciddiye alıyor ve birbiriniz için orada oluyorsunuz.",
            "growth": "Arkadaşlığınızda bu bir gelişim noktası: burada olaylara farklı bakıyorsunuz ve dürüst konuşmak bunu saygıya dönüştürüyor.",
            "subtle": "Arkadaşlığınızda bu, aranızdaki anlayışa biraz daha derinlik katan sessiz bir bağ.",
        },
        "family": {
            "flow": "Aile bağınızda burası kolay bir anlayış alanı: burada birbirinizin yanında kendinizi evinizde hissediyorsunuz.",
            "steady": "Aile bağınızda bu temas güvenilirlik getiriyor: birbirinize güvenebilirsiniz.",
            "blend": "Aile bağınızda bu temayı yakından paylaşıyorsunuz; aile kalıpları burada güçlü biçimde görünüyor.",
            "bind": "Aile bağınızda bu temas görev ve sadakat taşıyor: zaman zaman ağır hissettirebilir ve derin kökler salar.",
            "growth": "Aile bağınızda bu bir gelişim noktası: eski kalıplar burada sürtünebilir; sabır ve açık sözler ikinizin de büyümesine yardım eder.",
            "subtle": "Aile bağınızda bu, ortak bir anlayışın sessiz bir ipliği.",
        },
        "work": {
            "flow": "Birlikte çalışırken burası kolay bir işbirliği: çok çaba harcamadan birbirinizi tamamlıyorsunuz.",
            "steady": "Birlikte çalışırken bu temas güvenilirlik ve ortak bir sorumluluk duygusu getiriyor.",
            "blend": "Birlikte çalışırken yaklaşımlarınız kaynaşıyor; aynı hedefi birlikte güçlü biçimde ileri taşıyabilirsiniz.",
            "bind": "Birlikte çalışırken bu temas yapı ve ciddiyet getiriyor: burada roller ve anlaşmalar önemli.",
            "growth": "Birlikte çalışırken bu bir gelişim noktası: burada farklı çalışma tarzları buluşuyor ve net anlaşmalar sürtünmeyi ilerlemeye dönüştürüyor.",
            "subtle": "Birlikte çalışırken bu, küçük işlerin sorunsuz yürümesine yardım eden sessiz bir bağ.",
        },
        "general": {
            "flow": "Aranızda kolay bir akış var: burada anlayış kendiliğinden geliyor.",
            "steady": "Bu temas istikrar getiriyor: aranızdaki güven yavaş yavaş oluşuyor ve kalıcı oluyor.",
            "blend": "Bu enerjiler aranızda kaynaşıyor: burada birbirinizi güçlü biçimde renklendiriyorsunuz.",
            "bind": "Bu temas ağırlık ve sadakat taşıyor: sabrı ödüllendirir.",
            "growth": "Bu aranızdaki bir gelişim noktası: sürtünme ikinize de dinlemeyi ve uyum sağlamayı öğretiyor.",
            "subtle": "Bu, zamanla fark edebileceğiniz sessiz bir bağ.",
        },
    },
    "ru": {
        "romantic": {
            "flow": "Для вашей пары это лёгкое течение: нежность и понимание приходят здесь сами собой.",
            "steady": "Для вашей пары этот контакт даёт устойчивость: доверие растёт постепенно и помогает любви длиться.",
            "blend": "Для вашей пары эти энергии сливаются: здесь вы чувствуете самую сильную связь друг с другом.",
            "bind": "Для вашей пары этот контакт несёт вес и верность: порой он ощущается серьёзно и вознаграждает терпение и преданность.",
            "growth": "Для вашей пары это точка роста: трение здесь просит обоих слушать и подстраиваться и многому учит вас друг о друге.",
            "subtle": "Для вашей пары это тихая нить, которую вы со временем будете замечать всё больше.",
        },
        "friendship": {
            "flow": "В вашей дружбе это лёгкая общая почва: время вместе проходит естественно и легко.",
            "steady": "В вашей дружбе этот контакт делает вас надёжной опорой друг для друга — такая дружба длится годами.",
            "blend": "В вашей дружбе здесь вы сильно узнаёте себя друг в друге.",
            "bind": "В вашей дружбе этот контакт придаёт связи вес: вы относитесь друг к другу всерьёз и приходите на помощь.",
            "growth": "В вашей дружбе это точка роста: здесь вы смотрите на вещи по-разному, а честный разговор превращает это в уважение.",
            "subtle": "В вашей дружбе это тихая нить, которая добавляет немного понимания.",
        },
        "family": {
            "flow": "В вашей семейной связи это место лёгкого понимания: здесь вам друг с другом как дома.",
            "steady": "В вашей семейной связи этот контакт даёт надёжность: вы можете друг на друга положиться.",
            "blend": "В вашей семейной связи вы тесно разделяете эту тему, и семейные привычки здесь видны особенно ярко.",
            "bind": "В вашей семейной связи этот контакт несёт долг и верность: порой он ощущается тяжёлым и пускает глубокие корни.",
            "growth": "В вашей семейной связи это точка роста: здесь могут тереться старые привычки, а терпение и ясные слова помогают расти обоим.",
            "subtle": "В вашей семейной связи это тихая нить общего понимания.",
        },
        "work": {
            "flow": "В совместной работе это лёгкое сотрудничество: вы дополняете друг друга без особых усилий.",
            "steady": "В совместной работе этот контакт даёт надёжность и общее чувство ответственности.",
            "blend": "В совместной работе ваши подходы сливаются, и вы можете мощно продвигать общую цель.",
            "bind": "В совместной работе этот контакт приносит структуру и серьёзность: здесь важны роли и договорённости.",
            "growth": "В совместной работе это точка роста: здесь встречаются разные стили работы, а ясные договорённости превращают трение в движение вперёд.",
            "subtle": "В совместной работе это тихая нить, благодаря которой мелочи идут гладко.",
        },
        "general": {
            "flow": "Между вами здесь лёгкое течение: понимание приходит само собой.",
            "steady": "Этот контакт даёт устойчивость: доверие между вами растёт постепенно и надолго.",
            "blend": "Эти энергии между вами сливаются: здесь вы сильно окрашиваете друг друга.",
            "bind": "Этот контакт несёт вес и верность и вознаграждает терпение.",
            "growth": "Это точка роста между вами: трение учит обоих слушать и подстраиваться.",
            "subtle": "Это тихая нить между вами, которую можно заметить со временем.",
        },
    },
    "zh": {
        "romantic": {
            "flow": "作为伴侣，这里是一股轻松的暖流：爱意与理解自然而然地出现。",
            "steady": "作为伴侣，这个相位带来稳定：信任慢慢建立，让爱更长久。",
            "blend": "作为伴侣，这些能量融为一体：这是你们感觉彼此最紧密相连的地方。",
            "bind": "作为伴侣，这个相位承载着分量与忠诚：有时会显得严肃，它回报耐心与承诺。",
            "growth": "作为伴侣，这是一个成长点：这里的摩擦请你们都去倾听、去调整，也让你们更了解彼此。",
            "subtle": "作为伴侣，这是一条安静的细线，随着时间推移你们会越来越察觉到它。",
        },
        "friendship": {
            "flow": "在你们的友谊里，这是轻松的共同点：相处自然又轻快。",
            "steady": "在你们的友谊里，这个相位让你们彼此可靠——是能维持多年的那种友情。",
            "blend": "在你们的友谊里，你们在这里强烈地从对方身上认出自己。",
            "bind": "在你们的友谊里，这个相位让这份情谊更有分量：你们认真对待彼此，需要时总会出现。",
            "growth": "在你们的友谊里，这是一个成长点：你们在这里看法不同，坦诚的交流会把它变成尊重。",
            "subtle": "在你们的友谊里，这是一条安静的细线，为你们多添一份理解。",
        },
        "family": {
            "flow": "在你们的亲情里，这里是轻松理解的地方：在这里你们彼此相处就像在家一样。",
            "steady": "在你们的亲情里，这个相位带来可靠：你们可以依靠彼此。",
            "blend": "在你们的亲情里，你们紧密地共享这一主题，家庭模式在这里表现得很明显。",
            "bind": "在你们的亲情里，这个相位承载着责任与忠诚：有时会显得沉重，也会扎下深根。",
            "growth": "在你们的亲情里，这是一个成长点：旧有的模式可能在这里摩擦，耐心和清楚的表达会帮助你们一起成长。",
            "subtle": "在你们的亲情里，这是一条共同理解的安静细线。",
        },
        "work": {
            "flow": "一起工作时，这里是轻松的合作：你们不费力就能互补。",
            "steady": "一起工作时，这个相位带来可靠与共同的责任感。",
            "blend": "一起工作时，你们的做法融为一体，可以合力强有力地推进同一个目标。",
            "bind": "一起工作时，这个相位带来结构与严肃：角色和约定在这里很重要。",
            "growth": "一起工作时，这是一个成长点：不同的工作风格在这里相遇，清楚的约定能把摩擦变成进展。",
            "subtle": "一起工作时，这是一条安静的细线，让小事顺利运转。",
        },
        "general": {
            "flow": "你们之间这里有一股轻松的暖流：理解自然而然地出现。",
            "steady": "这个相位带来稳定：你们之间的信任慢慢建立，而且持久。",
            "blend": "这些能量在你们之间融为一体：在这里你们强烈地影响着彼此。",
            "bind": "这个相位承载着分量与忠诚，它回报耐心。",
            "growth": "这是你们之间的一个成长点：摩擦教会你们都去倾听、去调整。",
            "subtle": "这是你们之间一条安静的细线，随时间可以察觉。",
        },
    },
    # Czech: plural "vy" for the two of you, never adjectives or past forms
    # that agree with a gender ("jste blízcí", "pomáhali").
    "cs": {
        "romantic": {
            "flow": "Pro váš pár je to lehký proud: náklonnost a porozumění tu přicházejí samy od sebe.",
            "steady": "Pro váš pár přináší tento kontakt stabilitu: důvěra roste pomalu a pomáhá lásce vydržet.",
            "blend": "Pro váš pár se tyto energie slévají: tady cítíte nejsilnější vzájemné spojení.",
            "bind": "Pro váš pár nese tento kontakt váhu a věrnost: občas může působit vážně a odměňuje trpělivost a oddanost.",
            "growth": "Pro váš pár je to bod růstu: tření tu od vás obou žádá naslouchat a přizpůsobit se a hodně vás o sobě navzájem naučí.",
            "subtle": "Pro váš pár je to tichá nit, které si časem budete všímat čím dál víc.",
        },
        "friendship": {
            "flow": "Ve vašem přátelství je to snadná společná půda: čas strávený spolu plyne přirozeně a lehce.",
            "steady": "Ve vašem přátelství z vás tento kontakt dělá vzájemnou oporu – takové přátelství vydrží roky.",
            "blend": "Ve vašem přátelství se tu v sobě navzájem silně poznáváte.",
            "bind": "Ve vašem přátelství dává tento kontakt poutu váhu: berete se navzájem vážně, a když je potřeba, jste tu pro sebe.",
            "growth": "Ve vašem přátelství je to bod růstu: na věci se tu díváte každý po svém a upřímný rozhovor z toho udělá respekt.",
            "subtle": "Ve vašem přátelství je to tichá nit, která přidává trochu porozumění navíc.",
        },
        "family": {
            "flow": "Ve vašem rodinném poutu je to místo snadného porozumění: tady jste spolu jako doma.",
            "steady": "Ve vašem rodinném poutu dává tento kontakt jistotu: můžete se na sebe spolehnout.",
            "blend": "Ve vašem rodinném poutu toto téma sdílíte velmi zblízka a rodinné vzorce se tu projevují silně.",
            "bind": "Ve vašem rodinném poutu nese tento kontakt povinnost a věrnost: občas může působit tíživě a zapouští hluboké kořeny.",
            "growth": "Ve vašem rodinném poutu je to bod růstu: staré vzorce se tu mohou třít a trpělivost a jasná slova pomáhají růst vám oběma.",
            "subtle": "Ve vašem rodinném poutu je to tichá nit vzájemného porozumění.",
        },
        "work": {
            "flow": "Při společné práci je to snadná souhra: doplňujete se bez velkého úsilí.",
            "steady": "V práci dává tento kontakt spolehlivost a sdílený smysl pro odpovědnost.",
            "blend": "V pracovním týmu se vaše přístupy slévají, takže můžete jeden cíl táhnout s velkou silou.",
            "bind": "V práci vnáší tento kontakt strukturu a vážnost: záleží tu na rolích a dohodách.",
            "growth": "V práci je to bod růstu: potkávají se tu různé pracovní styly a jasné dohody promění tření v pokrok.",
            "subtle": "V pracovním týmu je to tichá nit, díky které drobnosti běží hladce.",
        },
        "general": {
            "flow": "Mezi vámi je tu lehký proud: porozumění přichází samo od sebe.",
            "steady": "Tento kontakt přináší stabilitu: důvěra mezi vámi roste pomalu a vydrží.",
            "blend": "Tyto energie se mezi vámi slévají: tady se navzájem silně ovlivňujete.",
            "bind": "Tento kontakt nese váhu a věrnost a odměňuje trpělivost.",
            "growth": "Je to bod růstu mezi vámi: tření vás oba učí naslouchat a přizpůsobit se.",
            "subtle": "Je to tichá nit mezi vámi, které si můžete časem všimnout.",
        },
    },
    # Hindi: "आप दोनों" without gendered verb endings where a rephrase works.
    "hi": {
        "romantic": {
            "flow": "जोड़े के रूप में यहाँ एक सहज धारा है: स्नेह और समझ यहाँ अपने-आप आते हैं।",
            "steady": "जोड़े के रूप में यह संपर्क स्थिरता लाता है: भरोसा धीरे-धीरे बनता है और प्यार को लंबे समय तक टिके रहने में मदद करता है।",
            "blend": "जोड़े के रूप में ये ऊर्जाएँ घुल-मिल जाती हैं: यहीं आप दोनों के बीच का जुड़ाव सबसे गहरा महसूस होता है।",
            "bind": "जोड़े के रूप में यह संपर्क वज़न और वफ़ादारी लिए हुए है: कभी-कभी यह गंभीर लग सकता है, और यह धैर्य और प्रतिबद्धता का फल देता है।",
            "growth": "जोड़े के रूप में यह एक विकास बिंदु है: यहाँ का घर्षण आप दोनों से सुनने और तालमेल बिठाने को कहता है, और आपको एक-दूसरे के बारे में बहुत कुछ सिखाता है।",
            "subtle": "जोड़े के रूप में यह एक शांत धागा है, जिस पर समय के साथ आपका ध्यान और ज़्यादा जा सकता है।",
        },
        "friendship": {
            "flow": "आपकी दोस्ती में यह एक सहज साझा ज़मीन है: साथ बिताया समय स्वाभाविक और हल्का लगता है।",
            "steady": "आपकी दोस्ती में यह संपर्क आप दोनों को एक-दूसरे का भरोसेमंद सहारा बनाता है — ऐसी दोस्ती बरसों चलती है।",
            "blend": "आपकी दोस्ती में यहाँ आप दोनों को एक-दूसरे में अपनी झलक साफ़ दिखती है।",
            "bind": "आपकी दोस्ती में यह संपर्क रिश्ते को वज़न देता है: यहाँ एक-दूसरे को गंभीरता से लेना और ज़रूरत पर साथ खड़े होना स्वाभाविक है।",
            "growth": "आपकी दोस्ती में यह एक विकास बिंदु है: यहाँ आप दोनों का नज़रिया अलग है, और खुली बातचीत इसे सम्मान में बदल देती है।",
            "subtle": "आपकी दोस्ती में यह एक शांत धागा है, जो समझ को थोड़ा और गहरा करता है।",
        },
        "family": {
            "flow": "आपके पारिवारिक रिश्ते में यह सहज समझ की जगह है: यहाँ एक-दूसरे के साथ घर जैसा अपनापन है।",
            "steady": "आपके पारिवारिक रिश्ते में यह संपर्क स्थिरता लाता है: यहाँ आप एक-दूसरे पर भरोसा कर सकते हैं।",
            "blend": "आपके पारिवारिक रिश्ते में यह विषय आप दोनों के बीच बहुत क़रीब से साझा है, और पारिवारिक पैटर्न यहाँ साफ़ दिखते हैं।",
            "bind": "आपके पारिवारिक रिश्ते में यह संपर्क कर्तव्य और वफ़ादारी लिए हुए है: कभी-कभी यह भारी लग सकता है, और इसकी जड़ें गहरी होती हैं।",
            "growth": "आपके पारिवारिक रिश्ते में यह एक विकास बिंदु है: पुराने पैटर्न यहाँ टकरा सकते हैं, और धैर्य और साफ़ शब्द आप दोनों को आगे बढ़ने में मदद करते हैं।",
            "subtle": "आपके पारिवारिक रिश्ते में यह साझा समझ का एक शांत धागा है।",
        },
        "work": {
            "flow": "साथ काम करते समय यह सहज सहयोग है: बिना ज़्यादा मेहनत के एक-दूसरे की कमी पूरी हो जाती है।",
            "steady": "साथ काम करते समय यह संपर्क भरोसा और ज़िम्मेदारी का साझा एहसास लाता है।",
            "blend": "साथ काम करते समय आपके तरीक़े घुल-मिल जाते हैं, इसलिए एक ही लक्ष्य को पूरी ताक़त से आगे बढ़ाया जा सकता है।",
            "bind": "साथ काम करते समय यह संपर्क ढाँचा और गंभीरता लाता है: यहाँ भूमिकाएँ और समझौते मायने रखते हैं।",
            "growth": "साथ काम करते समय यह एक विकास बिंदु है: यहाँ काम करने की अलग-अलग शैलियाँ मिलती हैं, और साफ़ समझौते घर्षण को प्रगति में बदल देते हैं।",
            "subtle": "साथ काम करते समय यह एक शांत धागा है, जिससे छोटे-छोटे काम आसानी से चलते हैं।",
        },
        "general": {
            "flow": "आप दोनों के बीच यहाँ एक सहज धारा है: समझ अपने-आप आती है।",
            "steady": "यह संपर्क स्थिरता लाता है: आपके बीच भरोसा धीरे-धीरे बनता है और टिकता है।",
            "blend": "ये ऊर्जाएँ आपके बीच घुल-मिल जाती हैं: यहाँ एक-दूसरे पर आप दोनों का असर गहरा है।",
            "bind": "यह संपर्क वज़न और वफ़ादारी लिए हुए है, और धैर्य का फल देता है।",
            "growth": "यह आपके बीच एक विकास बिंदु है: घर्षण आप दोनों को सुनना और तालमेल बिठाना सिखाता है।",
            "subtle": "यह आपके बीच एक शांत धागा है, जो समय के साथ नज़र आ सकता है।",
        },
    },
}

# ─── Iconic planet pairs (human relationships) ───────────────────────
# Key: frozenset of the two planets; "romantic_only" lines replace the
# neutral line when relationship_type == romantic.
PAIR_LINES: Dict[str, Dict[str, str]] = {
    "en": {
        "Moon|Sun": "Sun–Moon contacts are a classic sign of two people who complement each other: one of you lights the way, the other feels the way.",
        "Moon": "Your emotional rhythms are linked: you sense each other's moods quickly.",
        "Sun": "Your core drives meet directly: you recognise each other's purpose.",
        "Mars|Venus": "Warmth meets drive: one of you brings appreciation, the other initiative.",
        "Mars|Venus#romantic": "The classic spark of attraction: what one of you finds beautiful, the other wants to pursue.",
        "Sun|Venus": "Affection and admiration come easily between you.",
        "Moon|Venus": "Tenderness flows between you: you make each other feel welcome.",
        "Mercury": "How you think and talk is closely linked: conversation is a big part of this bond.",
        "Saturn": "Saturn brings commitment and structure: this contact can feel serious, and it builds durability over time.",
        "Jupiter": "Jupiter brings encouragement: you tend to make each other feel bigger and more hopeful.",
        "Pluto": "Pluto adds intensity and depth: this contact asks for honesty and equal footing.",
        "North Node": "Node contacts often feel meaningful, as if you help each other grow in a chosen direction.",
        "Ascendant": "This contact touches an Ascendant: you notice each other quickly and strongly.",
    },
    "tr": {
        "Moon|Sun": "Güneş–Ay temasları birbirini tamamlayan iki insanın klasik işaretidir: biriniz yolu aydınlatır, diğeriniz yolu hisseder.",
        "Moon": "Duygusal ritimleriniz birbirine bağlı: birbirinizin ruh halini çabucak sezersiniz.",
        "Sun": "Temel yaşam dürtüleriniz doğrudan buluşuyor: birbirinizin amacını tanıyorsunuz.",
        "Mars|Venus": "Sıcaklık dürtüyle buluşuyor: biriniz takdir getiriyor, diğeriniz inisiyatif.",
        "Mars|Venus#romantic": "Klasik çekim kıvılcımı: birinizin güzel bulduğu şeyin peşine diğeriniz düşmek ister.",
        "Sun|Venus": "Aranızda sevgi ve hayranlık kolayca akıyor.",
        "Moon|Venus": "Aranızda şefkat akıyor: birbirinize hoş karşılandığınızı hissettiriyorsunuz.",
        "Mercury": "Düşünme ve konuşma biçimleriniz yakından bağlı: sohbet bu bağın büyük bir parçası.",
        "Saturn": "Satürn bağlılık ve yapı getirir: bu temas ciddi hissettirebilir ve zamanla dayanıklılık kazandırır.",
        "Jupiter": "Jüpiter cesaret verir: birbirinizi daha büyük ve daha umutlu hissettirme eğilimindesiniz.",
        "Pluto": "Plüton yoğunluk ve derinlik katar: bu temas dürüstlük ve eşit bir zemin ister.",
        "North Node": "Ay Düğümü temasları çoğu zaman anlamlı hissettirir; sanki birbirinizin seçilmiş bir yönde büyümesine yardım ediyorsunuz.",
        "Ascendant": "Bu temas bir Yükselen'e dokunuyor: birbirinizi çabucak ve güçlü biçimde fark edersiniz.",
    },
    "ru": {
        "Moon|Sun": "Контакты Солнца и Луны — классический знак двух людей, которые дополняют друг друга: один освещает путь, другой чувствует его.",
        "Moon": "Ваши эмоциональные ритмы связаны: вы быстро улавливаете настроение друг друга.",
        "Sun": "Ваши главные устремления встречаются напрямую: вы узнаёте цель друг друга.",
        "Mars|Venus": "Тепло встречается с напором: один приносит признательность, другой — инициативу.",
        "Mars|Venus#romantic": "Классическая искра притяжения: то, что одному кажется прекрасным, другой хочет завоевать.",
        "Sun|Venus": "Нежность и восхищение даются вам друг с другом легко.",
        "Moon|Venus": "Между вами течёт нежность: рядом друг с другом вы чувствуете себя желанными.",
        "Mercury": "Ваш способ думать и говорить тесно связан: разговоры — большая часть этой связи.",
        "Saturn": "Сатурн приносит обязательность и структуру: контакт может ощущаться серьёзным и со временем делает связь прочной.",
        "Jupiter": "Юпитер приносит поддержку: рядом друг с другом вы чувствуете себя больше и надеетесь на лучшее.",
        "Pluto": "Плутон добавляет глубины и интенсивности: этот контакт просит честности и равенства.",
        "North Node": "Контакты с Узлами часто ощущаются значимыми — будто вы помогаете друг другу расти в выбранном направлении.",
        "Ascendant": "Этот контакт касается Асцендента: вы быстро и ярко замечаете друг друга.",
    },
    "zh": {
        "Moon|Sun": "日月相位是两个人彼此互补的经典标志：一个照亮道路，一个感受道路。",
        "Moon": "你们的情绪节奏相连：很快就能察觉彼此的心情。",
        "Sun": "你们的核心动力直接相遇：你们能认出彼此的目标。",
        "Mars|Venus": "温暖与行动力相遇：一个带来欣赏，一个带来主动。",
        "Mars|Venus#romantic": "经典的吸引火花：一个人觉得美好的，另一个人想要去追求。",
        "Sun|Venus": "你们之间很容易产生喜爱与欣赏。",
        "Moon|Venus": "温柔在你们之间流动：你们让彼此感到被欢迎。",
        "Mercury": "你们思考和说话的方式紧密相连：交谈是这段关系的重要部分。",
        "Saturn": "土星带来承诺与结构：这个相位可能显得严肃，随着时间推移会让关系更持久。",
        "Jupiter": "木星带来鼓励：你们往往让彼此感到更开阔、更有希望。",
        "Pluto": "冥王星增添强度与深度：这个相位需要坦诚和平等。",
        "North Node": "北交点相位常让人觉得意义深远，仿佛你们在帮助彼此朝选定的方向成长。",
        "Ascendant": "这个相位触及上升点：你们会很快、很强烈地注意到彼此。",
    },
    "cs": {
        "Moon|Sun": "Kontakty Slunce a Měsíce jsou klasickým znakem dvou lidí, kteří se doplňují: jeden z vás cestu osvětluje, druhý ji cítí.",
        "Moon": "Vaše citové rytmy jsou propojené: rychle vycítíte vzájemné nálady.",
        "Sun": "Vaše hlavní životní síly se potkávají přímo: snadno rozpoznáte, kam kdo z vás míří.",
        "Mars|Venus": "Vřelost se potkává s průbojností: jeden z vás přináší uznání, druhý iniciativu.",
        "Mars|Venus#romantic": "Klasická jiskra přitažlivosti: co jednomu z vás připadá krásné, to chce druhý získat.",
        "Sun|Venus": "Náklonnost a obdiv mezi vámi přicházejí snadno.",
        "Moon|Venus": "Mezi vámi proudí něha: spolu je vám dobře jako doma.",
        "Mercury": "Váš způsob myšlení a mluvení je úzce propojený: rozhovory jsou velkou částí tohoto pouta.",
        "Saturn": "Saturn přináší závazek a strukturu: tento kontakt může působit vážně a časem pouto upevňuje.",
        "Jupiter": "Jupiter přináší povzbuzení: navzájem si dodáváte odvahu a naději.",
        "Pluto": "Pluto přidává intenzitu a hloubku: tento kontakt žádá upřímnost a rovné postavení.",
        "North Node": "Kontakty s uzly často působí smysluplně, jako by vám toto pouto pomáhalo růst zvoleným směrem.",
        "Ascendant": "Tento kontakt se dotýká Ascendentu: rychle a výrazně se navzájem vnímáte.",
    },
    "hi": {
        "Moon|Sun": "सूर्य–चंद्रमा के संपर्क एक-दूसरे को पूरा करने वाले दो लोगों का क्लासिक संकेत हैं: एक के पास राह रोशन करने की रोशनी है, दूसरे के पास उसे महसूस करने की संवेदना।",
        "Moon": "आपकी भावनात्मक लय आपस में जुड़ी है: एक-दूसरे का मूड जल्दी भाँप लेना यहाँ स्वाभाविक है।",
        "Sun": "आपकी मूल प्रेरणाएँ सीधे मिलती हैं: एक-दूसरे का उद्देश्य पहचानना आसान है।",
        "Mars|Venus": "गर्माहट और जोश का मेल: एक की ओर से सराहना आती है, दूसरे की ओर से पहल।",
        "Mars|Venus#romantic": "आकर्षण की क्लासिक चिंगारी: जो एक को सुंदर लगता है, दूसरे के मन में उसे पाने की चाह जागती है।",
        "Sun|Venus": "आप दोनों के बीच स्नेह और प्रशंसा आसानी से आते हैं।",
        "Moon|Venus": "आपके बीच कोमलता बहती है: एक-दूसरे के साथ अपनापन महसूस होता है।",
        "Mercury": "आपके सोचने और बात करने का ढंग गहराई से जुड़ा है: बातचीत इस रिश्ते का बड़ा हिस्सा है।",
        "Saturn": "शनि प्रतिबद्धता और ढाँचा लाता है: यह संपर्क गंभीर लग सकता है, और समय के साथ रिश्ते को टिकाऊ बनाता है।",
        "Jupiter": "बृहस्पति हौसला देता है: एक-दूसरे के साथ मन बड़ा और उम्मीद भरा महसूस होता है।",
        "Pluto": "प्लूटो तीव्रता और गहराई जोड़ता है: यह संपर्क ईमानदारी और बराबरी माँगता है।",
        "North Node": "नोड से जुड़े संपर्क अक्सर अर्थपूर्ण लगते हैं, मानो यह रिश्ता आप दोनों को चुनी हुई दिशा में बढ़ने में मदद करता हो।",
        "Ascendant": "यह संपर्क लग्न को छूता है: आप दोनों का ध्यान एक-दूसरे पर जल्दी और गहराई से जाता है।",
    },
}

_PERSONAL = frozenset(("Sun", "Moon", "Venus", "Mars", "Mercury"))


def _pair_key(p1: str, p2: str, rtype: str, table: Dict[str, str]) -> Optional[str]:
    pair = frozenset((p1, p2))
    if len(pair) == 2:
        k = "|".join(sorted(pair))
        if rtype == "romantic" and (k + "#romantic") in table:
            return k + "#romantic"
        if k in table:
            return k
    if len(pair) == 1:
        only = p1
        if only in ("Sun", "Moon", "Mercury"):
            return only
    others = pair - {"Saturn", "Jupiter", "Pluto", "North Node", "Ascendant"}
    for special in ("Saturn", "Jupiter", "Pluto", "North Node", "Ascendant"):
        if special in pair and (others & _PERSONAL):
            return special
    return None


# ─── Pet ↔ owner texts (relationship_type pet_owner) ────────────────
PET_PAIRS: Dict[str, Dict[str, Dict[str, str]]] = {
    "en": {
        "Sun|Sun|Conjunction": {
            "meaning": "Your Sun and your pet's Sun stand together: the same basic style, twice.",
            "dynamics": "Your rhythms tend to match without much effort.",
            "advice": "plan the day's game for the hour you both have the most energy."},
        "Sun|Moon|Conjunction": {
            "meaning": "Your Sun (who you are) meets your pet's Moon (what helps them settle).",
            "dynamics": "Your everyday style often happens to be the kind of company that settles them.",
            "advice": "notice what you were doing the last time they curled up nearby, and do it again."},
        "Moon|Moon|Conjunction": {
            "meaning": "Your Moon and your pet's Moon stand together: you settle in similar ways.",
            "dynamics": "A calm evening for one is often a calm evening for both.",
            "advice": "keep one shared quiet ritual, and give each other room on busy days."},
        "Venus|Sun|Conjunction": {
            "meaning": "Your Venus (what you love) meets your pet's Sun (their basic style).",
            "dynamics": "Their everyday ways are easy for you to love.",
            "advice": "gentle touch, a game they love and quiet time together, as long as they enjoy it."},
    },
}
PET_PAIRS["tr"] = {
    "Sun|Sun|Conjunction": {"meaning": "Senin Güneşin ile evcil dostunun Güneşi yan yana: aynı temel tarz, iki kez.",
                            "dynamics": "Ritimleriniz çoğu zaman pek çaba gerektirmeden örtüşür.",
                            "advice": "günün oyununu ikinizin de en enerjik olduğu saate koy."},
    "Sun|Moon|Conjunction": {"meaning": "Senin Güneşin (kim olduğun) evcil dostunun Ay'ıyla (onu yatıştıran şey) buluşuyor.",
                             "dynamics": "Gündelik tarzın çoğu zaman tam da onu yatıştıran türden bir arkadaşlık.",
                             "advice": "en son yanına kıvrıldığında ne yaptığını hatırla ve onu yine yap."},
    "Moon|Moon|Conjunction": {"meaning": "İkinizin Ay'ı yan yana: benzer biçimlerde yatışıyorsunuz.",
                              "dynamics": "Birinin sakin akşamı çoğu zaman ikinizin de sakin akşamı olur.",
                              "advice": "paylaşılan sessiz bir ritüel tut, yoğun günlerde de birbirinize alan bırakın."},
    "Venus|Sun|Conjunction": {"meaning": "Senin Venüs'ün (sevdiklerin) evcil dostunun Güneşiyle (temel tarzı) buluşuyor.",
                              "dynamics": "Onun gündelik halleri senin için sevmesi kolay şeyler.",
                              "advice": "nazik dokunuşlar, sevdiği bir oyun ve birlikte sessiz zaman; hoşuna gittiği sürece."},
}
PET_PAIRS["ru"] = {
    "Sun|Sun|Conjunction": {"meaning": "Твоё Солнце и Солнце питомца стоят рядом: один и тот же базовый стиль, дважды.",
                            "dynamics": "Ваши ритмы обычно совпадают без особых усилий.",
                            "advice": "назначь игру дня на тот час, когда энергии больше всего у вас обоих."},
    "Sun|Moon|Conjunction": {"meaning": "Твоё Солнце (кто ты есть) встречается с Луной питомца (что помогает ему успокоиться).",
                             "dynamics": "Твой обычный стиль часто и есть та компания, рядом с которой питомец успокаивается.",
                             "advice": "вспомни, чем ты занимаешься, когда питомец в последний раз свернулся рядом, и повтори это."},
    "Moon|Moon|Conjunction": {"meaning": "Ваши Луны стоят рядом: успокаиваетесь вы похожим образом.",
                              "dynamics": "Спокойный вечер для одного часто оказывается спокойным для обоих.",
                              "advice": "сохрани один общий тихий ритуал, а в суетные дни давайте друг другу простор."},
    "Venus|Sun|Conjunction": {"meaning": "Твоя Венера (что ты любишь) встречается с Солнцем питомца (его базовый стиль).",
                              "dynamics": "Его повседневные привычки тебе легко любить.",
                              "advice": "бережные прикосновения, любимая игра и тихое время вместе, пока питомцу это нравится."},
}
PET_PAIRS["zh"] = {
    "Sun|Sun|Conjunction": {"meaning": "你的太阳和宠物的太阳站在一起：同样的基本风格，出现了两次。",
                            "dynamics": "你们的节奏往往不费力就能对上。",
                            "advice": "把当天的游戏安排在你们俩都最有精神的时段"},
    "Sun|Moon|Conjunction": {"meaning": "你的太阳（你是谁）遇上宠物的月亮（让它安定下来的东西）。",
                             "dynamics": "你平常的样子，往往正是让它安定下来的那种陪伴。",
                             "advice": "回想它上次蜷在你身边时你在做什么，再做一次"},
    "Moon|Moon|Conjunction": {"meaning": "你们的月亮站在一起：你们安定下来的方式很像。",
                              "dynamics": "一个人的安静夜晚，常常也是两个人的安静夜晚。",
                              "advice": "保留一个共同的安静小仪式，忙碌的日子里也给彼此留点空间"},
    "Venus|Sun|Conjunction": {"meaning": "你的金星（你爱什么）遇上宠物的太阳（它的基本风格）。",
                              "dynamics": "它平常的样子，你很容易就会喜欢。",
                              "advice": "温柔的抚摸、它爱玩的游戏和安静的相处，只要它喜欢"},
}
# Czech: generic "mazlíček" (masculine) — these lines get no pet type.
PET_PAIRS["cs"] = {
    "Sun|Sun|Conjunction": {"meaning": "Tvoje Slunce a Slunce tvého mazlíčka stojí vedle sebe: stejný základní styl, dvakrát.",
                            "dynamics": "Vaše rytmy se obvykle sladí bez velkého úsilí.",
                            "advice": "naplánuj denní hru na hodinu, kdy je energie nejvíc u vás obou."},
    "Sun|Moon|Conjunction": {"meaning": "Tvoje Slunce (kdo jsi) se potkává s Měsícem tvého mazlíčka (co mu pomáhá zklidnit se).",
                             "dynamics": "Tvůj běžný styl je často právě ta společnost, vedle které se mazlíček zklidní.",
                             "advice": "vzpomeň si na chvíli, kdy se u tebe naposledy stočil do klubíčka – co se tehdy dělo? Zopakuj to."},
    "Moon|Moon|Conjunction": {"meaning": "Vaše Měsíce stojí vedle sebe: zklidňujete se podobným způsobem.",
                              "dynamics": "Klidný večer jednoho z vás bývá často klidným večerem pro celou vaši dvojici.",
                              "advice": "drž jeden společný tichý rituál a v rušných dnech dopřej prostor sobě i druhému."},
    "Venus|Sun|Conjunction": {"meaning": "Tvoje Venuše (co miluješ) se potkává se Sluncem tvého mazlíčka (jeho základní styl).",
                              "dynamics": "Jeho každodenní projevy si snadno zamiluješ.",
                              "advice": "jemné doteky, oblíbená hra a tichý čas spolu – dokud ho to baví."},
}
# Hindi: "आपका पालतू"; no gendered verb on the pet (type unknown here).
PET_PAIRS["hi"] = {
    "Sun|Sun|Conjunction": {"meaning": "आपका सूर्य और आपके पालतू का सूर्य साथ-साथ खड़े हैं: एक ही मूल अंदाज़, दो बार।",
                            "dynamics": "आप दोनों की लय अक्सर बिना ज़्यादा कोशिश के मिल जाती है।",
                            "advice": "दिन का खेल उस समय रखें जब आप दोनों में सबसे ज़्यादा ऊर्जा हो।"},
    "Sun|Moon|Conjunction": {"meaning": "आपका सूर्य (आप कौन हैं) आपके पालतू के चंद्रमा (जो उसे सुकून देता है) से मिलता है।",
                             "dynamics": "आपका रोज़ का अंदाज़ अक्सर ठीक वैसा साथ होता है, जिससे उसे सुकून मिलता है।",
                             "advice": "याद करें कि पिछली बार जब उसने आपके पास सिमटकर आराम किया, तब क्या चल रहा था, और वही फिर से करें।"},
    "Moon|Moon|Conjunction": {"meaning": "आप दोनों के चंद्रमा साथ-साथ खड़े हैं: सुकून पाने के आपके तरीक़े मिलते-जुलते हैं।",
                              "dynamics": "एक के लिए शांत शाम अक्सर दोनों के लिए शांत शाम होती है।",
                              "advice": "एक साझा शांत रस्म बनाए रखें, और व्यस्त दिनों में एक-दूसरे को जगह दें।"},
    "Venus|Sun|Conjunction": {"meaning": "आपका शुक्र (आपको क्या प्यारा है) आपके पालतू के सूर्य (उसका मूल अंदाज़) से मिलता है।",
                              "dynamics": "उसकी रोज़ की आदतों से प्यार हो जाना आपके लिए आसान है।",
                              "advice": "हल्का स्पर्श, उसका पसंदीदा खेल और साथ में शांत समय — जब तक उसे अच्छा लगे।"},
}

PET_TEMPLATES: Dict[str, Dict[str, str]] = {
    "en": {
        "pair": "{meaning} {dynamics} Try: {advice}",
        "flow": "Your {p1} and your pet's {p2} meet in an easy {aspect}: a rhythm that already fits. Use it: build one daily ritual on it.",
        "growth": "Your {p1} and your pet's {p2} meet in a {aspect}: two different rhythms. The bridge: give the difference a fixed, small slot in the day, and it turns into a ritual.",
        "other": "Your {p1} and your pet's {p2} meet in a {aspect}: a quiet thread in your bond, worth noticing.",
    },
    "tr": {
        "pair": "{meaning} {dynamics} Dene: {advice}",
        "flow": "Senin {p1} yerleşiminle evcil dostunun {p2} yerleşimi kolay bir {aspect} açısıyla buluşuyor: zaten uyan bir ritim. Bunu kullan: üzerine günlük bir ritüel kur.",
        "growth": "Senin {p1} yerleşiminle evcil dostunun {p2} yerleşimi {aspect} açısıyla buluşuyor: iki farklı ritim. Köprü: bu farka günde küçük, sabit bir yer aç; zamanla bir ritüele dönüşür.",
        "other": "Senin {p1} yerleşiminle evcil dostunun {p2} yerleşimi {aspect} açısıyla buluşuyor: bağınızda fark etmeye değer sessiz bir iplik.",
    },
    "ru": {
        "pair": "{meaning} {dynamics} Попробуй: {advice}",
        "flow": "Лёгкий аспект «{aspect}» (у тебя {p1}, у питомца — {p2}): ритм, который уже совпадает. Опирайся на него и построй на нём один ежедневный ритуал.",
        "growth": "Аспект «{aspect}» (у тебя {p1}, у питомца — {p2}): два разных ритма. Мостик: дай этой разнице маленькое постоянное место в дне, и она станет ритуалом.",
        "other": "Аспект «{aspect}» (у тебя {p1}, у питомца — {p2}): тихая нить в вашей связи, которую стоит заметить.",
    },
    "zh": {
        "pair": "{meaning}{dynamics}试试：{advice}。",
        "flow": "你的{p1}与宠物的{p2}形成轻松的{aspect}：节奏本来就合拍。用上它：在这上面建立一个每天的小仪式。",
        "growth": "你的{p1}与宠物的{p2}形成{aspect}：两种不同的节奏。小桥：每天给这份差异留一个小而固定的位置，它就会变成一个仪式。",
        "other": "你的{p1}与宠物的{p2}形成{aspect}：你们联结里一条安静的线，值得留意。",
    },
    # Czech: planet names stay nominative (u tebe X, u mazlíčka Y); the
    # aspect name follows a dash, so its gender never meets an adjective.
    "cs": {
        "pair": "{meaning} {dynamics} Zkus: {advice}",
        "flow": "Lehký aspekt – {aspect} (u tebe {p1}, u mazlíčka {p2}): rytmus, který už ladí. Využij ho a postav na něm jeden každodenní rituál.",
        "growth": "Aspekt – {aspect} (u tebe {p1}, u mazlíčka {p2}): dva různé rytmy. Most: dej tomuto rozdílu malé stálé místo v každém dni a stane se z něj rituál.",
        "other": "Aspekt – {aspect} (u tebe {p1}, u mazlíčka {p2}): tichá nit ve vašem poutu, které stojí za to si všimnout.",
    },
    "hi": {
        "pair": "{meaning} {dynamics} आज़माएँ: {advice}",
        "flow": "आपका {p1} और आपके पालतू का {p2} सहज {aspect} में मिलते हैं: एक लय, जो पहले से मेल खाती है। इसका फ़ायदा उठाएँ: इसी पर रोज़ की एक छोटी रस्म बनाएँ।",
        "growth": "आपका {p1} और आपके पालतू का {p2} {aspect} में मिलते हैं: दो अलग-अलग लय। पुल: इस फ़र्क़ को दिन में एक छोटी, तय जगह दें, और यह एक रस्म बन जाएगा।",
        "other": "आपका {p1} और आपके पालतू का {p2} {aspect} में मिलते हैं: आपके रिश्ते का एक शांत धागा, जिस पर ध्यान देना अच्छा है।",
    },
}


def _short_planet(lang: str, p: str) -> str:
    """Planet name without a trailing gloss ("Medium coeli (MC)" → "Medium
    coeli") for sentences that already put something in parentheses."""
    return re.sub(r"\s*\([^()]*\)$", "", nl.planet(lang, p)) or nl.planet(lang, p)


def _aspect_word(lang: str, aspect: str) -> str:
    from i18n import lower
    a = nl.aspect(lang, aspect)
    return a if lang == "zh" else lower(lang, a)


def interpretation(lang: str, rtype: str, planet1: str, planet2: str, aspect: str) -> str:
    """Relationship-lens sentence(s) for one cross-chart aspect."""
    lang = lang if lang in TYPE_LINES else "en"
    cls = aspect_class(planet1, planet2, aspect)
    if rtype == "pet_owner":
        t = PET_TEMPLATES[lang]
        pair = PET_PAIRS[lang].get(f"{planet1}|{planet2}|{aspect}")
        if pair:
            return t["pair"].format(**pair)
        kw = dict(p1=_short_planet(lang, planet1), p2=_short_planet(lang, planet2),
                  aspect=_aspect_word(lang, aspect))
        if cls in ("flow", "steady", "blend"):
            return t["flow"].format(**kw)
        if cls in ("growth", "bind"):
            return t["growth"].format(**kw)
        return t["other"].format(**kw)
    lines = TYPE_LINES[lang].get(rtype) or TYPE_LINES[lang]["general"]
    parts = []
    pk = _pair_key(planet1, planet2, rtype, PAIR_LINES[lang])
    if pk:
        parts.append(PAIR_LINES[lang][pk])
    parts.append(lines[cls])
    return ("" if lang == "zh" else " ").join(parts)


# ─── "Your X and their Y" pair reading ───────────────────────────────
PAIR_TITLE = {
    "en": "Your {p1} {aspect} their {p2}",
    "tr": "Senin {p1} — onun {p2}: {aspect}",
    "ru": "У тебя {p1}, у второго человека — {p2}: {aspect}",
    "zh": "你的{p1}{aspect}对方的{p2}",
    "cs": "U tebe {p1}, u druhého člověka {p2}: {aspect}",
    "hi": "आपका {p1}, दूसरे व्यक्ति का {p2}: {aspect}",
}
PAIR_TITLE_PET = {
    "en": "Your {p1} {aspect} your pet's {p2}",
    "tr": "Senin {p1} — evcil dostunun {p2}: {aspect}",
    "ru": "У тебя {p1}, у питомца — {p2}: {aspect}",
    "zh": "你的{p1}{aspect}宠物的{p2}",
    "cs": "U tebe {p1}, u mazlíčka {p2}: {aspect}",
    "hi": "आपका {p1}, आपके पालतू का {p2}: {aspect}",
}
PAIR_MEANING = {
    "en": "Your {p1} ({d1}) and their {p2} ({d2}): {pred}",
    "tr": "Senin {p1} yerleşimin ({d1}) ve onun {p2} yerleşimi ({d2}): {pred}",
    "ru": "У тебя {p1} ({d1}), у второго человека — {p2} ({d2}): {pred}",
    "zh": "你的{p1}（{d1}）与对方的{p2}（{d2}）：{pred}",
    "cs": "U tebe {p1} ({d1}), u druhého člověka {p2} ({d2}): {pred}",
    "hi": "आपका {p1} ({d1}) और दूसरे व्यक्ति का {p2} ({d2}): {pred}",
}
PAIR_MEANING_PET = {
    "en": "Your {p1} ({d1}) and your pet's {p2} ({d2}): {pred}",
    "tr": "Senin {p1} yerleşimin ({d1}) ve evcil dostunun {p2} yerleşimi ({d2}): {pred}",
    "ru": "У тебя {p1} ({d1}), у питомца — {p2} ({d2}): {pred}",
    "zh": "你的{p1}（{d1}）与宠物的{p2}（{d2}）：{pred}",
    "cs": "U tebe {p1} ({d1}), u mazlíčka {p2} ({d2}): {pred}",
    "hi": "आपका {p1} ({d1}) और आपके पालतू का {p2} ({d2}): {pred}",
}
PAIR_PRED = {
    "en": {
        "Conjunction": "these two themes meet on the same degree, so each of you strongly colours the other here.",
        "Trine": "they flow together easily — you understand each other here without much effort.",
        "Sextile": "they support each other — a little shared effort turns this into real teamwork.",
        "Square": "they rub against each other — a growth point that teaches you both to adjust and to say what you need.",
        "Opposition": "they face each other like two ends of a see-saw — balance comes from taking turns and meeting in the middle.",
        "Quincunx": "they speak slightly different languages — small, patient adjustments help them fit.",
        "Semisextile": "a quiet, subtle thread links them — easy to miss, but real.",
        "Semisquare": "a small, recurring tension links them — it teaches patience in everyday moments.",
        "Sesquiquadrate": "a slow-building tension links them — talking things through early keeps it light.",
    },
    "tr": {
        "Conjunction": "bu iki tema aynı derecede buluşuyor; burada her biriniz diğerini güçlü biçimde renklendiriyor.",
        "Trine": "kolayca birlikte akıyorlar — burada çok çaba harcamadan birbirinizi anlıyorsunuz.",
        "Sextile": "birbirlerini destekliyorlar — biraz ortak çaba bunu gerçek bir takım çalışmasına dönüştürür.",
        "Square": "birbirine sürtünüyorlar — ikinize de uyum sağlamayı ve neye ihtiyacınız olduğunu söylemeyi öğreten bir gelişim noktası.",
        "Opposition": "bir tahterevallinin iki ucu gibi karşı karşıyalar — denge sırayla vermekten ve ortada buluşmaktan gelir.",
        "Quincunx": "biraz farklı diller konuşuyorlar — küçük, sabırlı ayarlamalar onları uyumlu kılar.",
        "Semisextile": "onları sessiz, ince bir bağ birleştiriyor — gözden kaçması kolay ama gerçek.",
        "Semisquare": "onları küçük, tekrar eden bir gerilim birleştiriyor — gündelik anlarda sabrı öğretir.",
        "Sesquiquadrate": "onları yavaş biriken bir gerilim birleştiriyor — konuları erkenden konuşmak onu hafif tutar.",
    },
    "ru": {
        "Conjunction": "эти две темы встречаются в одном градусе, поэтому здесь вы сильно окрашиваете друг друга.",
        "Trine": "они легко текут вместе — здесь вы понимаете друг друга почти без усилий.",
        "Sextile": "они поддерживают друг друга — немного общих усилий, и получается настоящая команда.",
        "Square": "они трутся друг о друга — это точка роста, которая учит обоих подстраиваться и говорить о своих потребностях.",
        "Opposition": "они стоят друг напротив друга, как два конца качелей, — равновесие приходит, когда вы уступаете по очереди и встречаетесь посередине.",
        "Quincunx": "они говорят на немного разных языках — небольшие терпеливые подстройки помогают им сойтись.",
        "Semisextile": "их связывает тихая, тонкая нить — её легко не заметить, но она настоящая.",
        "Semisquare": "их связывает небольшое повторяющееся напряжение — оно учит терпению в повседневных мелочах.",
        "Sesquiquadrate": "их связывает медленно нарастающее напряжение — если проговаривать всё вовремя, оно остаётся лёгким.",
    },
    "zh": {
        "Conjunction": "这两个主题落在同一度数上，因此在这里你们会强烈地影响彼此。",
        "Trine": "它们轻松地一起流动——在这里你们几乎不费力就能理解彼此。",
        "Sextile": "它们互相支持——稍加共同努力，就能变成真正的默契合作。",
        "Square": "它们彼此摩擦——这是一个成长点，教你们学会调整，也学会说出自己的需要。",
        "Opposition": "它们像跷跷板的两端彼此相对——轮流让步、在中间相遇，才能找到平衡。",
        "Quincunx": "它们说着略有不同的语言——小而耐心的调整能让它们契合。",
        "Semisextile": "一条安静而细微的线把它们连在一起——容易忽略，却真实存在。",
        "Semisquare": "一种小而反复出现的张力把它们连在一起——它在日常小事中教会耐心。",
        "Sesquiquadrate": "一种慢慢累积的张力把它们连在一起——及早把话说开，就能让它保持轻松。",
    },
    "cs": {
        "Conjunction": "tato dvě témata se potkávají ve stejném stupni, a tak se tu navzájem silně ovlivňujete.",
        "Trine": "plynou spolu lehce – tady si rozumíte téměř bez námahy.",
        "Sextile": "navzájem se podporují – trocha společného úsilí z toho udělá skutečnou týmovou práci.",
        "Square": "třou se o sebe – je to bod růstu, který vás učí přizpůsobit se a říct, co potřebujete.",
        "Opposition": "stojí proti sobě jako dva konce houpačky – rovnováha přichází, když se střídáte v ústupcích a potkáváte se uprostřed.",
        "Quincunx": "mluví trochu jinými jazyky – drobné trpělivé úpravy jim pomohou do sebe zapadnout.",
        "Semisextile": "spojuje je tichá, jemná nit – snadno se přehlédne, ale je skutečná.",
        "Semisquare": "spojuje je malé, opakující se napětí – učí trpělivosti v běžných chvílích.",
        "Sesquiquadrate": "spojuje je pomalu narůstající napětí – když věci probíráte včas, zůstává lehké.",
    },
    "hi": {
        "Conjunction": "ये दोनों विषय एक ही अंश पर मिलते हैं, इसलिए यहाँ एक-दूसरे पर आप दोनों का असर गहरा है।",
        "Trine": "ये आसानी से साथ बहते हैं — यहाँ आप बिना ज़्यादा कोशिश के एक-दूसरे को समझ लेते हैं।",
        "Sextile": "ये एक-दूसरे का साथ देते हैं — थोड़ी साझा कोशिश इसे सच्चे तालमेल में बदल देती है।",
        "Square": "ये आपस में रगड़ खाते हैं — यह एक विकास बिंदु है, जो आप दोनों को तालमेल बिठाना और अपनी ज़रूरत कहना सिखाता है।",
        "Opposition": "ये सी-सॉ के दो सिरों की तरह आमने-सामने हैं — संतुलन बारी-बारी से झुकने और बीच में मिलने से आता है।",
        "Quincunx": "ये थोड़ी अलग-अलग भाषाएँ बोलते हैं — छोटे, धैर्य भरे बदलाव इन्हें आपस में बिठाने में मदद करते हैं।",
        "Semisextile": "इन्हें एक शांत, बारीक धागा जोड़ता है — इसे अनदेखा करना आसान है, पर यह असली है।",
        "Semisquare": "इन्हें एक छोटा, बार-बार लौटने वाला तनाव जोड़ता है — यह रोज़ के पलों में धैर्य सिखाता है।",
        "Sesquiquadrate": "इन्हें धीरे-धीरे बढ़ने वाला तनाव जोड़ता है — बातों को समय रहते सुलझा लेना इसे हल्का रखता है।",
    },
}

# Fallback "domain" words for cs/hi in case natal_i18n.PLANET_VOICES has no
# entry yet (natal_i18n is the source of truth; these mirror the ru lines).
_DOMAIN_FALLBACK: Dict[str, Dict[str, str]] = {
    "cs": {"Sun": "podstata já", "Moon": "vnitřní život", "Mercury": "myšlení a hlas",
           "Venus": "láska a hodnoty", "Mars": "vůle a čin", "Jupiter": "růst a smysl",
           "Saturn": "struktura a odpovědnost", "Uranus": "probuzení a změna",
           "Neptune": "sny a splývání", "Pluto": "proměna a síla", "North Node": "směr duše",
           "South Node": "odkaz předků", "Chiron": "citlivé místo a moudrost",
           "Ascendant": "první dojem", "Midheaven": "veřejné poslání"},
    "hi": {"Sun": "मूल स्व", "Moon": "भीतरी जीवन", "Mercury": "विचार और वाणी",
           "Venus": "प्रेम और मूल्य", "Mars": "इच्छाशक्ति और कर्म", "Jupiter": "विकास और अर्थ",
           "Saturn": "ढाँचा और ज़िम्मेदारी", "Uranus": "जागृति और बदलाव",
           "Neptune": "सपने और कल्पना", "Pluto": "रूपांतरण और शक्ति", "North Node": "आत्मा की दिशा",
           "South Node": "पूर्वजों की विरासत", "Chiron": "संवेदनशील बिंदु और समझ",
           "Ascendant": "पहली छाप", "Midheaven": "सार्वजनिक भूमिका"},
}


def _domain(lang: str, p: str) -> str:
    if lang != "en":
        v = nl.voice(lang, p)
        if v:
            return v["domain"]
        if p in _DOMAIN_FALLBACK.get(lang, {}):
            return _DOMAIN_FALLBACK[lang][p]
    return planet_voice(p)["domain"]


def pair_reading(lang: str, rtype: str, planet1: str, planet2: str, aspect: str) -> Dict:
    """{title, meaning, keywords} for 'your X and their Y' (synastry-only text)."""
    lang = lang if lang in PAIR_PRED else "en"
    pet = rtype == "pet_owner"
    p1, p2 = nl.planet(lang, planet1), nl.planet(lang, planet2)
    asp = _aspect_word(lang, aspect)
    d1, d2 = _domain(lang, planet1), _domain(lang, planet2)
    pred = PAIR_PRED[lang].get(aspect) or PAIR_PRED[lang]["Semisextile"]
    title = (PAIR_TITLE_PET if pet else PAIR_TITLE)[lang].format(p1=p1, p2=p2, aspect=asp)
    meaning = (PAIR_MEANING_PET if pet else PAIR_MEANING)[lang].format(
        p1=_short_planet(lang, planet1), p2=_short_planet(lang, planet2), d1=d1, d2=d2, pred=pred)
    return {"title": title, "meaning": meaning, "keywords": [d1, d2, asp]}


# ─── Recommendations ─────────────────────────────────────────────────
REC: Dict[str, Dict[str, str]] = {
    "en": {
        "overall_flow": "Plenty of easy, flowing contacts between your charts",
        "overall_growth": "Many growth points: this bond grows through honest conversation",
        "venus": "Affection flows easily between you",
        "moon": "Deep emotional understanding",
        "mercury": "Easy communication: you get each other's way of thinking",
        "saturn": "Staying power: this bond can become very dependable",
        "jupiter": "You encourage each other",
        "element": "Your Suns share the {element} element: a similar basic temperament",
        "g_mars": "Different tempos: agree on how you handle disagreements",
        "g_moon": "Different emotional needs: say what you need instead of assuming",
        "g_mercury": "Different communication styles: check what the other person heard",
        "g_saturn": "Pressure or criticism can creep in: keep appreciation spoken out loud",
        "g_venus": "Different ways of showing affection: learn each other's way",
        "g_sun": "Two strong wills: take turns leading",
        "g_pluto": "Intensity: keep things transparent and on equal footing",
    },
    "tr": {
        "overall_flow": "Haritalarınız arasında bolca kolay ve akıcı temas var",
        "overall_growth": "Birçok gelişim noktası: bu bağ dürüst sohbetle büyür",
        "venus": "Aranızda sevgi kolayca akıyor",
        "moon": "Derin bir duygusal anlayış",
        "mercury": "Kolay iletişim: birbirinizin düşünme biçimini anlıyorsunuz",
        "saturn": "Dayanıklılık: bu bağ çok güvenilir hale gelebilir",
        "jupiter": "Birbirinize cesaret veriyorsunuz",
        "element": "Güneşleriniz aynı elementte, {element}: temel mizacınız benzer",
        "g_mars": "Farklı tempolar: anlaşmazlıkları nasıl ele alacağınız konusunda anlaşın",
        "g_moon": "Farklı duygusal ihtiyaçlar: tahmin etmek yerine neye ihtiyacın olduğunu söyle",
        "g_mercury": "Farklı iletişim tarzları: karşındakinin ne duyduğunu kontrol et",
        "g_saturn": "Baskı ya da eleştiri araya girebilir: takdirinizi yüksek sesle dile getirin",
        "g_venus": "Sevgiyi göstermenin farklı yolları: birbirinizin yolunu öğrenin",
        "g_sun": "İki güçlü irade: liderliği sırayla üstlenin",
        "g_pluto": "Yoğunluk: her şeyi şeffaf ve eşit bir zeminde tutun",
    },
    "ru": {
        "overall_flow": "Между вашими картами много лёгких, гармоничных контактов",
        "overall_growth": "Много точек роста: эта связь растёт через честный разговор",
        "venus": "Нежность между вами течёт легко",
        "moon": "Глубокое эмоциональное понимание",
        "mercury": "Лёгкое общение: вы понимаете ход мыслей друг друга",
        "saturn": "Прочность: эта связь может стать очень надёжной",
        "jupiter": "Вы вдохновляете друг друга",
        "element": "Ваши Солнца в одной стихии ({element}): похожий базовый темперамент",
        "g_mars": "Разный темп: договоритесь, как вы решаете разногласия",
        "g_moon": "Разные эмоциональные потребности: говори, что тебе нужно, а не жди, что догадаются",
        "g_mercury": "Разные стили общения: уточняй, что услышал другой человек",
        "g_saturn": "Может появиться давление или критика: говорите о признательности вслух",
        "g_venus": "Разные способы проявлять нежность: узнайте язык друг друга",
        "g_sun": "Две сильные воли: ведите по очереди",
        "g_pluto": "Интенсивность: держите всё прозрачным и на равных",
    },
    "zh": {
        "overall_flow": "你们的星盘之间有很多轻松流畅的相位",
        "overall_growth": "成长点很多：这段关系在坦诚的交流中成长",
        "venus": "爱意在你们之间轻松流动",
        "moon": "深刻的情感理解",
        "mercury": "沟通顺畅：你们能理解彼此的思路",
        "saturn": "持久力：这段关系可以变得非常可靠",
        "jupiter": "你们彼此鼓励",
        "element": "你们的太阳同属{element}元素：基本气质相近",
        "g_mars": "节奏不同：约定好如何处理分歧",
        "g_moon": "情感需求不同：说出你的需要，而不是让对方去猜",
        "g_mercury": "沟通方式不同：确认对方听到的是什么",
        "g_saturn": "压力或批评可能悄悄出现：把欣赏大声说出来",
        "g_venus": "表达爱意的方式不同：学习彼此的方式",
        "g_sun": "两股强大的意志：轮流带头",
        "g_pluto": "强度高：让一切保持透明、平等",
    },
    "cs": {
        "overall_flow": "Mezi vašimi horoskopy je spousta lehkých, plynulých kontaktů",
        "overall_growth": "Mnoho bodů růstu: toto pouto roste díky upřímnému rozhovoru",
        "venus": "Náklonnost mezi vámi plyne snadno",
        "moon": "Hluboké citové porozumění",
        "mercury": "Snadná komunikace: rozumíte si ve způsobu myšlení",
        "saturn": "Vytrvalost: toto pouto se může stát velmi spolehlivým",
        "jupiter": "Navzájem se povzbuzujete",
        "element": "Obě vaše Slunce jsou ve stejném živlu ({element}): podobná základní povaha",
        "g_mars": "Různé tempo: domluv se s druhým, jak budete řešit neshody",
        "g_moon": "Různé citové potřeby: řekni, co potřebuješ, a nespoléhej na domněnky",
        "g_mercury": "Různé styly komunikace: zeptej se, jak tvá slova vyzněla",
        "g_saturn": "Může se vkrádat tlak nebo kritika: vyslovuj uznání nahlas",
        "g_venus": "Různé způsoby, jak projevovat náklonnost: poznej jazyk něhy druhého a ukaž mu svůj",
        "g_sun": "Dvě silné vůle: střídej se s druhým ve vedení",
        "g_pluto": "Intenzita: udržuj vše otevřené a rovnocenné",
    },
    "hi": {
        "overall_flow": "आपकी कुंडलियों के बीच बहुत-से सहज, बहते हुए संपर्क हैं",
        "overall_growth": "कई विकास बिंदु: यह रिश्ता ईमानदार बातचीत से बढ़ता है",
        "venus": "आपके बीच स्नेह आसानी से बहता है",
        "moon": "गहरी भावनात्मक समझ",
        "mercury": "सहज संवाद: एक-दूसरे के सोचने का ढंग आसानी से समझ में आता है",
        "saturn": "टिकाऊपन: यह रिश्ता बहुत भरोसेमंद बन सकता है",
        "jupiter": "एक-दूसरे का हौसला बढ़ाने वाला रिश्ता",
        "element": "आप दोनों का सूर्य एक ही तत्व ({element}) में है: मूल स्वभाव मिलता-जुलता है",
        "g_mars": "अलग-अलग रफ़्तार: असहमति सुलझाने का तरीक़ा पहले से तय कर लें",
        "g_moon": "अलग-अलग भावनात्मक ज़रूरतें: अंदाज़े पर छोड़ने के बजाय अपनी ज़रूरत कहें",
        "g_mercury": "अलग-अलग संवाद शैली: पूछ लें कि आपकी बात सामने वाले तक कैसे पहुँची",
        "g_saturn": "दबाव या आलोचना चुपके से आ सकती है: सराहना को खुलकर कहते रहें",
        "g_venus": "स्नेह जताने के अलग-अलग तरीक़े: एक-दूसरे का तरीक़ा सीखें",
        "g_sun": "दो मज़बूत इरादे: बारी-बारी से अगुवाई करें",
        "g_pluto": "तीव्रता: सब कुछ पारदर्शी और बराबरी पर रखें",
    },
}

# Strength lines per relationship type (R2-02): the same contact means
# something different between lovers, friends, relatives and colleagues
# ("affection flows" is wrong for a work pair). Missing keys fall back to REC.
REC_BY_TYPE: Dict[str, Dict[str, Dict[str, str]]] = {
    "en": {
        "romantic": {
            "overall_flow": "Plenty of easy contacts: being together tends to feel natural",
            "venus": "Attraction and affection flow easily between you",
            "moon": "You sense each other's moods: a tender emotional understanding",
            "mercury": "Easy talk: you can say what you feel and be understood",
            "saturn": "Staying power: this love can grow into something lasting",
            "jupiter": "You make each other feel bigger and more hopeful",
        },
        "friendship": {
            "overall_flow": "Plenty of easy contacts: time together comes naturally",
            "venus": "You simply enjoy each other's company",
            "moon": "You feel at home with each other",
            "mercury": "The conversation rarely runs dry",
            "saturn": "Loyalty: a friendship that can last for years",
            "jupiter": "You bring out each other's sense of adventure",
        },
        "family": {
            "overall_flow": "Plenty of easy contacts: a natural ease when you are together",
            "venus": "Warmth comes easily between you",
            "moon": "A deep sense of belonging to each other",
            "mercury": "You can talk things over without much friction",
            "saturn": "A dependable bond across the years",
            "jupiter": "You support each other's growth",
        },
        "work": {
            "overall_flow": "Plenty of easy contacts: you tend to work well side by side",
            "venus": "A pleasant, cooperative atmosphere between you",
            "moon": "You read each other's mood and pace",
            "mercury": "Ideas and instructions pass easily between you",
            "saturn": "Reliability: you can build something solid together",
            "jupiter": "You encourage each other's ambitions",
        },
    },
    "tr": {
        "romantic": {
            "overall_flow": "Bolca kolay temas: birlikte olmak doğal hissettiriyor",
            "venus": "Aranızda çekim ve sevgi kolayca akıyor",
            "moon": "Birbirinizin ruh hâlini seziyorsunuz: şefkatli bir duygusal anlayış",
            "mercury": "Kolay sohbet: hissettiğini söyleyebiliyor ve anlaşılıyorsun",
            "saturn": "Dayanıklılık: bu sevgi kalıcı bir şeye dönüşebilir",
            "jupiter": "Birbirinizi daha büyük ve daha umutlu hissettiriyorsunuz",
        },
        "friendship": {
            "overall_flow": "Bolca kolay temas: birlikte vakit geçirmek kendiliğinden oluyor",
            "venus": "Birbirinizin arkadaşlığından düpedüz keyif alıyorsunuz",
            "moon": "Birbirinizin yanında kendinizi evinizde hissediyorsunuz",
            "mercury": "Sohbetiniz kolay kolay tükenmiyor",
            "saturn": "Sadakat: yıllarca sürebilecek bir dostluk",
            "jupiter": "Birbirinizin macera duygusunu ortaya çıkarıyorsunuz",
        },
        "family": {
            "overall_flow": "Bolca kolay temas: bir aradayken doğal bir rahatlık var",
            "venus": "Aranızda sıcaklık kolayca doğuyor",
            "moon": "Birbirinize derin bir aidiyet duygusu",
            "mercury": "Konuları fazla sürtüşme olmadan konuşabiliyorsunuz",
            "saturn": "Yıllar boyunca güvenilir bir bağ",
            "jupiter": "Birbirinizin gelişimini destekliyorsunuz",
        },
        "work": {
            "overall_flow": "Bolca kolay temas: yan yana iyi çalışma eğilimindesiniz",
            "venus": "Aranızda hoş ve iş birliğine açık bir hava",
            "moon": "Birbirinizin ruh hâlini ve temposunu okuyabiliyorsunuz",
            "mercury": "Fikirler ve talimatlar aranızda kolayca geçiyor",
            "saturn": "Güvenilirlik: birlikte sağlam bir şey kurabilirsiniz",
            "jupiter": "Birbirinizin hedeflerine cesaret veriyorsunuz",
        },
    },
    "ru": {
        "romantic": {
            "overall_flow": "Много лёгких контактов: быть вместе получается естественно",
            "venus": "Влечение и нежность между вами текут легко",
            "moon": "Вы чувствуете настроение друг друга: бережное эмоциональное понимание",
            "mercury": "Лёгкий разговор: можно сказать, что чувствуешь, и тебя поймут",
            "saturn": "Прочность: эта любовь может вырасти во что-то долгое",
            "jupiter": "Рядом друг с другом вы чувствуете себя больше и увереннее",
        },
        "friendship": {
            "overall_flow": "Много лёгких контактов: время вместе складывается само",
            "venus": "Вам просто хорошо в компании друг друга",
            "moon": "Друг с другом вы как дома",
            "mercury": "Темы для разговора почти не кончаются",
            "saturn": "Верность: дружба, которая может длиться годами",
            "jupiter": "Вы будите друг в друге тягу к приключениям",
        },
        "family": {
            "overall_flow": "Много лёгких контактов: рядом друг с другом спокойно и естественно",
            "venus": "Тепло между вами возникает легко",
            "moon": "Глубокое чувство принадлежности друг другу",
            "mercury": "Вы можете обсуждать дела без лишних трений",
            "saturn": "Надёжная связь на долгие годы",
            "jupiter": "Вы поддерживаете рост друг друга",
        },
        "work": {
            "overall_flow": "Много лёгких контактов: вам обычно хорошо работается бок о бок",
            "venus": "Между вами приятная атмосфера сотрудничества",
            "moon": "Вы улавливаете настроение и темп друг друга",
            "mercury": "Идеи и договорённости легко передаются между вами",
            "saturn": "Надёжность: вместе можно построить что-то прочное",
            "jupiter": "Вы поддерживаете амбиции друг друга",
        },
    },
    "zh": {
        "romantic": {
            "overall_flow": "轻松的相位很多：在一起往往自然而然",
            "venus": "吸引与爱意在你们之间轻松流动",
            "moon": "你们能感知彼此的情绪：一种温柔的情感理解",
            "mercury": "交谈轻松：你能说出感受，也能被理解",
            "saturn": "持久力：这份爱可以长成长久的东西",
            "jupiter": "在彼此身边，你们都觉得自己更开阔、更有希望",
        },
        "friendship": {
            "overall_flow": "轻松的相位很多：相处的时光自然而来",
            "venus": "你们就是喜欢待在一起",
            "moon": "和对方在一起，就像在家一样",
            "mercury": "你们之间的话题很少会冷场",
            "saturn": "忠诚：一段可以持续多年的友谊",
            "jupiter": "你们会激发彼此的冒险精神",
        },
        "family": {
            "overall_flow": "轻松的相位很多：在一起时有种自然的自在",
            "venus": "你们之间很容易生出温暖",
            "moon": "彼此之间深深的归属感",
            "mercury": "你们能把事情谈开，不太起摩擦",
            "saturn": "一份经得起岁月的可靠联结",
            "jupiter": "你们支持彼此的成长",
        },
        "work": {
            "overall_flow": "轻松的相位很多：你们往往能并肩把事做好",
            "venus": "你们之间有愉快、合作的氛围",
            "moon": "你们能读懂彼此的状态和节奏",
            "mercury": "想法和安排在你们之间顺畅传递",
            "saturn": "可靠：你们能一起建立扎实的东西",
            "jupiter": "你们鼓励彼此的抱负",
        },
    },
    "cs": {
        "romantic": {
            "overall_flow": "Spousta lehkých kontaktů: být spolu bývá přirozené",
            "venus": "Přitažlivost a náklonnost mezi vámi plynou snadno",
            "moon": "Vycítíte navzájem své nálady: něžné citové porozumění",
            "mercury": "Snadný rozhovor: můžeš říct, co cítíš, a tvá slova najdou porozumění",
            "saturn": "Vytrvalost: z této lásky může vyrůst něco trvalého",
            "jupiter": "Navzájem si dodáváte odvahu a naději",
        },
        "friendship": {
            "overall_flow": "Spousta lehkých kontaktů: společný čas přichází sám od sebe",
            "venus": "Prostě si užíváte vzájemnou společnost",
            "moon": "Spolu se cítíte jako doma",
            "mercury": "Témata k hovoru vám skoro nedocházejí",
            "saturn": "Věrnost: přátelství, které může vydržet roky",
            "jupiter": "Probouzíte v sobě navzájem chuť na dobrodružství",
        },
        "family": {
            "overall_flow": "Spousta lehkých kontaktů: když jste spolu, je to přirozeně snadné",
            "venus": "Vřelost mezi vámi přichází snadno",
            "moon": "Hluboký pocit vzájemné sounáležitosti",
            "mercury": "Věci spolu dokážete probrat bez zbytečného tření",
            "saturn": "Spolehlivé pouto napříč lety",
            "jupiter": "Navzájem podporujete svůj růst",
        },
        "work": {
            "overall_flow": "Spousta lehkých kontaktů: vedle sebe se vám obvykle dobře pracuje",
            "venus": "Příjemná atmosféra spolupráce",
            "moon": "Vnímáte navzájem svou náladu a tempo",
            "mercury": "Nápady a pokyny si snadno předáváte",
            "saturn": "Spolehlivost: spolu můžete vybudovat něco pevného",
            "jupiter": "Navzájem podporujete své ambice",
        },
    },
    "hi": {
        "romantic": {
            "overall_flow": "बहुत-से सहज संपर्क: साथ रहना अक्सर स्वाभाविक लगता है",
            "venus": "आपके बीच आकर्षण और स्नेह आसानी से बहते हैं",
            "moon": "एक-दूसरे का मूड भाँप लेना: एक कोमल भावनात्मक समझ",
            "mercury": "सहज बातचीत: जो महसूस होता है, वह कहा भी जा सकता है और समझा भी जाता है",
            "saturn": "टिकाऊपन: यह प्यार किसी स्थायी रिश्ते में बदल सकता है",
            "jupiter": "एक-दूसरे के साथ मन बड़ा और उम्मीद भरा महसूस होता है",
        },
        "friendship": {
            "overall_flow": "बहुत-से सहज संपर्क: साथ का समय अपने-आप बनता है",
            "venus": "एक-दूसरे का साथ बस अच्छा लगता है",
            "moon": "एक-दूसरे के साथ घर जैसा अपनापन",
            "mercury": "बातों का सिलसिला शायद ही कभी थमता है",
            "saturn": "वफ़ादारी: ऐसी दोस्ती, जो बरसों चल सकती है",
            "jupiter": "एक-दूसरे में रोमांच की चाह जगाने वाली दोस्ती",
        },
        "family": {
            "overall_flow": "बहुत-से सहज संपर्क: साथ होने पर एक स्वाभाविक सहजता",
            "venus": "आपके बीच गर्माहट आसानी से आती है",
            "moon": "एक-दूसरे से जुड़े होने का गहरा एहसास",
            "mercury": "बिना ज़्यादा घर्षण के बातें सुलझाई जा सकती हैं",
            "saturn": "बरसों तक भरोसेमंद रिश्ता",
            "jupiter": "एक-दूसरे के विकास में साथ",
        },
        "work": {
            "overall_flow": "बहुत-से सहज संपर्क: साथ-साथ काम अक्सर अच्छा चलता है",
            "venus": "आपके बीच सुखद, सहयोग भरा माहौल",
            "moon": "एक-दूसरे का मूड और रफ़्तार पढ़ लेना",
            "mercury": "विचार और निर्देश आपके बीच आसानी से पहुँचते हैं",
            "saturn": "भरोसा: साथ मिलकर कुछ ठोस बनाया जा सकता है",
            "jupiter": "एक-दूसरे की महत्वाकांक्षाओं को बढ़ावा",
        },
    },
}


# daily_practices / activities per relationship type (3 lines each).
PRACTICES: Dict[str, Dict[str, Dict[str, List[str]]]] = {
    "en": {
        "romantic": {"daily_practices": ["Check in with each other for a few minutes every day", "Say one thing you appreciate out loud", "Talk about plans before tensions build up"],
                     "activities": ["A regular date that is just for the two of you", "Trying something new together", "Quiet time side by side"]},
        "friendship": {"daily_practices": ["Keep in touch, even with a short message", "Celebrate each other's news", "Be honest when something bothers you"],
                       "activities": ["A shared hobby or regular meet-up", "Exploring a new place together", "Long conversations"]},
        "family": {"daily_practices": ["Listen before giving advice", "Respect each other's independence", "Keep family traditions that feel good to both"],
                   "activities": ["Shared meals", "Looking through old photos and stories", "A small project together"]},
        "work": {"daily_practices": ["Agree on roles and deadlines in writing", "Give feedback early and kindly", "Recognise each other's contributions"],
                 "activities": ["Short regular planning sessions", "Brainstorming together", "Celebrating finished milestones"]},
        "general": {"daily_practices": ["Listen with curiosity", "Say what you need clearly", "Appreciate the differences"],
                    "activities": ["Time together without distractions", "Trying something new together", "Honest conversations"]},
    },
    "tr": {
        "romantic": {"daily_practices": ["Her gün birkaç dakika birbirinizin halini hatırını sorun", "Takdir ettiğin bir şeyi yüksek sesle söyle", "Gerginlik birikmeden planları konuşun"],
                     "activities": ["Yalnızca ikinize ait düzenli bir buluşma", "Birlikte yeni bir şey denemek", "Yan yana sessiz zaman"]},
        "friendship": {"daily_practices": ["Kısa bir mesajla bile olsa iletişimde kalın", "Birbirinizin haberlerini kutlayın", "Bir şey seni rahatsız ettiğinde dürüst ol"],
                       "activities": ["Ortak bir hobi ya da düzenli buluşma", "Birlikte yeni bir yer keşfetmek", "Uzun sohbetler"]},
        "family": {"daily_practices": ["Tavsiye vermeden önce dinle", "Birbirinizin bağımsızlığına saygı gösterin", "İkinize de iyi gelen aile geleneklerini sürdürün"],
                   "activities": ["Birlikte yenen yemekler", "Eski fotoğraflara ve hikâyelere birlikte bakmak", "Birlikte küçük bir proje"]},
        "work": {"daily_practices": ["Rolleri ve tarihleri yazılı olarak netleştirin", "Geri bildirimi erken ve nazikçe verin", "Birbirinizin katkısını görün"],
                 "activities": ["Kısa, düzenli planlama toplantıları", "Birlikte beyin fırtınası", "Tamamlanan aşamaları kutlamak"]},
        "general": {"daily_practices": ["Merakla dinle", "Neye ihtiyacın olduğunu açıkça söyle", "Farklılıkların değerini bil"],
                    "activities": ["Dikkat dağıtıcılar olmadan birlikte vakit", "Birlikte yeni bir şey denemek", "Dürüst sohbetler"]},
    },
    "ru": {
        "romantic": {"daily_practices": ["Каждый день уделяйте несколько минут, чтобы узнать, как дела друг у друга", "Говори вслух, что ты ценишь", "Обсуждайте планы до того, как накопится напряжение"],
                     "activities": ["Регулярное свидание только для вас двоих", "Пробовать что-то новое вместе", "Тихое время рядом друг с другом"]},
        "friendship": {"daily_practices": ["Оставайтесь на связи, хотя бы коротким сообщением", "Радуйтесь новостям друг друга", "Говори честно, если что-то тебя задевает"],
                       "activities": ["Общее хобби или регулярные встречи", "Открывать вместе новые места", "Долгие разговоры"]},
        "family": {"daily_practices": ["Сначала выслушай, потом советуй", "Уважайте независимость друг друга", "Храните семейные традиции, которые радуют обоих"],
                   "activities": ["Совместные трапезы", "Вместе пересматривать старые фото и истории", "Небольшой общий проект"]},
        "work": {"daily_practices": ["Фиксируйте роли и сроки письменно", "Давайте обратную связь рано и бережно", "Отмечайте вклад друг друга"],
                 "activities": ["Короткие регулярные планёрки", "Совместный мозговой штурм", "Праздновать завершённые этапы"]},
        "general": {"daily_practices": ["Слушай с любопытством", "Ясно говори, что тебе нужно", "Цени различия"],
                    "activities": ["Время вместе без отвлечений", "Пробовать что-то новое вместе", "Честные разговоры"]},
    },
    "zh": {
        "romantic": {"daily_practices": ["每天花几分钟关心彼此的近况", "把你欣赏对方的一点大声说出来", "在紧张积累之前先聊聊计划"],
                     "activities": ["只属于你们两人的固定约会", "一起尝试新事物", "并肩安静相处的时光"]},
        "friendship": {"daily_practices": ["保持联系，哪怕只是一条短信", "为彼此的好消息庆祝", "有事让你不舒服时坦诚说出来"],
                       "activities": ["共同的爱好或固定的聚会", "一起探索新地方", "长谈"]},
        "family": {"daily_practices": ["先倾听，再给建议", "尊重彼此的独立", "保留让双方都舒服的家庭传统"],
                   "activities": ["一起吃饭", "一起翻看老照片、讲讲往事", "一起做个小项目"]},
        "work": {"daily_practices": ["把分工和期限写下来", "及早而友善地给出反馈", "肯定彼此的贡献"],
                 "activities": ["简短而规律的计划会议", "一起头脑风暴", "庆祝完成的里程碑"]},
        "general": {"daily_practices": ["带着好奇去倾听", "清楚地说出你的需要", "珍视彼此的不同"],
                    "activities": ["不受打扰的相处时间", "一起尝试新事物", "坦诚的交流"]},
    },
    "cs": {
        "romantic": {"daily_practices": ["Každý den si najdi pár minut na vzájemné „jak se máš?“", "Řekni nahlas jednu věc, které si ceníš", "Probírej plány dřív, než se nahromadí napětí"],
                     "activities": ["Pravidelná schůzka jen pro vás", "Zkoušet spolu něco nového", "Tichý čas vedle sebe"]},
        "friendship": {"daily_practices": ["Zůstaň v kontaktu, třeba i krátkou zprávou", "Raduj se z dobrých zpráv druhého", "Když tě něco trápí, řekni to upřímně"],
                       "activities": ["Společný koníček nebo pravidelná setkání", "Objevovat spolu nová místa", "Dlouhé rozhovory"]},
        "family": {"daily_practices": ["Nejdřív poslouchej, pak raď", "Respektuj nezávislost druhého", "Udržuj rodinné tradice, které těší obě strany"],
                   "activities": ["Společná jídla", "Prohlížet spolu staré fotky a příběhy", "Malý společný projekt"]},
        "work": {"daily_practices": ["Role a termíny si dohodni písemně", "Zpětnou vazbu dávej brzy a laskavě", "Oceňuj přínos druhého"],
                 "activities": ["Krátké pravidelné plánovací schůzky", "Společný brainstorming", "Oslavovat dokončené milníky"]},
        "general": {"daily_practices": ["Naslouchej se zvědavostí", "Jasně říkej, co potřebuješ", "Važ si rozdílů"],
                    "activities": ["Čas spolu bez rozptylování", "Zkoušet spolu něco nového", "Upřímné rozhovory"]},
    },
    "hi": {
        "romantic": {"daily_practices": ["हर दिन कुछ मिनट एक-दूसरे का हाल-चाल पूछें", "सराहना की एक बात खुलकर कहें", "तनाव जमा होने से पहले योजनाओं पर बात करें"],
                     "activities": ["सिर्फ़ आप दोनों के लिए एक नियमित डेट", "साथ मिलकर कुछ नया आज़माना", "एक-दूसरे के पास शांत समय"]},
        "friendship": {"daily_practices": ["संपर्क में रहें, चाहे एक छोटे संदेश से ही", "एक-दूसरे की ख़ुशख़बरी का जश्न मनाएँ", "कोई बात चुभे, तो ईमानदारी से कहें"],
                       "activities": ["कोई साझा शौक़ या नियमित मुलाक़ात", "साथ मिलकर नई जगहें खोजना", "लंबी बातचीत"]},
        "family": {"daily_practices": ["सलाह देने से पहले सुनें", "एक-दूसरे की आज़ादी का सम्मान करें", "वे पारिवारिक परंपराएँ निभाएँ, जो दोनों को अच्छी लगें"],
                   "activities": ["साथ बैठकर खाना", "पुरानी तस्वीरें और क़िस्से साथ देखना", "मिलकर एक छोटा प्रोजेक्ट"]},
        "work": {"daily_practices": ["भूमिकाएँ और समय-सीमाएँ लिखकर तय करें", "फ़ीडबैक जल्दी और नरमी से दें", "एक-दूसरे के योगदान को पहचानें"],
                 "activities": ["छोटी, नियमित योजना बैठकें", "साथ मिलकर विचार-मंथन", "पूरे हुए पड़ावों का जश्न"]},
        "general": {"daily_practices": ["जिज्ञासा के साथ सुनें", "अपनी ज़रूरत साफ़-साफ़ कहें", "फ़र्क़ों की क़द्र करें"],
                    "activities": ["बिना ध्यान भटकाए साथ बिताया समय", "साथ मिलकर कुछ नया आज़माना", "ईमानदार बातचीत"]},
    },
}

# Pet ↔ owner recommendations (unchanged English source + translations).
PET_REC_EN = {
    "strong": "Strong natural compatibility",
    "venus": "Natural affection flows easily between you",
    "moon": "Deep emotional understanding",
    "daily_practices": ["Maintain consistent meal and activity schedules",
                        "Spend 15-30 minutes of focused quality time daily",
                        "Observe and respect your pet's communication signals"],
    "activities": ["Regular walks or outdoor time", "Interactive play sessions",
                   "Quiet companionship time", "Training exercises that build trust"],
    "training_tips": ["Always use positive reinforcement", "Keep training sessions short and fun",
                      "Be consistent with commands", "Celebrate small victories"],
}

RECOMMENDATIONS: Dict[str, Dict[str, str]] = {
    "tr": {
        "Strong natural compatibility": "Güçlü, doğal bir uyum",
        "Natural affection flows easily between you": "Aranızda sevgi kendiliğinden ve kolayca akıyor",
        "Deep emotional understanding": "Derin bir duygusal anlayış",
        "Maintain consistent meal and activity schedules": "Mama ve aktivite saatlerini düzenli tut",
        "Spend 15-30 minutes of focused quality time daily": "Her gün tüm dikkatini ona verdiğin 15-30 dakikalık kaliteli bir zaman ayır",
        "Observe and respect your pet's communication signals": "Evcil dostunun iletişim sinyallerini gözlemle ve onlara saygı göster",
        "Regular walks or outdoor time": "Düzenli yürüyüşler ya da açık havada vakit",
        "Interactive play sessions": "Etkileşimli oyun seansları",
        "Quiet companionship time": "Sessizce birlikte geçirilen zaman",
        "Training exercises that build trust": "Güven inşa eden eğitim çalışmaları",
        "Always use positive reinforcement": "Her zaman olumlu pekiştirme kullan",
        "Keep training sessions short and fun": "Eğitim seanslarını kısa ve eğlenceli tut",
        "Be consistent with commands": "Komutlarında tutarlı ol",
        "Celebrate small victories": "Küçük başarıları kutla",
    },
    "ru": {
        "Strong natural compatibility": "Сильная природная совместимость",
        "Natural affection flows easily between you": "Нежность между вами течёт легко и естественно",
        "Deep emotional understanding": "Глубокое эмоциональное понимание",
        "Maintain consistent meal and activity schedules": "Соблюдай постоянный режим кормления и активности",
        "Spend 15-30 minutes of focused quality time daily": "Каждый день уделяй 15–30 минут времени, полностью посвящённого питомцу",
        "Observe and respect your pet's communication signals": "Наблюдай за сигналами, которые подаёт питомец, и уважай их",
        "Regular walks or outdoor time": "Регулярные прогулки или время на свежем воздухе",
        "Interactive play sessions": "Совместные игры",
        "Quiet companionship time": "Спокойное время рядом друг с другом",
        "Training exercises that build trust": "Тренировки, которые укрепляют доверие",
        "Always use positive reinforcement": "Всегда используй положительное подкрепление",
        "Keep training sessions short and fun": "Пусть занятия будут короткими и весёлыми",
        "Be consistent with commands": "Подавай команды последовательно",
        "Celebrate small victories": "Отмечай маленькие победы",
    },
    "zh": {
        "Strong natural compatibility": "天然的高度契合",
        "Natural affection flows easily between you": "你们之间的爱意自然流淌",
        "Deep emotional understanding": "深刻的情感理解",
        "Maintain consistent meal and activity schedules": "保持规律的进食与活动时间",
        "Spend 15-30 minutes of focused quality time daily": "每天花15到30分钟专心陪伴",
        "Observe and respect your pet's communication signals": "观察并尊重宠物发出的沟通信号",
        "Regular walks or outdoor time": "规律的散步或户外时光",
        "Interactive play sessions": "互动游戏时间",
        "Quiet companionship time": "安静的陪伴时光",
        "Training exercises that build trust": "建立信任的训练练习",
        "Always use positive reinforcement": "始终使用正向强化",
        "Keep training sessions short and fun": "让训练时间简短而有趣",
        "Be consistent with commands": "指令要前后一致",
        "Celebrate small victories": "为每一个小进步庆祝",
    },
    "cs": {
        "Strong natural compatibility": "Silný přirozený soulad",
        "Natural affection flows easily between you": "Přirozená náklonnost mezi vámi plyne snadno",
        "Deep emotional understanding": "Hluboké citové porozumění",
        "Maintain consistent meal and activity schedules": "Dodržuj pravidelný režim krmení a aktivit",
        "Spend 15-30 minutes of focused quality time daily": "Každý den věnuj mazlíčkovi 15–30 minut plné pozornosti",
        "Observe and respect your pet's communication signals": "Všímej si signálů, kterými mazlíček komunikuje, a respektuj je",
        "Regular walks or outdoor time": "Pravidelné procházky nebo čas venku",
        "Interactive play sessions": "Společné hraní",
        "Quiet companionship time": "Klidný čas spolu",
        "Training exercises that build trust": "Cvičení, která budují důvěru",
        "Always use positive reinforcement": "Vždy používej pozitivní posilování",
        "Keep training sessions short and fun": "Udržuj tréninky krátké a zábavné",
        "Be consistent with commands": "Dávej povely důsledně a pokaždé stejně",
        "Celebrate small victories": "Oslavuj malé úspěchy",
    },
    "hi": {
        "Strong natural compatibility": "मज़बूत स्वाभाविक तालमेल",
        "Natural affection flows easily between you": "आपके बीच स्वाभाविक स्नेह आसानी से बहता है",
        "Deep emotional understanding": "गहरी भावनात्मक समझ",
        "Maintain consistent meal and activity schedules": "खाने और गतिविधियों का समय नियमित रखें",
        "Spend 15-30 minutes of focused quality time daily": "हर दिन 15–30 मिनट पूरे ध्यान के साथ अपने पालतू को दें",
        "Observe and respect your pet's communication signals": "अपने पालतू के संकेतों को ध्यान से देखें और उनका सम्मान करें",
        "Regular walks or outdoor time": "नियमित सैर या बाहर बिताया समय",
        "Interactive play sessions": "साथ मिलकर खेलने का समय",
        "Quiet companionship time": "शांत साथ का समय",
        "Training exercises that build trust": "भरोसा बढ़ाने वाले प्रशिक्षण अभ्यास",
        "Always use positive reinforcement": "हमेशा सकारात्मक प्रोत्साहन का इस्तेमाल करें",
        "Keep training sessions short and fun": "प्रशिक्षण के सत्र छोटे और मज़ेदार रखें",
        "Be consistent with commands": "आदेश हर बार एक जैसे दें",
        "Celebrate small victories": "छोटी जीतों का जश्न मनाएँ",
    },
}

SIGN_ELEMENT = {
    "Aries": "Fire", "Leo": "Fire", "Sagittarius": "Fire",
    "Taurus": "Earth", "Virgo": "Earth", "Capricorn": "Earth",
    "Gemini": "Air", "Libra": "Air", "Aquarius": "Air",
    "Cancer": "Water", "Scorpio": "Water", "Pisces": "Water",
}


def _sun_certain(chart: Dict) -> bool:
    sun = (chart.get("planets") or {}).get("Sun") or {}
    return bool(sun.get("sign")) and not sun.get("uncertain")


def _pet_recommendations(lang: str, aspects: List[Dict]) -> Dict:
    flow = [a for a in aspects if aspect_class(a["person1_planet"], a["person2_planet"], a["aspect"]) in ("flow", "steady", "blend")]
    growth = [a for a in aspects if aspect_class(a["person1_planet"], a["person2_planet"], a["aspect"]) in ("growth", "bind")]
    strengths: List[str] = []
    if len(flow) > len(growth):
        strengths.append(PET_REC_EN["strong"])
    for a in flow[:3]:
        pair = (a["person1_planet"], a["person2_planet"])
        if "Venus" in pair:
            strengths.append(PET_REC_EN["venus"])
        if "Moon" in pair:
            strengths.append(PET_REC_EN["moon"])
    recs = {
        "strengths": list(dict.fromkeys(strengths)),
        "challenges": [],
        "daily_practices": list(PET_REC_EN["daily_practices"]),
        "activities": list(PET_REC_EN["activities"]),
        "training_tips": list(PET_REC_EN["training_tips"]),
    }
    if lang != "en":
        table = RECOMMENDATIONS.get(lang, {})
        recs = {k: [table.get(s, s) for s in v] for k, v in recs.items()}
    return recs


# A contact names a strength / growth point only when it is close (F3): with
# the full synastry orbs (up to 7–8° for the lights) almost every pair has
# SOME Venus or Moon contact to a personal point, so each line showed up for
# 80–90 % of pairs and said nothing about this pair. 1,000 random timed pairs
# (scratch recipe in the round-4 report) with this orb: every line ≤ ~60 %.
TALKING_POINT_ORB = 2.5


def recommendations(lang: str, rtype: str, aspects: List[Dict],
                    chart1: Dict, chart2: Dict) -> Dict:
    """strengths / challenges (= growth points; key kept for app builds) /
    daily_practices / activities / training_tips (pets only)."""
    lang = lang if lang in REC else "en"
    if rtype == "pet_owner":
        return _pet_recommendations(lang, aspects)
    r = {**REC[lang], **REC_BY_TYPE[lang].get(rtype, {})}
    # Only certain contacts drive the advice (an uncertain Moon may not aspect).
    certain = [a for a in aspects if not a.get("uncertain")]
    personal = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Ascendant")
    flow, growth = [], []
    for a in certain:
        cls = aspect_class(a["person1_planet"], a["person2_planet"], a["aspect"])
        (flow if cls in ("flow", "steady", "blend") else growth if cls in ("growth", "bind") else []).append(a)
    strengths: List[str] = []
    growth_pts: List[str] = []
    if len(flow) >= 1.5 * max(1, len(growth)):
        strengths.append(r["overall_flow"])
    elif len(growth) > 1.5 * max(1, len(flow)):
        growth_pts.append(r["overall_growth"])

    # Same element only when both Sun signs are certain.
    s1 = ((chart1.get("planets") or {}).get("Sun") or {}).get("sign")
    s2 = ((chart2.get("planets") or {}).get("Sun") or {}).get("sign")
    if s1 and s2 and _sun_certain(chart1) and _sun_certain(chart2) \
            and SIGN_ELEMENT.get(s1) == SIGN_ELEMENT.get(s2):
        strengths.append(r["element"].format(element=nl.name(lang, "element", SIGN_ELEMENT[s1])))

    def with_personal(a, planet):
        if a.get("orb", 0) > TALKING_POINT_ORB:
            return False
        """`planet` on one side and a PERSONAL point on the other (F3): the
        old test (either side personal) was always true for Venus / Moon /
        Mercury themselves, so every pair with any Venus contact got the
        Venus strength. Now Venus trine Neptune doesn't count; Venus trine
        Mars does."""
        p1, p2 = a["person1_planet"], a["person2_planet"]
        if p1 == planet and p2 in personal:
            return True
        return p2 == planet and p1 in personal

    for planet, key in (("Venus", "venus"), ("Moon", "moon"), ("Mercury", "mercury"),
                        ("Jupiter", "jupiter")):
        if any(with_personal(a, planet) for a in flow):
            strengths.append(r[key])
    if any(with_personal(a, "Saturn") and aspect_class(a["person1_planet"], a["person2_planet"], a["aspect"]) == "steady"
           for a in flow):
        strengths.append(r["saturn"])

    for planet, key in (("Mars", "g_mars"), ("Moon", "g_moon"), ("Mercury", "g_mercury"),
                        ("Saturn", "g_saturn"), ("Venus", "g_venus"), ("Pluto", "g_pluto")):
        if any(with_personal(a, planet) for a in growth):
            growth_pts.append(r[key])
    if any(a["person1_planet"] == "Sun" and a["person2_planet"] == "Sun" for a in growth):
        growth_pts.append(r["g_sun"])

    prac = PRACTICES[lang].get(rtype) or PRACTICES[lang]["general"]
    return {
        "strengths": list(dict.fromkeys(strengths))[:5],
        "challenges": list(dict.fromkeys(growth_pts))[:5],
        "daily_practices": list(prac["daily_practices"]),
        "activities": list(prac["activities"]),
        "training_tips": [],
    }
