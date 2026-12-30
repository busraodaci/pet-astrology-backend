"""
TR / RU / ZH text for the pet-synastry readings (pet_synastry.py,
pet_synastry_routes.py, pet_compatibility.py).

English stays inline in those modules (unchanged); they call tx() with a key
and the English text, and get the English back when the language is "en".

Every template is a whole sentence written for its language. The pet is
inserted through per-language word forms (PET[lang][pet_type]) so Turkish
suffixes and Russian cases are always right:

    TR  pet "kedin" / gen "kedinin" / bare "kedi" / bare_com "kediyle" …
    RU  pet "твоя кошка" / gen "твоей кошки" / bare "кошка" / bare_ins "кошкой" …
        (кошка and собака are both feminine, so agreement is uniform)
    ZH  pet "你的猫" / bare "猫"

Russian sentences never put a gendered past tense or short adjective on the
reader. Identifiers (bond type, factor name, level, traits, needs) stay
English in the data; the frontend maps those itself.
"""
import pet_model as pm_
from typing import Dict, List

import natal_i18n as nl

# ─── Pet word forms ─────────────────────────────────────────────────
PET: Dict[str, Dict[str, Dict[str, str]]] = {
    "tr": {
        "cat": {"Pet": "Kedin", "pet": "kedin", "Pet_gen": "Kedinin", "pet_gen": "kedinin",
                "bare": "kedi", "bare_com": "kediyle", "this_gen": "bu kedinin",
                "plural": "kediler", "type_name": "kedi"},
        "dog": {"Pet": "Köpeğin", "pet": "köpeğin", "Pet_gen": "Köpeğinin", "pet_gen": "köpeğinin",
                "bare": "köpek", "bare_com": "köpekle", "this_gen": "bu köpeğin",
                "plural": "köpekler", "type_name": "köpek"},
    },
    "ru": {
        "cat": {"Pet": "Твоя кошка", "pet": "твоя кошка", "pet_gen": "твоей кошки",
                "bare": "кошка", "bare_ins": "кошкой", "this_gen": "этой кошки",
                "This_dat": "Этой кошке", "plural": "кошки", "type_name": "кошка"},
        "dog": {"Pet": "Твоя собака", "pet": "твоя собака", "pet_gen": "твоей собаки",
                "bare": "собака", "bare_ins": "собакой", "this_gen": "этой собаки",
                "This_dat": "Этой собаке", "plural": "собаки", "type_name": "собака"},
    },
    "zh": {
        "cat": {"Pet": "你的猫", "pet": "你的猫", "bare": "猫", "plural": "猫咪", "type_name": "猫"},
        "dog": {"Pet": "你的狗", "pet": "你的狗", "bare": "狗", "plural": "狗狗", "type_name": "狗"},
    },
}

ELEMENT_GEN_RU = {"Fire": "Огня", "Earth": "Земли", "Air": "Воздуха", "Water": "Воды"}


def _pet_type(p: str) -> str:
    return "dog" if (p or "").lower() == "dog" else "cat"


def _ctx(lang: str, pet_type=None, element=None, **kw) -> Dict[str, str]:
    ctx: Dict[str, str] = {}
    if pet_type is not None:
        ctx.update(PET[lang][_pet_type(pet_type)])
    if element is not None:
        ctx["el"] = nl.name(lang, "element", element)
        ctx["el_gen"] = ELEMENT_GEN_RU.get(element, element)
    ctx.update(kw)
    return ctx


def tx(lang: str, key: str, en: str, pet_type=None, element=None, **kw) -> str:
    """English `en` for 'en'; otherwise T[lang][key] filled in."""
    if not lang or lang == "en":
        return en
    tpl = T.get(lang, {}).get(key)
    if tpl is None:
        return en
    return tpl.format(**_ctx(lang, pet_type, element, **kw))


def element_name(lang: str, el: str) -> str:
    return nl.name(lang, "element", el)


def sign_name(lang: str, s: str) -> str:
    return nl.sign(lang, s)


def join_list(lang: str, items: List[str]) -> str:
    return "、".join(items) if lang == "zh" else ", ".join(items)


# ─── Sentence templates ─────────────────────────────────────────────
T: Dict[str, Dict[str, str]] = {
    "tr": {
        # dynamics — communication
        "comm_1": "{Pet} sürekli fiziksel sevgiyle iletişim kurar ve ilgini etkin biçimde arar. Neye ihtiyacı olduğunu sana açıkça belli eder.",
        "comm_2": "{Pet_gen} iletişim tarzı inceliklidir — açık ilgi taleplerinden çok sessiz işaretlere ve beden diline dikkat et.",
        "comm_3": "Bu zeki {bare}, ihtiyaçlarını etkili biçimde anlatmayı çabucak öğrenir. Sadece sana özel işaretler bile geliştirebilir.",
        "comm_4": "{Pet} dengeli bir şekilde iletişim kurar — bazen sesiyle, bazen beden diliyle. İkisine de dikkat et.",
        # dynamics — activity
        "act_1": "Bu hareketli {bare} hareketle canlanıyor: bol oyun ve küçük maceralar, temposu senin elinde.",
        "act_2": "Bu enerjik {bare} seni daha çok hareket etmeye davet edecek; oyun için her gün düzenli bir zaman ona uyar.",
        "act_3": "Sakin bir {bare}: sessiz anlar ve huzurlu birliktelik burada kendiliğinden gelir.",
        "act_4": "Bu sakin {bare} yatıştırıcı bir varlık sunar. Evdeki sessiz akşamlar için ideal bir dost.",
        "act_5": "Dengeli bir hareket düzeyi — {pet} hem oyundan hem dinlenmeden keyif alır ve senin enerjine uyum sağlar.",
        # dynamics — emotional
        "emo_1": "Derin bir duygusal bağ olası — bu {bare} güçlü bağlar kurar ve sana gönülden bağlı bir yoldaş olur.",
        "emo_2": "Bağımsız ama sevgi dolu — {pet} sevgisini kendi koşullarında gösterir ve bu her anı özel kılar.",
        "emo_3": "Saygıya dayalı bir bağ — {pet}, alan ihtiyacına saygı duyan bir ilişkinin kıymetini bilir.",
        "emo_4": "Sıcak ve istikrarlı bir bağ — {pet} sana sürekli sevgi ve yoldaşlık sunar.",
        # dynamics — strengths / growth
        "str_1": "{Pet_gen} doğal sevecenliği sıcak, sevgi dolu bir atmosfer yaratır",
        "str_2": "Yüksek zekâsı eğitimi ve iletişimi kolaylaştırır",
        "str_3": "Dengeli enerji düzeyi farklı yaşam tarzlarına uyar",
        "str_4": "Cana yakın yapısı sayesinde {pet} misafirlerle harika anlaşır",
        "str_5": "Ortak {el} elementi doğal bir anlayış yaratır",
        "gro_1": "Ona yalnız kalacak zaman tanımak ve o zamanla ne yaptığını görmek",
        "gro_2": "Yüksek enerjisine her gün bir zaman ayırmak: ikiniz için de biraz daha hareket",
        "gro_3": "İkinizin de dört gözle beklediği düzenli bir tarama ritüeli",
        "gro_4": "Pek çok sesini tanımayı öğrenmek: söylenen çok şey var",
        # breed factors
        "fac_energy_match": "Bu {bare} hareket etmeyi sever: ortak oyunlar ve küçük gezintiler birlikte geçen günlerinize rahat bir tempo verir.",
        "fac_energy_level": "Bu {bare} bol egzersize ihtiyaç duyar — hareketli günlük rutinler planla.",
        "fac_calm": "Bu rahat {bare} sakin bir ev ritminden memnun kalır.",
        "fac_mismatch": "Bu uysal {bare}, yüksek tempolu aktivitelere ayak uyduramayabilir.",
        "fac_indep": "Bu {bare} yalnız kalmayı sever — yoğun bir programın varsa birebir.",
        "fac_companion": "Bu {bare} birliktelikle çiçek açar; uzun ayrılıklarda zorlanabilir.",
        "fac_affection": "Bol sevgiye hazır ol! Bu {bare} doğası gereği sevecen ve bağlıdır.",
        "fac_grooming": "Bakım isteyen tüyleri her gün düzenli tımar gerektirir.",
        "fac_lowmaint": "Bakımı kolay tüyleri çok az tımar ister — bağ kurmaya daha çok zaman kalır!",
        "fac_intel": "Çok zeki — eğitime ve zihinsel uyarıma iyi yanıt verir.",
        "fac_social": "Misafirlere karşı cana yakın — kalabalık, sosyal evler için harika.",
        "fac_reserved": "Yabancılara karşı temkinli olabilir — sakin evler için ideal.",
        # recommendations
        "rs_1": "Güçlü gezegen uyumu aranızda doğal bir anlayış yaratır",
        "rs_2": "{Pet_gen} sevecen doğası duygusal bağınızı güçlendirir",
        "rs_3": "Yüksek zekâ iletişimi ve eğitimi kolaylaştırır",
        "rs_4": "Şefkatli doğan, onun yoldaşlık ihtiyacını kusursuzca karşılar",
        "rs_5": "Hareketli kişiliği birlikte geçen günlerinize canlı, oyunbaz bir tempo katar",
        "rc_1": "Birkaç açı gelişim noktası: küçük, düzenli ritüeller en çok işe yarar",
        "rc_2": "Enerjisi yüksek: güne biraz daha hareket planla",
        "rc_3": "Yakınlık ile alan arasında denge: bazen mesafeyi o seçsin",
        "rc_4": "Her gün taranmayı seven tüyler: birlikte on sakin dakika için güzel bir bahane",
        "rc_5": "Bolca ses: bazılarına karşılık vermek gürültüyü sohbete çevirir",
        "ra_fire_1": "Enerjik doğana uyan hareketli oyun seansları",
        "ra_fire_2": "Birlikte yeni yerler keşfetmek — çeşitlilik ikinizi de canlı tutar",
        "ra_earth_1": "Tutarlı günlük rutinler ikiniz için de güven yaratır",
        "ra_earth_2": "Nazik bir tarama ya da masajla sakin bir yakınlık zamanı",
        "ra_air_1": "Etkileşimli bulmaca oyuncakları ve zihni uyaran oyunlar",
        "ra_air_2": "Zekâsını sınayan eğitim seansları",
        "ra_water_1": "Sıcacık köşelerde sakin sarılma anları",
        "ra_water_2": "Duygusal güveni büyüten yumuşak oyunlar",
        "ra_dog_1": "Enerjisini atması için her gün tempolu yürüyüşler ya da koşular",
        "ra_dog_2": "Fiziksel egzersiz için top getirme, halat çekme ya da çeviklik oyunları",
        "ra_cat_1": "Av içgüdüsünü canlandıran etkileşimli olta oyuncakları",
        "ra_cat_2": "Tırmanma ve zıplama oyunları",
        "rt_1": "Sevgisine sıcaklıkla karşılık ver — bu güven inşa eder",
        "rt_2": "Bazen teması onun başlatmasına izin ver — özerkliğine saygı göster",
        "rt_3": "Tutarlı işaretler kullan — sinyallerini çabucak öğrenecek",
        "rt_cat_vocal": "Ona karşılık ver — “sohbet” etmeye bayılır",
        "rt_dog_vocal": "Seslenmelerini karşılıksız bırakma — seninle iletişim kurmaya çalışıyor",
        "rt_body": "Beden diline dikkat et — {plural} sözsüz olarak çok şey anlatır",
        "rr_1": "Günlük tarama seansı — bunu birlikte vakit geçirmeyle birleştir",
        "rr_2": "Sakin anlarda kısa ve nazik bakım seansları",
        "rr_dog_ex": "Her gün bolca hareket: yürüyüş, koşu ya da oyun; ikinizin de sevdiği ne varsa",
        "rr_cat_ex": "Gün boyunca birkaç hareketli oyun seansı",
        "rr_water": "Her zaman ona ait sakin bir dinlenme yeri",
        "rr_feed": "Günün öngörülebilir bir ritmi: küçük olaylar hep aynı sırayla",
        "rr_litter": "Kendine ait, derli toplu ve hep aynı yerde duran özel bir köşe",
        "rd_1": "Sabah selamlaşma ritüeli — güne olumlu bir etkileşimle başlayın",
        "rd_2": "Yatmadan önce sarılmaya ya da sessizliğe ayrılmış bir zaman",
        "rd_3": "Her gün aynı saatte oyun zamanı",
        "rd_dog": "Her hafta yeni bir sokak eklenen düzenli bir yürüyüş",
        "rd_train": "Zihnini keskin tutmak için kısa bir eğitim seansı",
        "rd_meal": "Eve dönüş ritüeli: her gelişinde aynı kısa merhaba",
        "io_1": "Hareketli bir yaşam tarzı",
        "io_2": "Ona eşlik edecek zaman",
        "io_3": "Düzenli tüy bakımına bağlılık",
        "io_4": "Zihni zenginleştiren etkinliklerden keyif almak",
        "io_5": "Eğitime ve öğrenerek bağ kurmaya ilgi",
        "io_d1": "Sabırlı",
        "io_d2": "Sevgi dolu",
        "io_d3": "Tutarlı",
        # summary
        "sum_90": "Sen ve bu {bare} aynı dili konuşuyorsunuz, çoğu zaman sözsüz. İşe yarayanı küçük bir günlük ritüelle koru.",
        "sum_80": "Bu {bare_com} aranızda kolay bir ritim var ve sürprizlere de yer bırakıyor. Bir ritüel seç, derinleşmesine izin ver.",
        "sum_70": "Farklı tarzlar, gerçek bir bağ: ilgi gösterdikçe büyüyor. Aşağıdaki bölümler ritimlerinizin nerede ayrıldığını ve her biri için bir köprüyü gösteriyor.",
        "sum_learning": "Hâlâ birbirinizi öğreniyorsunuz: en ilginç bölüm. Aşağıdaki küçük denemelerden birini bir hafta dene, sonra neyin değiştiğine bak. Bu sayı sevgiyi ölçmez; yalnızca ritimlerinizin ne kadar kolay uyduğunu ölçer.",
        "err_day": "Bu ayda {day}. gün yok.",
        "err_year": "Doğum yılı {min} ile {max} arasında olmalı.",
        "err_future": "Doğum tarihi gelecekte olamaz.",
        "err_missing": "Gerekli alan eksik: {field}.",
        "asp_day_unknown": "Doğum günü bilinmiyor: yalnızca bir ay içinde neredeyse hiç yer değiştirmeyen yavaş gezegenler (Jüpiter'den Plüton'a) karşılaştırılıyor.",
        "asp_season": "Yalnızca doğum mevsimi biliniyor: yalnızca bir mevsimde neredeyse hiç yer değiştirmeyen Satürn'den Plüton'a kadarki gezegenler karşılaştırılıyor.",
        "asp_none": "Doğum ayı olmadan karşılaştırılacak gezegen konumu yok; bu yüzden açı da yok.",
        "asp_unscored": "Açılar bağınızın dokusunu anlatır; uyum endeksi elementlerden, Çin burcundan ve ırk mizacından hesaplanır.",
        "asp_window": "Doğum saati bilinmiyor; bu yüzden bir temas yalnızca olası doğum aralığının tamamında geçerliyse listeleniyor.",
        # quick compatibility tips
        "tip_energy_dog": "Enerjisi yüksek bir ırk: çoğu gün uzun bir yürüyüş ya da koşu ona göre.",
        "tip_energy_cat": "Enerjisi yüksek bir ırk: günde birkaç kısa, hareketli oyun ona göre.",
        "tip_attention": "İnsan seven bir ırk: yanında biri olduğunda en mutlu.",
        "tip_grooming": "Düzenli taranmayı seven tüyler: birlikte on sakin dakika.",
        "tip_vocal_cat": "Konuşkan bir ırk: sohbetlere hazır ol.",
        "tip_vocal_dog": "Sesli bir ırk: duyacağın çok şey olacak.",
        "tip_train": "Çabuk öğrenir: küçük numaralar en sevdiği oyunlardan.",
        # errors
        "err_breed_nf": "“{breed}” ırkı bulunamadı ({type_name}).",
        "err_month": "Ay 1 ile 12 arasında olmalı.",
        "err_breed": "Bilinmeyen ırk: {breed}",
        "err_date": "Geçersiz doğum tarihi biçimi. YYYY-AA-GG biçimini kullan.",
        # owner-chart pet recommendations (pet_compatibility)
        "pc_ideal": "Kediler: {cats}. Köpekler: {dogs}. Bu ırklar {sign} enerjinle doğal bir uyum içinde.",
        "pc_ideal_none": "Eşsiz enerjine ve yaşam tarzına uyan dostlar",
        "pc_bond_none": "Karşılıklı saygı ve anlayışa dayalı anlamlı bağlar kurar",
        "pc_care_none": "Anlayış ve şefkate dayalı bir bakım yaklaşımı",
    },
    "ru": {
        "comm_1": "{Pet} общается через постоянную телесную ласку и активно ищет твоего внимания. Она ясно даст понять, что ей нужно.",
        "comm_2": "У {pet_gen} тонкий стиль общения — следи за тихими сигналами и языком тела, а не за открытыми просьбами о внимании.",
        "comm_3": "Эта умная {bare} быстро учится понятно сообщать о своих нуждах. Она может даже придумать особые сигналы только для тебя.",
        "comm_4": "{Pet} общается сбалансированно — то голосом, то языком тела. Обращай внимание и на то, и на другое.",
        "act_1": "Эта подвижная {bare} оживает в движении: много игр и маленьких приключений, а темп выбираешь ты.",
        "act_2": "Эта энергичная {bare} будет звать тебя больше двигаться; ей подходит постоянное время для игры каждый день.",
        "act_3": "Спокойная {bare}: тихие минуты и мирное общество друг друга здесь получаются сами собой.",
        "act_4": "Эта спокойная {bare} дарит умиротворяющее присутствие — идеальная компания для тихих вечеров дома.",
        "act_5": "Сбалансированный уровень активности: {pet} любит и игры, и отдых, подстраиваясь под твою энергию.",
        "emo_1": "Скорее всего, вас ждёт глубокая эмоциональная связь: эта {bare} сильно привязывается и будет беззаветно тебе предана.",
        "emo_2": "Независимая, но любящая: {pet} проявляет нежность на своих условиях, и поэтому каждый такой момент особенный.",
        "emo_3": "Связь, основанная на уважении: {pet} ценит отношения, в которых уважают её потребность в личном пространстве.",
        "emo_4": "Тёплая, ровная связь — {pet} будет дарить тебе постоянную нежность и своё общество.",
        "str_1": "Природная ласковость {pet_gen} создаёт тёплую, любящую атмосферу",
        "str_2": "Высокий интеллект облегчает обучение и общение",
        "str_3": "Сбалансированный уровень энергии подходит к разному образу жизни",
        "str_4": "Благодаря дружелюбному нраву {pet} прекрасно ладит с гостями",
        "str_5": "Общая стихия — {el} — рождает естественное понимание",
        "gro_1": "Давать время побыть в одиночестве и смотреть, чем оно заполняется",
        "gro_2": "Найти в дне место для высокой энергии: чуть больше движения для вас обоих",
        "gro_3": "Регулярный ритуал вычёсывания, которого ждёте вы оба",
        "gro_4": "Учиться различать много разных звуков: сказано немало",
        "fac_energy_match": "{This_dat} нравится движение: совместные игры и небольшие прогулки задают вашим общим дням лёгкий темп.",
        "fac_energy_level": "{This_dat} нужно много движения — планируй активный распорядок дня.",
        "fac_calm": "{This_dat} по душе спокойный, неторопливый домашний ритм.",
        "fac_mismatch": "Эта неторопливая {bare} может не поспевать за очень активными занятиями.",
        "fac_indep": "Эта {bare} ценит время наедине с собой — идеально, если у тебя плотный график.",
        "fac_companion": "Эта {bare} расцветает в компании и может тяжело переносить твоё долгое отсутствие.",
        "fac_affection": "Готовься к морю любви! Эта {bare} от природы ласковая и преданная.",
        "fac_grooming": "Шерсть требует серьёзного ухода — на неё нужно выделять время каждый день.",
        "fac_lowmaint": "Шерсть почти не требует ухода — больше времени на общение!",
        "fac_intel": "Очень умный питомец — хорошо откликается на обучение и задачи для ума.",
        "fac_social": "Дружелюбие к гостям — отлично для гостеприимного дома.",
        "fac_reserved": "Может настороженно относиться к незнакомцам — идеально для тихого дома.",
        "rs_1": "Сильная планетарная гармония рождает между вами естественное понимание",
        "rs_2": "Ласковый нрав {pet_gen} укрепляет вашу эмоциональную связь",
        "rs_3": "Высокий интеллект облегчает общение и обучение",
        "rs_4": "Твоя заботливая натура идеально отвечает потребности питомца в общении",
        "rs_5": "Активный характер питомца придаёт вашим общим дням быстрый, игривый темп",
        "rc_1": "Несколько аспектов — точки роста: больше всего помогают маленькие постоянные ритуалы",
        "rc_2": "Энергии много: заложи в день чуть больше движения",
        "rc_3": "Баланс близости и простора: иногда пусть дистанцию выбирает питомец",
        "rc_4": "Шерсть, которая любит ежедневное вычёсывание, — хороший повод для десяти тихих минут вместе",
        "rc_5": "Много звуков: если отвечать на некоторые, шум превращается в разговор",
        "ra_fire_1": "Активные игры под стать твоей энергичной натуре",
        "ra_fire_2": "Вместе исследовать новые места — разнообразие не даёт заскучать вам обоим",
        "ra_earth_1": "Постоянный распорядок дня даёт чувство защищённости вам обоим",
        "ra_earth_2": "Тихие минуты близости с бережным вычёсыванием или массажем",
        "ra_air_1": "Интерактивные игрушки-головоломки и игры для ума",
        "ra_air_2": "Занятия, которые дают уму питомца хорошую задачку",
        "ra_water_1": "Тихие обнимашки в уютных уголках",
        "ra_water_2": "Мягкие игры, которые укрепляют эмоциональное доверие",
        "ra_dog_1": "Ежедневные энергичные прогулки или пробежки, чтобы выплеснуть энергию",
        "ra_dog_2": "Апорт, перетягивание или аджилити для физической нагрузки",
        "ra_cat_1": "Интерактивные игрушки-удочки, имитирующие охоту",
        "ra_cat_2": "Задачки на лазание и прыжки",
        "rt_1": "Тепло отвечай на нежность питомца — так растёт доверие",
        "rt_2": "Иногда позволяй питомцу самому идти на контакт — уважай его самостоятельность",
        "rt_3": "Используй одни и те же сигналы — питомец быстро их выучит",
        "rt_cat_vocal": "Отвечай кошке — она обожает «беседы»",
        "rt_dog_vocal": "Откликайся на лай и другие звуки — собака пытается что-то тебе сказать",
        "rt_body": "Следи за языком тела — {plural} очень многое сообщают без слов",
        "rr_1": "Ежедневное вычёсывание — совмещай его с временем близости",
        "rr_2": "Короткий бережный уход в спокойные моменты",
        "rr_dog_ex": "Много движения каждый день: прогулки, пробежки или игры — что нравится вам обоим",
        "rr_cat_ex": "Несколько активных игр в течение дня",
        "rr_water": "Тихое место для отдыха, которое всегда остаётся за питомцем",
        "rr_feed": "Предсказуемый ритм дня: маленькие события в одном и том же порядке",
        "rr_litter": "Свой укромный уголок — аккуратный и всегда на одном месте",
        "rd_1": "Утренний ритуал приветствия — начинайте день с доброго общения",
        "rd_2": "Особое время для обнимашек или тишины перед сном",
        "rd_3": "Игры по расписанию, каждый день в одно и то же время",
        "rd_dog": "Регулярная прогулка, где каждую неделю есть одна новая улица",
        "rd_train": "Короткое занятие, чтобы ум питомца оставался острым",
        "rd_meal": "Ритуал возвращения: одно и то же короткое «привет» каждый раз, когда ты входишь",
        "io_1": "Активный образ жизни",
        "io_2": "Время для общения с питомцем",
        "io_3": "Готовность к регулярному уходу за шерстью",
        "io_4": "Любовь к развивающим занятиям",
        "io_5": "Интерес к дрессировке и сближению через обучение",
        "io_d1": "Терпение",
        "io_d2": "Любовь",
        "io_d3": "Постоянство",
        "sum_90": "Вы с этой {bare_ins} говорите на одном языке, чаще всего без слов. Сбереги то, что уже работает, одним маленьким ежедневным ритуалом.",
        "sum_80": "Между тобой и этой {bare_ins} лёгкий ритм, и в нём есть место сюрпризам. Выбери один ритуал и дай ему углубиться.",
        "sum_70": "Разные стили и настоящая связь, которая растёт от внимания. Ниже видно, где ваши ритмы расходятся, и для каждого случая есть свой мостик.",
        "sum_learning": "Вы ещё узнаёте друг друга — и это самая интересная глава. Попробуй неделю одно маленькое упражнение из списка ниже и посмотри, что изменится. Это число не измеряет любовь, только то, насколько легко сходятся ваши ритмы.",
        "err_day": "В этом месяце нет {day}-го числа.",
        "err_year": "Год рождения должен быть от {min} до {max}.",
        "err_future": "Дата рождения не может быть в будущем.",
        "err_missing": "Не заполнено обязательное поле: {field}.",
        "asp_day_unknown": "День рождения неизвестен: сравниваются только медленные планеты (от Юпитера до Плутона), которые за месяц почти не смещаются.",
        "asp_season": "Известен только сезон рождения: сравниваются только планеты от Сатурна до Плутона, которые за сезон почти не смещаются.",
        "asp_none": "Без месяца рождения нет положений планет для сравнения, поэтому аспектов нет.",
        "asp_unscored": "Аспекты описывают характер вашей связи; индекс гармонии складывается из стихий, китайского зодиака и темперамента породы.",
        "asp_window": "Время рождения неизвестно, поэтому контакт показывается, только если он сохраняется на всём возможном отрезке рождения.",
        "tip_energy_dog": "Энергичная порода: длинная прогулка или пробежка почти каждый день ей по душе.",
        "tip_energy_cat": "Энергичная порода: несколько коротких живых игр в день ей по душе.",
        "tip_attention": "Порода для компании: лучше всего, когда рядом кто-то есть.",
        "tip_grooming": "Шерсть любит регулярное вычёсывание — это десять тихих минут вместе.",
        "tip_vocal_cat": "Разговорчивая порода: будут беседы.",
        "tip_vocal_dog": "Голосистая порода: слышно будет многое.",
        "tip_train": "Быстро учится: маленькие трюки — любимая игра.",
        "err_breed_nf": "Порода «{breed}» не найдена (вид: {type_name}).",
        "err_month": "Месяц должен быть от 1 до 12.",
        "err_breed": "Неизвестная порода: {breed}",
        "err_date": "Неверный формат даты рождения. Используй ГГГГ-ММ-ДД.",
        "pc_ideal": "Кошки: {cats}. Собаки: {dogs}. Эти породы естественно созвучны твоей энергии знака {sign}.",
        "pc_ideal_none": "Питомцы, которые подходят твоей уникальной энергии и образу жизни",
        "pc_bond_none": "Строит значимые связи на взаимном уважении и понимании",
        "pc_care_none": "Забота, основанная на понимании и сострадании",
    },
    "zh": {
        "comm_1": "{Pet}通过不断的身体亲昵来交流，并主动寻求你的关注。它会明确让你知道它需要什么。",
        "comm_2": "{Pet}的沟通方式很含蓄——留意那些安静的暗示和肢体语言，而不是明显的求关注。",
        "comm_3": "这只聪明的{bare}很快就能学会有效表达自己的需求，甚至可能发展出只对你用的独特信号。",
        "comm_4": "{Pet}的沟通方式很平衡——有时用声音，有时用肢体语言。两者都要留意。",
        "act_1": "这只活泼的{bare}在活动中最有精神：多玩耍、来点小冒险，节奏由你来定。",
        "act_2": "这只精力充沛的{bare}会邀你多动一动；每天固定一段玩耍时间最适合它。",
        "act_3": "一只安静的{bare}：安静的时光和平和的陪伴，在这里自然而然。",
        "act_4": "这只安静的{bare}带来令人安心的陪伴，是居家安静夜晚的理想伙伴。",
        "act_5": "活动量适中——{pet}既喜欢玩耍也喜欢休息，会配合你的能量节奏。",
        "emo_1": "很可能建立深厚的情感纽带——这只{bare}依恋很深，会成为你忠诚的伙伴。",
        "emo_2": "独立却有爱——{pet}按自己的方式表达亲近，让每个瞬间都格外特别。",
        "emo_3": "彼此尊重的联结——{pet}珍惜尊重它个人空间的关系。",
        "emo_4": "温暖而稳定的纽带——{pet}会持续给你爱与陪伴。",
        "str_1": "{Pet}天生的亲昵营造出温暖有爱的氛围",
        "str_2": "高智商让训练与沟通更轻松",
        "str_3": "适中的精力水平适合多种生活方式",
        "str_4": "友善的天性让{pet}和来客相处融洽",
        "str_5": "共同的{el}元素带来天然的理解",
        "gro_1": "给它独处的时间，看看它会怎么度过",
        "gro_2": "每天为它充沛的精力留出时间：你们俩都多动一动",
        "gro_3": "一个你们俩都期待的固定梳毛小仪式",
        "gro_4": "学着听懂它的各种声音：它有很多话要说",
        "fac_energy_match": "这只{bare}喜欢动起来：一起玩耍、出门走走，会让你们相处的日子有轻松的节奏。",
        "fac_energy_level": "这只{bare}需要大量运动——安排好活跃的日常吧。",
        "fac_calm": "这只悠闲的{bare}很享受安静的居家节奏。",
        "fac_mismatch": "这只温和的{bare}可能跟不上高强度的活动。",
        "fac_indep": "这只{bare}很享受独处——如果你日程繁忙，再合适不过。",
        "fac_companion": "这只{bare}喜欢有人陪伴，长时间独处可能会难受。",
        "fac_affection": "准备好被爱包围吧！这只{bare}天生亲人又忠诚。",
        "fac_grooming": "毛发需要精心打理，每天都要投入梳理时间。",
        "fac_lowmaint": "毛发好打理，几乎不用梳理——有更多时间增进感情！",
        "fac_intel": "非常聪明——对训练和脑力刺激反应良好。",
        "fac_social": "对来客很友好——非常适合热闹的家庭。",
        "fac_reserved": "可能对陌生人有戒心——更适合安静的家。",
        "rs_1": "强烈的行星和谐让你们自然而然地相互理解",
        "rs_2": "{Pet}亲人的天性加深了你们的情感纽带",
        "rs_3": "高智商让沟通与训练更容易",
        "rs_4": "你善于照顾的天性完美满足它对陪伴的需要",
        "rs_5": "它活泼的个性让你们共度的日子轻快又好玩",
        "rc_1": "有几个相位是成长点：小而稳定的仪式最有帮助",
        "rc_2": "它精力旺盛：在一天里多安排一点活动",
        "rc_3": "在亲近与空间之间找平衡：有时让它自己决定距离",
        "rc_4": "这身毛喜欢天天梳——正好有理由一起安静十分钟",
        "rc_5": "声音很多：回应其中一些，吵闹就变成了对话",
        "ra_fire_1": "与你活力天性相配的活跃游戏时间",
        "ra_fire_2": "一起探索新空间——变化让你们都保持兴致",
        "ra_earth_1": "规律的日常给你们彼此带来安全感",
        "ra_earth_2": "通过轻柔的梳毛或按摩共享安静的亲密时光",
        "ra_air_1": "互动益智玩具和锻炼脑力的游戏",
        "ra_air_2": "锻炼它智力的训练",
        "ra_water_1": "在舒适的角落里安静地依偎",
        "ra_water_2": "建立情感信任的温柔游戏",
        "ra_dog_1": "每天快走或跑步来释放精力",
        "ra_dog_2": "捡球、拔河或敏捷游戏来锻炼身体",
        "ra_cat_1": "模拟狩猎的互动逗猫棒",
        "ra_cat_2": "攀爬与跳跃游戏",
        "rt_1": "温暖地回应它的亲昵——这能建立信任",
        "rt_2": "有时让它主动来亲近你——尊重它的自主",
        "rt_3": "使用一致的指令——它很快就会学会你的信号",
        "rt_cat_vocal": "回应它——它很享受“聊天”",
        "rt_dog_vocal": "回应它的叫声——它在努力和你交流",
        "rt_body": "留意它的肢体语言——{plural}不用言语也能表达很多",
        "rr_1": "每天梳毛——顺便享受亲密时光",
        "rr_2": "在平静的时候做短暂、温柔的打理",
        "rr_dog_ex": "每天充足的活动：散步、跑步或游戏，你们俩喜欢什么就做什么",
        "rr_cat_ex": "一天中安排多次活跃的游戏时间",
        "rr_water": "一个永远属于它的安静休息处",
        "rr_feed": "可预期的一天节奏：小事总按同样的顺序发生",
        "rr_litter": "一个属于它自己的私密角落，整洁且位置固定",
        "rd_1": "早晨问候仪式——以愉快的互动开启一天",
        "rd_2": "睡前专属的依偎或安静时光",
        "rd_3": "每天同一时间的固定游戏时间",
        "rd_dog": "固定的散步，每周加一条新街道",
        "rd_train": "简短的训练，让它的头脑保持敏锐",
        "rd_meal": "回家的小仪式：每次进门都用同样简短的招呼",
        "io_1": "积极活跃的生活方式",
        "io_2": "有时间陪伴",
        "io_3": "愿意坚持定期梳理",
        "io_4": "喜欢益智丰容活动",
        "io_5": "乐于训练，在学习中增进感情",
        "io_d1": "耐心",
        "io_d2": "有爱",
        "io_d3": "始终如一",
        "sum_90": "你和你的{plural}说着同一种语言，大多不需要言语。用一个每天的小仪式，守护已经很好的部分。",
        "sum_80": "你和你的{plural}之间节奏轻松，也留着惊喜的空间。挑一个小仪式，让它慢慢加深。",
        "sum_70": "风格不同，联结却是真的，而且会随着用心而生长。下面会列出你们节奏不同的地方，以及每处可以搭的一座小桥。",
        "sum_learning": "你们还在彼此熟悉——这是最有意思的一章。从下面挑一个小实验试一周，再看看有什么变化。这个数字不衡量爱，只衡量你们的节奏有多容易合拍。",
        "err_day": "该月份没有{day}日。",
        "err_year": "出生年份必须在{min}到{max}之间。",
        "err_future": "出生日期不能是未来的日期。",
        "err_missing": "缺少必填字段：{field}。",
        "asp_day_unknown": "出生日期不详：只比较一个月内几乎不移动的慢行星（木星到冥王星）。",
        "asp_season": "只知道出生季节：只比较一个季节内几乎不移动的土星到冥王星。",
        "asp_none": "没有出生月份，就没有可比较的行星位置，所以没有相位。",
        "asp_unscored": "相位描述的是你们联结的质感；和谐指数由元素、生肖和品种性情计算得出。",
        "asp_window": "出生时间不详，所以只有在整个可能的出生时段内都成立的相位才会列出。",
        "tip_energy_dog": "高能量品种：大多数日子来一次长距离散步或跑步，它会很开心。",
        "tip_energy_cat": "高能量品种：每天几次短而热闹的游戏最适合它。",
        "tip_attention": "黏人的品种：身边有人时最开心。",
        "tip_grooming": "这身毛需要常梳——正好是十分钟安静的相处。",
        "tip_vocal_cat": "话痨品种：准备好“聊天”吧。",
        "tip_vocal_dog": "爱出声的品种：会有很多话要“说”。",
        "tip_train": "学得很快：小把戏是它最爱的游戏之一。",
        "err_breed_nf": "未找到{type_name}品种“{breed}”。",
        "err_month": "月份必须在1到12之间。",
        "err_breed": "未知品种：{breed}",
        "err_date": "出生日期格式无效，请使用 YYYY-MM-DD。",
        "pc_ideal": "猫：{cats}。狗：{dogs}。这些品种与你的{sign}能量天然共鸣。",
        "pc_ideal_none": "与你独特能量和生活方式相契合的宠物",
        "pc_bond_none": "在相互尊重与理解中建立有意义的联结",
        "pc_care_none": "以理解与同情为基础的照顾方式",
    },
}


# ─── Aspect interpretations (pet bond) ──────────────────────────────
# planet: (owner side, pet side) as bare noun phrases
PLANET_MEANINGS = {
    "tr": {
        "Sun": ("temel kimlik ve canlılık", "temel mizaç"),
        "Moon": ("duygular ve şefkat", "duygusal ihtiyaçlar ve konfor"),
        "Mercury": ("iletişim tarzı", "öğrenme ve tepki verme"),
        "Venus": ("sevgi ve değerler", "sosyallik ve keyif"),
        "Mars": ("enerji ve kararlılık", "hareket düzeyi ve dürtü"),
        "Jupiter": ("iyimserlik ve cömertlik", "oyunculuk ve genişleme"),
        "Saturn": ("disiplin ve sorumluluk", "sınırlar ve rutin"),
        "Uranus": ("özgünlük ve değişim", "öngörülemezlik"),
        "Neptune": ("sezgi ve maneviyat", "hassasiyet ve rüyalar"),
        "Pluto": ("dönüşüm ve yoğunluk", "derin içgüdüler"),
        "_": ("enerji", "yaradılış"),
    },
    "ru": {
        "Sun": ("суть личности и жизненная сила", "базовый темперамент"),
        "Moon": ("эмоции и способ заботы", "эмоциональные потребности и комфорт"),
        "Mercury": ("стиль общения", "обучаемость и отзывчивость"),
        "Venus": ("нежность и ценности", "общительность и удовольствие"),
        "Mars": ("энергия и напористость", "активность и азарт"),
        "Jupiter": ("оптимизм и щедрость", "игривость и размах"),
        "Saturn": ("дисциплина и ответственность", "границы и режим"),
        "Uranus": ("уникальность и перемены", "непредсказуемость"),
        "Neptune": ("интуиция и духовность", "чувствительность и сны"),
        "Pluto": ("трансформация и интенсивность", "глубинные инстинкты"),
        "_": ("энергия", "природа"),
    },
    "zh": {
        "Sun": ("核心身份与活力", "基本性情"),
        "Moon": ("情绪与养育方式", "情感需求与安适感"),
        "Mercury": ("沟通方式", "学习与回应能力"),
        "Venus": ("爱意与价值观", "社交天性与享乐"),
        "Mars": ("精力与主动性", "活动量与冲劲"),
        "Jupiter": ("乐观与慷慨", "玩心与扩展"),
        "Saturn": ("自律与责任", "边界与作息"),
        "Uranus": ("独特性与变化", "不可预测性"),
        "Neptune": ("直觉与灵性", "敏感与梦境"),
        "Pluto": ("蜕变与强度", "深层本能"),
        "_": ("能量", "天性"),
    },
}

# aspect: (quality, desc)
ASPECT_TYPES = {
    "tr": {
        "Conjunction": ("kaynaştıran", "güçlü bir enerji kaynaşması"),
        "Trine": ("akıcı", "doğal bir uyum ve rahatlık"),
        "Sextile": ("fırsatlar sunan", "destekleyici bir bağ"),
        "Square": ("esneten", "büyümeyi tetikleyen bir sürtünme"),
        "Opposition": ("dengeleyen", "birbirini tamamlayan enerjiler"),
        "_": ("birleştiren", "birbirine bağlı enerjiler"),
    },
    "ru": {
        "Conjunction": ("слияние", "мощное слияние энергий"),
        "Trine": ("лёгкий поток", "естественная гармония и лёгкость"),
        "Sextile": ("благоприятное взаимодействие", "поддержка и новые возможности"),
        "Square": ("трение", "напряжение, которое побуждает к росту"),
        "Opposition": ("притяжение противоположностей", "взаимодополняющие энергии"),
        "_": ("связь", "переплетённые энергии"),
    },
    "zh": {
        "Conjunction": ("交融", "强大的能量融合"),
        "Trine": ("流畅", "自然的和谐与轻松"),
        "Sextile": ("机遇", "相互支持的力量"),
        "Square": ("磨合", "促进成长的张力"),
        "Opposition": ("平衡", "互补的能量"),
        "_": ("关联", "相互关联的能量"),
    },
}

MEANING = {
    "tr": "Senin tarafında {o}, {pet_gen} tarafında {p} — bu iki enerji {q} bir açıyla buluşuyor. Ortaya {desc} çıkıyor.",
    "ru": "С твоей стороны — {o}, со стороны {pet_gen} — {p}: между ними возникает {q}. Итог — {desc}.",
    "zh": "你的“{o}”与{pet}的“{p}”形成一种{q}型的联结，带来{desc}。",
}

# pet planet → (harmonious, challenging)
PET_BEHAVIOR = {
    "tr": {
        "Sun": ("{Pet} doğal olarak sana yönelir; seni kendi insanı olarak tanır.",
                "{Pet} zaman zaman bağımsızlığını ilan edip sınırları yoklayabilir."),
        "Moon": ("{Pet} yanında duygusal olarak güvende hisseder ve bunu huzuruyla belli eder.",
                 "{Pet_gen} ruh hali değişken olabilir ve her zaman seninkiyle örtüşmeyebilir."),
        "Mercury": ("{Pet} sesine iyi karşılık verir ve işaretlerini çabucak kapar.",
                    "İletişim sabır gerektirebilir — farklı yaklaşımlar dene."),
        "Venus": ("{Pet} sevgisini açıkça gösterir ve senin tarafından şımartılmaktan keyif alır.",
                  "{Pet_gen} konfor tercihleri beklediğinden farklı olabilir."),
        "Mars": ("{Pet_gen} hareket isteği ile senin enerjin kolayca aynı ritme oturur.",
                 "Hareket düzeyindeki farklar bilinçli bir denge gerektirebilir."),
        "Jupiter": ("{Pet} hayatına neşe ve ferahlık katar.",
                    "{Pet} coşkusuyla sınırları zorlayabilir."),
        "Saturn": ("{Pet} rutinlere saygı duyar ve sağladığın düzenin kıymetini bilir.",
                   "{Pet} bazı kurallara direnebilir ya da kendini kısıtlanmış hissedebilir."),
        "_": ("{Pet}, {p} yanını senin enerjini tamamlayan biçimlerde ifade eder.",
              "{Pet}, {p} yanını senin enerjinle tezat oluşturan biçimlerde ifade eder."),
    },
    "ru": {
        "Sun": ("{Pet} естественно тянется к тебе и признаёт тебя своим человеком.",
                "{Pet} может порой отстаивать независимость, проверяя границы."),
        "Moon": ("{Pet} чувствует себя рядом с тобой эмоционально защищённой и показывает это своим довольством.",
                 "У {pet_gen} бывают перепады настроения, которые не всегда совпадают с твоими."),
        "Mercury": ("{Pet} хорошо откликается на твой голос и быстро улавливает твои сигналы.",
                    "Общение может потребовать терпения — пробуй разные подходы."),
        "Venus": ("{Pet} открыто проявляет нежность и любит, когда ты её балуешь.",
                  "Представления {pet_gen} о комфорте могут отличаться от того, чего ты ждёшь."),
        "Mars": ("Азарт {pet_gen} и твоя энергия легко попадают в один ритм.",
                 "Разница в уровне активности может потребовать сознательного баланса."),
        "Jupiter": ("{Pet} приносит в твою жизнь радость и простор.",
                    "{Pet} может в порыве энтузиазма переходить границы."),
        "Saturn": ("{Pet} уважает распорядок и ценит структуру, которую ты создаёшь.",
                   "{Pet} может сопротивляться некоторым правилам или чувствовать себя скованной."),
        "_": ("{P} — эта сторона {pet_gen} проявляется так, что дополняет твою энергию.",
              "{P} — эта сторона {pet_gen} проявляется так, что контрастирует с твоей энергией."),
    },
    "zh": {
        "Sun": ("{Pet}自然地亲近你，认定你就是它的人。",
                "{Pet}有时会坚持独立，试探你的底线。"),
        "Moon": ("{Pet}和你在一起时情感上很有安全感，并用满足的状态表现出来。",
                 "{Pet}的情绪可能起伏不定，并不总与你同步。"),
        "Mercury": ("{Pet}对你的声音反应很好，能很快领会你的暗示。",
                    "沟通可能需要耐心——试试不同的方式。"),
        "Venus": ("{Pet}毫不掩饰地表达爱意，很享受被你宠着。",
                  "{Pet}对舒适的偏好可能和你预想的不一样。"),
        "Mars": ("{Pet}的冲劲和你的精力很容易合上节拍。",
                 "活动量的差异可能需要你有意识地去平衡。"),
        "Jupiter": ("{Pet}为你的生活带来快乐与开阔。",
                    "{Pet}热情高涨时可能会越界。"),
        "Saturn": ("{Pet}尊重作息，也珍惜你提供的秩序。",
                   "{Pet}可能会抗拒某些规矩，或觉得受到束缚。"),
        "_": ("{Pet}表达{p}的方式，与你的能量相互补充。",
              "{Pet}表达{p}的方式，与你的能量形成对比。"),
    },
}

# owner planet → (harmonious, challenging)
OWNER_EXPERIENCE = {
    "tr": {
        "Sun": ("Kendini ona doğal olarak bağlı hissediyor, onda kendinden parçalar görüyorsun.",
                "Beklentilerini bilinçli olarak uyarlaman gerekebilir."),
        "Moon": ("Aranızdaki duygusal bağ derin ve besleyici.",
                 "Şefkat gösterme biçimini bu dostuna göre ayarlaman gerekebilir."),
        "Mercury": ("Birbirinizin işaretlerini sezgisel olarak anlıyorsunuz.",
                    "Birlikte yeni bir “dil” öğreniyorsunuz."),
        "Venus": ("Aranızda sevgi kendiliğinden akıyor.",
                  "Birbirinizin sevgi dilini öğrenmek zaman alır."),
        "Mars": ("Enerjiniz ve hareket tercihleriniz iyi örtüşüyor.",
                 "Enerji farklarını yönetmek yolculuğunuzun bir parçası."),
        "_": ("{Pet_gen} doğasının bu yanıyla doğal bir uyum içindesin.",
              "{Pet_gen} doğasının bu yanını anlamayı öğreniyorsun."),
    },
    "ru": {
        "Sun": ("Ты чувствуешь естественную связь и узнаёшь в питомце черты себя.",
                "Возможно, придётся осознанно скорректировать свои ожидания."),
        "Moon": ("Ваша эмоциональная связь ощущается глубокой и питающей.",
                 "Твой стиль заботы, возможно, придётся подстроить под этого питомца."),
        "Mercury": ("Вы интуитивно понимаете сигналы друг друга.",
                    "Вы вместе осваиваете новый «язык»."),
        "Venus": ("Нежность между вами течёт естественно.",
                  "Чтобы выучить языки любви друг друга, нужно время."),
        "Mars": ("Ваши энергия и предпочтения в активности хорошо совпадают.",
                 "Умение справляться с разницей в энергии — часть вашего пути."),
        "_": ("Эта сторона натуры {pet_gen} тебе естественно близка.",
              "Ты учишься понимать эту сторону натуры {pet_gen}."),
    },
    "zh": {
        "Sun": ("你感到彼此天然相连，在它身上看到自己的影子。",
                "你可能需要有意识地调整自己的期待。"),
        "Moon": ("你们的情感纽带深厚而温暖滋养。",
                 "你照顾它的方式可能需要为它做些调整。"),
        "Mercury": ("你们凭直觉就能读懂彼此的信号。",
                    "你们正在一起学习一种新的“语言”。"),
        "Venus": ("爱意在你们之间自然流动。",
                  "学会彼此的爱的语言需要时间。"),
        "Mars": ("你们的精力和活动偏好很契合。",
                 "调和精力上的差异，是你们共同旅程的一部分。"),
        "_": ("你与{pet}天性中的这一面自然共鸣。",
              "你正在学习理解{pet}天性中的这一面。"),
    },
}

ADVICE = {
    "tr": (
        ["Bu doğal bağı birlikte geçirdiğiniz kaliteli zamanla besle.",
         "Bu açı bir armağan — bırak kendiliğinden aksın.",
         "Bu gücü düzenli bağ kurma etkinlikleriyle pekiştir.",
         "Bu alanda paylaştığınız doğal uyuma güven."],
        ["Sabır ve tutarlılık bu farkı kapatmana yardım eder.",
         "Bunu karşılıklı büyüme için bir fırsat olarak gör.",
         "İki taraftan da küçük ayarlamalar bu gerilimi yumuşatır.",
         "Bunu birlikte aşmak bağınızı derinleştirecek."],
    ),
    "ru": (
        ["Питай эту естественную связь временем, проведённым вместе.",
         "Этот аспект — подарок: позволь ему течь естественно.",
         "Опирайся на эту силу и укрепляй её регулярными совместными занятиями.",
         "Доверься естественной гармонии, которая есть между вами в этой сфере."],
        ["Терпение и последовательность помогут преодолеть эту разницу.",
         "Смотри на это как на возможность расти вместе.",
         "Небольшие шаги навстречу с обеих сторон смягчат это напряжение.",
         "Пройдя через это вместе, вы станете ещё ближе."],
    ),
    "zh": (
        ["通过高质量的相处来滋养这份天然的联结。",
         "这个相位是一份礼物——让它自然流动。",
         "用规律的亲密互动来巩固这份优势。",
         "相信你们在这方面共有的天然和谐。"],
        ["耐心与一致会帮你们跨越这份差异。",
         "把它看作共同成长的机会。",
         "双方都做些小调整，就能缓和这份张力。",
         "一起走过这段磨合，你们的联结会更深。"],
    ),
}


def aspect_interpretation(lang: str, owner_planet: str, pet_planet: str, aspect: str,
                          pet_type: str, harmony: float) -> Dict[str, str]:
    ctx = _ctx(lang, pet_type)
    pm = PLANET_MEANINGS[lang]
    o = pm.get(owner_planet, pm["_"])[0]
    p = pm.get(pet_planet, pm["_"])[1]
    at = ASPECT_TYPES[lang]
    q, desc = at.get(aspect, at["_"])
    i = 0 if aspect in ("Conjunction", "Trine", "Sextile") else 1   # by aspect type

    meaning = MEANING[lang].format(o=o, p=p, q=q, desc=desc, **ctx)
    beh = PET_BEHAVIOR[lang]
    pet_behavior = beh.get(pet_planet, beh["_"])[i].format(p=p, P=p[:1].upper() + p[1:], **ctx)
    exp = OWNER_EXPERIENCE[lang]
    owner_experience = exp.get(owner_planet, exp["_"])[i].format(**ctx)
    advice = ADVICE[lang][i][pm_.stable_index(len(ADVICE[lang][i]), owner_planet, pet_planet, aspect)]
    return {
        "meaning": meaning,
        "pet_behavior": pet_behavior,
        "owner_experience": owner_experience,
        "advice": advice,
    }


# ─── Breed display names and search synonyms ───────────────────────
# `name` in the API stays the English id; these are what people read and type.
# (tr, ru, zh). English display = the id.
BREED_NAMES: Dict[str, Dict[str, tuple]] = {
    "cat": {
        "Tekir (Tabby)": ("Tekir", "Табби (тэкир)", "狸花猫（虎斑）"),
        "Calico": ("Üç renkli (Calico)", "Трёхцветная (калико)", "三花猫"),
        "Tuxedo": ("Smokin desenli (Tuxedo)", "«Смокинг» (чёрно-белая)", "奶牛猫"),
        "Smoke": ("Duman renkli (Smoke)", "Дымчатая", "烟色猫"),
        "Tortoiseshell": ("Kaplumbağa desenli", "Черепаховая", "玳瑁猫"),
        "Mixed Breed": ("Melez", "Метис", "混血猫"),
        "Domestic Shorthair": ("Kısa tüylü ev kedisi", "Домашняя короткошёрстная", "家养短毛猫"),
        "Domestic Longhair": ("Uzun tüylü ev kedisi", "Домашняя длинношёрстная", "家养长毛猫"),
        "Unknown / Stray": ("Sokak kedisi / Bilinmiyor", "Уличная / неизвестно", "流浪猫 / 不详"),
        "Persian": ("İran kedisi (Persian)", "Персидская", "波斯猫"),
        "Maine Coon": ("Maine Coon", "Мейн-кун", "缅因猫"),
        "Siamese": ("Siyam", "Сиамская", "暹罗猫"),
        "British Shorthair": ("British Shorthair", "Британская короткошёрстная", "英国短毛猫"),
        "Ragdoll": ("Ragdoll", "Рэгдолл", "布偶猫"),
        "Bengal": ("Bengal", "Бенгальская", "孟加拉豹猫"),
        "Abyssinian": ("Habeş kedisi", "Абиссинская", "阿比西尼亚猫"),
        "Scottish Fold": ("Scottish Fold", "Шотландская вислоухая", "苏格兰折耳猫"),
        "Sphynx": ("Sfenks (Sphynx)", "Сфинкс", "斯芬克斯无毛猫"),
        "Russian Blue": ("Rus mavisi", "Русская голубая", "俄罗斯蓝猫"),
        "Burmese": ("Burma kedisi", "Бурманская", "缅甸猫"),
        "Birman": ("Birman", "Бирманская (священная бирма)", "伯曼猫"),
        "Norwegian Forest Cat": ("Norveç orman kedisi", "Норвежская лесная", "挪威森林猫"),
        "Exotic Shorthair": ("Exotic Shorthair", "Экзотическая короткошёрстная", "异国短毛猫"),
        "Tonkinese": ("Tonkinez", "Тонкинская", "东奇尼猫"),
        "Turkish Angora": ("Ankara kedisi (Angora)", "Турецкая ангора", "土耳其安哥拉猫"),
        "Turkish Van": ("Van kedisi", "Турецкий ван", "土耳其梵猫"),
        "Bombay": ("Bombay", "Бомбейская", "孟买猫"),
        "Devon Rex": ("Devon Rex", "Девон-рекс", "德文卷毛猫"),
        "Ragamuffin": ("Ragamuffin", "Рагамаффин", "褴褛猫"),
        "American Shorthair": ("Amerikan kısa tüylü", "Американская короткошёрстная", "美国短毛猫"),
        "Himalayan": ("Himalaya kedisi", "Гималайская", "喜马拉雅猫"),
        "Somali": ("Somali", "Сомали", "索马里猫"),
        "Chartreux": ("Chartreux (Kartuzyen)", "Шартрез", "沙特尔猫"),
        "Oriental Shorthair": ("Oriental kısa tüylü", "Ориентальная короткошёрстная", "东方短毛猫"),
        "Cornish Rex": ("Cornish Rex", "Корниш-рекс", "柯尼斯卷毛猫"),
        "Aegean Cat": ("Ege kedisi", "Эгейская кошка", "爱琴海猫"),
        "Anatolian Cat": ("Anadolu kedisi", "Анатолийская кошка", "安纳托利亚猫"),
        "Siberian": ("Sibirya kedisi", "Сибирская", "西伯利亚森林猫"),
        "British Longhair": ("British Longhair", "Британская длинношёрстная", "英国长毛猫"),
        "Egyptian Mau": ("Mısır Mau", "Египетская мау", "埃及猫"),
        "Korat": ("Korat", "Корат", "呵叻猫"),
        "Ocicat": ("Ocicat", "Оцикет", "欧西猫"),
    },
    "dog": {
        "Mixed Breed Dog": ("Melez köpek", "Метис", "混血犬"),
        "Street Dog / Stray": ("Sokak köpeği / Bilinmiyor", "Уличная собака / неизвестно", "流浪狗 / 不详"),
        "Chihuahua": ("Chihuahua", "Чихуахуа", "吉娃娃"),
        "French Bulldog": ("Fransız bulldog", "Французский бульдог", "法国斗牛犬"),
        "Pomeranian": ("Pomeranian", "Померанский шпиц", "博美犬"),
        "Yorkshire Terrier": ("Yorkshire terrier", "Йоркширский терьер", "约克夏梗"),
        "Shih Tzu": ("Shih Tzu", "Ши-тцу", "西施犬"),
        "Dachshund": ("Dachshund (sosis köpek)", "Такса", "腊肠犬"),
        "Pug": ("Pug", "Мопс", "巴哥犬"),
        "Beagle": ("Beagle", "Бигль", "比格犬"),
        "Cocker Spaniel": ("Cocker spaniel", "Кокер-спаниель", "可卡犬"),
        "Border Collie": ("Border collie", "Бордер-колли", "边境牧羊犬"),
        "Australian Shepherd": ("Avustralya çoban köpeği", "Австралийская овчарка (аусси)", "澳大利亚牧羊犬"),
        "Bulldog (English)": ("İngiliz bulldog", "Английский бульдог", "英国斗牛犬"),
        "Boxer": ("Boxer", "Боксёр", "拳师犬"),
        "Golden Retriever": ("Golden retriever", "Золотистый ретривер", "金毛寻回犬"),
        "Labrador Retriever": ("Labrador retriever", "Лабрадор-ретривер", "拉布拉多寻回犬"),
        "German Shepherd": ("Alman çoban köpeği", "Немецкая овчарка", "德国牧羊犬"),
        "Rottweiler": ("Rottweiler", "Ротвейлер", "罗威纳犬"),
        "Doberman Pinscher": ("Doberman", "Доберман", "杜宾犬"),
        "Great Dane": ("Danua (Great Dane)", "Немецкий дог", "大丹犬"),
        "Siberian Husky": ("Sibirya kurdu (Husky)", "Сибирский хаски", "西伯利亚雪橇犬（哈士奇）"),
        "Alaskan Malamute": ("Alaska malamutu", "Аляскинский маламут", "阿拉斯加雪橇犬"),
        "Bernese Mountain Dog": ("Bernese dağ köpeği", "Бернский зенненхунд", "伯恩山犬"),
        "Saint Bernard": ("Saint Bernard", "Сенбернар", "圣伯纳犬"),
        "Standard Poodle": ("Standart kaniş (Poodle)", "Стандартный пудель", "标准贵宾犬"),
        "Jack Russell Terrier": ("Jack Russell terrier", "Джек-рассел-терьер", "杰克罗素梗"),
        "Bull Terrier": ("Bull terrier", "Бультерьер", "牛头梗"),
        "Scottish Terrier": ("İskoç terrier", "Скотч-терьер", "苏格兰梗"),
        "West Highland White Terrier": ("West Highland white terrier", "Вест-хайленд-уайт-терьер", "西高地白梗"),
        "Akita": ("Akita", "Акита-ину", "秋田犬"),
        "Shiba Inu": ("Shiba Inu", "Сиба-ину", "柴犬"),
        "Corgi (Pembroke Welsh)": ("Corgi (Pembroke Welsh)", "Вельш-корги пемброк", "柯基犬（彭布罗克）"),
        "Cavalier King Charles Spaniel": ("Cavalier King Charles spaniel", "Кавалер-кинг-чарльз-спаниель", "查理士王小猎犬"),
        "Miniature Schnauzer": ("Minyatür schnauzer", "Цвергшнауцер", "迷你雪纳瑞"),
        "Dalmatian": ("Dalmaçyalı", "Далматин", "斑点狗（大麦町犬）"),
        "Kangal (Anatolian Shepherd)": ("Kangal (Anadolu çoban köpeği)", "Кангал (анатолийская овчарка)", "坎高犬（安纳托利亚牧羊犬）"),
        "Maltese": ("Maltız (Maltese)", "Мальтезе (мальтийская болонка)", "马尔济斯犬"),
        "Cane Corso": ("Cane Corso", "Кане-корсо", "卡斯罗犬"),
        "Bichon Frise": ("Bichon frise", "Бишон фризе", "比熊犬"),
        "Toy / Miniature Poodle": ("Toy / minyatür kaniş", "Той / миниатюрный пудель", "泰迪 / 迷你贵宾犬"),
        "Belgian Malinois": ("Malinois (Belçika çoban köpeği)", "Малинуа (бельгийская овчарка)", "马犬（比利时马林诺斯犬）"),
        "Shetland Sheepdog": ("Shetland çoban köpeği (Sheltie)", "Шелти", "喜乐蒂牧羊犬"),
        "Vizsla": ("Vizsla (Macar av köpeği)", "Венгерская выжла", "维兹拉犬"),
        "Weimaraner": ("Weimaraner", "Веймаранер", "魏玛犬"),
        "Samoyed": ("Samoyed", "Самоед", "萨摩耶"),
        "Basset Hound": ("Basset hound", "Бассет-хаунд", "巴吉度猎犬"),
        "Newfoundland": ("Newfoundland", "Ньюфаундленд", "纽芬兰犬"),
        "Papillon": ("Papillon", "Папийон", "蝴蝶犬"),
    },
}

# Words people type for a breed, any language (matched after normalisation:
# case, Turkish ı/İ, accents and ё are folded). Display names match too.
BREED_ALIASES: Dict[str, Dict[str, List[str]]] = {
    "cat": {
        "Tekir (Tabby)": ["tabby", "tekir", "tekir kedi", "табби", "полосатая", "полосатая кошка", "狸花猫", "狸花", "虎斑"],
        "Calico": ["üç renkli", "калико", "трёхцветка", "三花"],
        "Tuxedo": ["smokin", "siyah beyaz kedi", "чёрно-белая", "燕尾服猫"],
        "Smoke": ["duman", "дымчатая", "烟色"],
        "Tortoiseshell": ["tortie", "kaplumbağa", "черепаховая", "玳瑁"],
        "Mixed Breed": ["mixed", "mix", "mixed breed", "melez", "melez kedi", "karışık", "kırma", "метис",
                        "беспородная", "беспородная кошка", "混血", "混种", "串串"],
        "Domestic Shorthair": ["dsh", "domestic", "ev kedisi", "kısa tüylü", "домашняя", "дворовая кошка",
                               "家猫", "土猫", "中华田园猫"],
        "Domestic Longhair": ["dlh", "uzun tüylü", "длинношёрстная", "长毛猫"],
        "Unknown / Stray": ["stray", "street cat", "alley cat", "rescue", "sokak kedisi", "sokak", "barınak",
                            "bilinmiyor", "bilmiyorum", "уличная", "уличная кошка", "бездомная", "приют",
                            "не знаю", "流浪猫", "街猫", "不知道"],
        "Persian": ["iran kedisi", "acem", "перс", "波斯"],
        "Siamese": ["siam", "siyam", "сиамка", "暹罗"],
        "British Shorthair": ["british", "brit", "british kedi", "британец", "британская", "英短", "蓝猫"],
        "Scottish Fold": ["scottish", "fold", "iskoç", "skoç", "скоттиш", "вислоухая", "折耳"],
        "Exotic Shorthair": ["exotic", "garfield", "экзот", "加菲猫", "加菲"],
        "Turkish Angora": ["angora", "ankara kedisi", "ангора", "安哥拉"],
        "Turkish Van": ["van", "van kedisi", "ван", "梵猫"],
        "Sphynx": ["sfenks", "tüysüz", "无毛猫"],
        "Norwegian Forest Cat": ["norveç", "норвежская", "挪威森林"],
        "Russian Blue": ["rus mavisi", "русская голубая", "俄罗斯蓝"],
        "Maine Coon": ["mainecoon", "мейн кун", "мейнкун", "缅因"],
        "Ragdoll": ["рэгдолл", "布偶"],
        "Bengal": ["бенгал", "豹猫"],
        "Abyssinian": ["habeş", "абиссинка", "阿比"],
        "Himalayan": ["himalaya", "гималайская", "喜马拉雅"],
        "Aegean Cat": ["ege kedisi", "ege", "aegean", "эгейская", "爱琴海"],
        "Anatolian Cat": ["anadolu kedisi", "anatolian", "анатолийская", "安纳托利亚"],
        "Siberian": ["sibirya", "sibirya kedisi", "сибирская", "сибирка", "西伯利亚"],
        "Egyptian Mau": ["mısır mau", "mau", "египетская мау", "埃及猫"],
        "Korat": ["корат", "呵叻"],
        "Ocicat": ["оцикет", "欧西"],
    },
    "dog": {
        "Mixed Breed Dog": ["mixed", "mix", "mutt", "mongrel", "crossbreed", "melez", "melez köpek", "kırma",
                            "karışık", "дворняжка", "дворняга", "метис", "беспородная", "беспородная собака",
                            "混血", "混种", "串串", "中华田园犬", "田园犬", "土狗"],
        "Street Dog / Stray": ["stray", "street dog", "rescue", "sokak köpeği", "sokak", "barınak", "barınaktan",
                               "bilinmiyor", "bilmiyorum", "уличная", "уличная собака", "бездомная", "приют",
                               "не знаю", "流浪狗", "流浪犬", "不知道"],
        "Dalmatian": ["dalmatian", "dalmaçyalı", "dalmaçya", "далматин", "далматинец", "斑点狗", "大麦町"],
        "Kangal (Anatolian Shepherd)": ["kangal", "anatolian shepherd", "anadolu çoban köpeği", "çoban köpeği",
                                        "sivas kangalı", "кангал", "анатолийская овчарка", "坎高", "坎高犬"],
        "Maltese": ["maltese", "maltız", "malta", "мальтезе", "мальтийская болонка", "болонка", "马尔济斯"],
        "Cane Corso": ["corso", "кане корсо", "卡斯罗"],
        "Bichon Frise": ["bichon", "bişon", "бишон", "比熊"],
        "Toy / Miniature Poodle": ["toy poodle", "miniature poodle", "mini poodle", "toy kaniş", "teacup",
                                   "той пудель", "карликовый пудель", "泰迪", "泰迪犬", "迷你贵宾"],
        "Standard Poodle": ["poodle", "kaniş", "pudel", "пудель", "贵宾", "贵宾犬"],
        "Belgian Malinois": ["malinois", "belgian shepherd", "malinua", "малинуа", "бельгийская овчарка", "马犬"],
        "Shetland Sheepdog": ["sheltie", "шелти", "喜乐蒂"],
        "Vizsla": ["macar", "выжла", "维兹拉"],
        "Samoyed": ["samoyet", "самоед", "萨摩耶"],
        "Basset Hound": ["basset", "бассет", "巴吉度"],
        "Newfoundland": ["newfie", "ньюф", "纽芬兰"],
        "Papillon": ["папийон", "蝴蝶犬"],
        "Weimaraner": ["веймаранер", "魏玛"],
        "Golden Retriever": ["golden", "голден", "金毛"],
        "Labrador Retriever": ["lab", "labrador", "лабрадор", "拉布拉多"],
        "German Shepherd": ["alman kurdu", "kurt köpeği", "gsd", "овчарка", "德牧"],
        "Siberian Husky": ["husky", "haski", "хаски", "哈士奇", "二哈"],
        "Yorkshire Terrier": ["yorkie", "york", "йорк", "约克夏"],
        "French Bulldog": ["frenchie", "француз", "法斗"],
        "Bulldog (English)": ["bulldog", "english bulldog", "英斗"],
        "Pomeranian": ["pomeranya", "шпиц", "博美"],
        "Chihuahua": ["şivava", "吉娃娃"],
        "Dachshund": ["sosis", "sosis köpek", "teckel", "такса", "腊肠"],
        "Pug": ["mops", "巴哥"],
        "Corgi (Pembroke Welsh)": ["corgi", "корги", "柯基"],
        "Akita": ["акита", "秋田"],
        "Shiba Inu": ["shiba", "сиба", "柴犬"],
        "Doberman Pinscher": ["doberman", "доберман", "杜宾"],
        "Rottweiler": ["rotveyler", "ротвейлер", "罗威纳"],
        "Border Collie": ["border", "бордер", "边牧"],
        "Jack Russell Terrier": ["jack russell", "джек рассел", "杰克罗素"],
        "Cocker Spaniel": ["cocker", "кокер", "可卡"],
        "Shih Tzu": ["shihtzu", "ши тцу", "西施"],
        "Cavalier King Charles Spaniel": ["cavalier", "кавалер", "骑士查理"],
        "Miniature Schnauzer": ["schnauzer", "şnavzer", "шнауцер", "雪纳瑞"],
        "Great Dane": ["danua", "дог", "大丹"],
        "Saint Bernard": ["bernard", "сенбернар", "圣伯纳"],
        "Bernese Mountain Dog": ["berner", "зенненхунд", "伯恩山"],
        "Alaskan Malamute": ["malamut", "маламут", "阿拉斯加"],
        "Australian Shepherd": ["aussie", "аусси", "澳牧"],
    },
}

MIXED_BREED = {"cat": "Mixed Breed", "dog": "Mixed Breed Dog"}
_LANG_IX = {"tr": 0, "ru": 1, "zh": 2}


def breed_name(lang: str, pet_type: str, breed_id: str) -> str:
    """Display name of a breed in `lang` (the English id for 'en' or unknown ids)."""
    i = _LANG_IX.get(lang or "en")
    if i is None:
        return breed_id
    row = BREED_NAMES.get(_pet_type(pet_type), {}).get(breed_id)
    return row[i] if row else breed_id


# ─── New reading texts (all four languages side by side) ───────────
PET["en"] = {
    "cat": {"Pet": "Your cat", "pet": "your cat", "Pet_gen": "Your cat's", "pet_gen": "your cat's",
            "bare": "cat", "plural": "cats", "type_name": "cat"},
    "dog": {"Pet": "Your dog", "pet": "your dog", "Pet_gen": "Your dog's", "pet_gen": "your dog's",
            "bare": "dog", "plural": "dogs", "type_name": "dog"},
}
ELEMENT_GEN_RU.update({})

CN_ANIMAL = {
    "tr": {"Rat": "Fare", "Ox": "Öküz", "Tiger": "Kaplan", "Rabbit": "Tavşan", "Dragon": "Ejderha", "Snake": "Yılan",
           "Horse": "At", "Goat": "Keçi", "Monkey": "Maymun", "Rooster": "Horoz", "Dog": "Köpek", "Pig": "Domuz"},
    "ru": {"Rat": "Крыса", "Ox": "Бык", "Tiger": "Тигр", "Rabbit": "Кролик", "Dragon": "Дракон", "Snake": "Змея",
           "Horse": "Лошадь", "Goat": "Коза", "Monkey": "Обезьяна", "Rooster": "Петух", "Dog": "Собака", "Pig": "Свинья"},
    "zh": {"Rat": "鼠", "Ox": "牛", "Tiger": "虎", "Rabbit": "兔", "Dragon": "龙", "Snake": "蛇",
           "Horse": "马", "Goat": "羊", "Monkey": "猴", "Rooster": "鸡", "Dog": "狗", "Pig": "猪"},
}
CN_ELEMENT = {
    "tr": {"Metal": "Metal", "Water": "Su", "Wood": "Ağaç", "Fire": "Ateş", "Earth": "Toprak"},
    "ru": {"Metal": "Металл", "Water": "Вода", "Wood": "Дерево", "Fire": "Огонь", "Earth": "Земля"},
    "zh": {"Metal": "金", "Water": "水", "Wood": "木", "Fire": "火", "Earth": "土"},
}
MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"],
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
           "Kasım", "Aralık"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
           "ноября", "декабря"],
}
SEASONS = {
    "en": {"spring": "spring", "summer": "summer", "autumn": "autumn", "winter": "winter"},
    "tr": {"spring": "ilkbahar", "summer": "yaz", "autumn": "sonbahar", "winter": "kış"},
    "ru": {"spring": "весна", "summer": "лето", "autumn": "осень", "winter": "зима"},
    "zh": {"spring": "春季", "summer": "夏季", "autumn": "秋季", "winter": "冬季"},
}


def animal_name(lang: str, a: str) -> str:
    return CN_ANIMAL.get(lang, {}).get(a, a)


def date_text(lang: str, d) -> str:
    """12 April 2023 · 12 Nisan 2023 · 12 апреля 2023 · 2023年4月12日."""
    if lang == "zh":
        return f"{d.year}年{d.month}月{d.day}日"
    return f"{d.day} {MONTHS.get(lang, MONTHS['en'])[d.month - 1]} {d.year}"


def season_name(lang: str, s: str) -> str:
    return SEASONS.get(lang, SEASONS["en"]).get(s, s)


def sign_list(lang: str, signs: List[str]) -> str:
    return join_list(lang, [sign_name(lang, s) for s in signs])


def element_list(lang: str, els: List[str]) -> str:
    seen = []
    for e in els:
        if e not in seen:
            seen.append(e)
    return join_list(lang, [element_name(lang, e) for e in seen])


TXT: Dict[str, Dict[str, str]] = {
    # Sun-element pair (only when the pet's Sun sign is certain); key = owner element | pet element
    "sun_pair_Fire|Fire": {
        "en": "Two Fire Suns: you both like to start things. Keep games short and bright, and end each one with a calm minute together.",
        "tr": "İki Ateş Güneşi: ikiniz de bir şeyleri başlatmayı seviyorsunuz. Oyunları kısa ve parlak tutun, her birini birlikte sakin bir dakikayla bitirin.",
        "ru": "Два огненных Солнца: вы оба любите начинать. Пусть игры будут короткими и яркими, а каждая заканчивается спокойной минутой вместе.",
        "zh": "两个火象太阳：你们都爱开个头。游戏短一点、热烈一点，每次结束时一起安静一分钟。"},
    "sun_pair_Fire|Earth": {
        "en": "Your Fire Sun likes to start things; {pet_gen} Earth Sun likes things to stay the same. The bridge: new games in familiar places.",
        "tr": "Senin Ateş Güneşin başlatmayı sever, {pet_gen} Toprak Güneşi her şeyin aynı kalmasını. Köprü: tanıdık yerlerde yeni oyunlar.",
        "ru": "Твоё огненное Солнце любит начинать, а земное Солнце {pet_gen} — чтобы всё оставалось как есть. Мостик: новые игры в знакомых местах.",
        "zh": "你的火象太阳喜欢开新局，{pet}的土象太阳喜欢一切照旧。小桥：在熟悉的地方玩新游戏。"},
    "sun_pair_Fire|Air": {
        "en": "Your Fire Sun brings the spark and {pet_gen} Air Sun brings the curiosity. The bridge: games with a twist, a new rule each time.",
        "tr": "Kıvılcımı senin Ateş Güneşin, merakı {pet_gen} Hava Güneşi getiriyor. Köprü: her seferinde yeni bir kuralı olan oyunlar.",
        "ru": "Искру приносит твоё огненное Солнце, любопытство — воздушное Солнце {pet_gen}. Мостик: игры с сюрпризом, каждый раз с новым правилом.",
        "zh": "你的火象太阳带来火花，{pet}的风象太阳带来好奇。小桥：每次加一条新规则的游戏。"},
    "sun_pair_Fire|Water": {
        "en": "Your Fire Sun starts things; {pet_gen} Water Sun senses them first. Let new games begin softly: one slow toss, then the chase.",
        "tr": "Senin Ateş Güneşin başlatır, {pet_gen} Su Güneşi önce hisseder. Yeni oyunları yumuşak başlat: önce yavaş bir atış, sonra kovalamaca.",
        "ru": "Твоё огненное Солнце начинает, а водное Солнце {pet_gen} сначала прислушивается. Пусть новые игры начинаются мягко: сперва медленный бросок, потом погоня.",
        "zh": "你的火象太阳负责开头，{pet}的水象太阳先去感受。新游戏慢慢开始：先轻轻抛一下，再开始追逐。"},
    "sun_pair_Earth|Fire": {
        "en": "Your Earth Sun keeps the rhythm; {pet_gen} Fire Sun wants the burst. The bridge: short, lively games at the same time every day.",
        "tr": "Senin Toprak Güneşin ritmi tutar, {pet_gen} Ateş Güneşi patlamayı ister. Köprü: her gün aynı saatte kısa ve canlı oyunlar.",
        "ru": "Твоё земное Солнце держит ритм, огненное Солнце {pet_gen} хочет вспышки. Мостик: короткие живые игры каждый день в одно и то же время.",
        "zh": "你的土象太阳守着节奏，{pet}的火象太阳想要爆发。小桥：每天同一时间来一段短而热闹的游戏。"},
    "sun_pair_Earth|Earth": {
        "en": "Two Earth Suns: you both trust routine and comfort. Keep it, and add one small new thing a week so it stays fresh.",
        "tr": "İki Toprak Güneşi: ikiniz de rutine ve konfora güveniyorsunuz. Bunu koruyun ve taze kalsın diye her hafta küçük, yeni bir şey ekleyin.",
        "ru": "Два земных Солнца: вы оба доверяете распорядку и уюту. Берегите это и добавляйте раз в неделю что-то маленькое новое, чтобы не застаивалось.",
        "zh": "两个土象太阳：你们都信赖规律与舒适。守住它，每周再加一点小新意，让它保持新鲜。"},
    "sun_pair_Earth|Air": {
        "en": "Your Earth Sun likes the steady path; {pet_gen} Air Sun likes to see what's new. The bridge: the usual routine with one new thing to look at.",
        "tr": "Senin Toprak Güneşin sağlam yolu sever, {pet_gen} Hava Güneşi yeniyi görmeyi. Köprü: her zamanki rutin, içinde bakılacak yeni bir şeyle.",
        "ru": "Твоё земное Солнце любит проверенный путь, воздушное Солнце {pet_gen} — посмотреть, что нового. Мостик: привычный распорядок и одна новая вещь, на которую можно взглянуть.",
        "zh": "你的土象太阳喜欢走稳的路，{pet}的风象太阳想看看有什么新鲜的。小桥：照常的作息里放一样新东西让它看。"},
    "sun_pair_Earth|Water": {
        "en": "Your Earth Sun gives steady ground; {pet_gen} Water Sun looks for closeness. The bridge: a quiet, regular moment side by side.",
        "tr": "Senin Toprak Güneşin sağlam bir zemin verir, {pet_gen} Su Güneşi yakınlık arar. Köprü: yan yana, sessiz ve düzenli bir an.",
        "ru": "Твоё земное Солнце даёт твёрдую почву, водное Солнце {pet_gen} ищет близости. Мостик: тихая регулярная минута бок о бок.",
        "zh": "你的土象太阳给出稳稳的地面，{pet}的水象太阳寻找亲近。小桥：一个安静、固定的并肩时刻。"},
    "sun_pair_Air|Fire": {
        "en": "Your Air Sun loves ideas; {pet_gen} Fire Sun loves action. The bridge: invent a game together, then let them run with it.",
        "tr": "Senin Hava Güneşin fikirleri sever, {pet_gen} Ateş Güneşi hareketi. Köprü: birlikte bir oyun icat et, sonra bırak o koşsun.",
        "ru": "Твоё воздушное Солнце любит идеи, огненное Солнце {pet_gen} — действие. Мостик: придумай игру вместе, а дальше пусть питомец её разгонит.",
        "zh": "你的风象太阳爱点子，{pet}的火象太阳爱行动。小桥：一起发明一个游戏，然后让它尽情跑起来。"},
    "sun_pair_Air|Earth": {
        "en": "Your Air Sun likes variety; {pet_gen} Earth Sun likes things in their place. The bridge: change one small thing at a time.",
        "tr": "Senin Hava Güneşin çeşitliliği sever, {pet_gen} Toprak Güneşi her şeyin yerinde durmasını. Köprü: her seferinde yalnızca küçük bir şeyi değiştir.",
        "ru": "Твоё воздушное Солнце любит разнообразие, земное Солнце {pet_gen} — чтобы всё было на своих местах. Мостик: меняй за раз только одну мелочь.",
        "zh": "你的风象太阳喜欢变化，{pet}的土象太阳喜欢东西各归其位。小桥：一次只改变一件小事。"},
    "sun_pair_Air|Air": {
        "en": "Two Air Suns: curious, chatty, always watching something. Talk while you play; an answer often comes back in its own way.",
        "tr": "İki Hava Güneşi: meraklı, konuşkan, hep bir şeyleri izleyen. Oynarken konuş; cevap çoğu zaman kendine özgü bir biçimde gelir.",
        "ru": "Два воздушных Солнца: любопытство, разговорчивость, вечное наблюдение. Разговаривай во время игры — ответ часто приходит по-своему.",
        "zh": "两个风象太阳：好奇、爱交流，总在看着什么。边玩边说话，回应常常会以它自己的方式回来。"},
    "sun_pair_Air|Water": {
        "en": "Your Air Sun thinks it through; {pet_gen} Water Sun picks up the mood. The bridge: a soft voice and slow movements when the house gets busy.",
        "tr": "Senin Hava Güneşin düşünüp tartar, {pet_gen} Su Güneşi ortamın havasını yakalar. Köprü: ev kalabalıklaştığında yumuşak bir ses ve yavaş hareketler.",
        "ru": "Твоё воздушное Солнце всё обдумывает, водное Солнце {pet_gen} улавливает настроение. Мостик: мягкий голос и неторопливые движения, когда в доме суета.",
        "zh": "你的风象太阳先想清楚，{pet}的水象太阳先感受到气氛。小桥：家里热闹时，声音放轻、动作放慢。"},
    "sun_pair_Water|Fire": {
        "en": "Your Water Sun likes closeness; {pet_gen} Fire Sun likes the chase. The bridge: a burst of play first, then the quiet cuddle.",
        "tr": "Senin Su Güneşin yakınlığı sever, {pet_gen} Ateş Güneşi kovalamacayı. Köprü: önce kısa bir oyun patlaması, sonra sessiz bir sarılma.",
        "ru": "Твоё водное Солнце любит близость, огненное Солнце {pet_gen} — погоню. Мостик: сначала всплеск игры, потом тихие объятия.",
        "zh": "你的水象太阳喜欢亲近，{pet}的火象太阳喜欢追逐。小桥：先痛快玩一阵，再安静地抱一抱。"},
    "sun_pair_Water|Earth": {
        "en": "Your Water Sun brings closeness and {pet_gen} Earth Sun brings steadiness. The bridge: the same cosy spot, at the same time each evening.",
        "tr": "Yakınlığı senin Su Güneşin, istikrarı {pet_gen} Toprak Güneşi getiriyor. Köprü: her akşam aynı saatte, aynı sıcak köşe.",
        "ru": "Близость приносит твоё водное Солнце, устойчивость — земное Солнце {pet_gen}. Мостик: одно и то же уютное место в одно и то же время каждый вечер.",
        "zh": "你的水象太阳带来亲近，{pet}的土象太阳带来安稳。小桥：每晚同一时间、同一个温暖的角落。"},
    "sun_pair_Water|Air": {
        "en": "Your Water Sun feels its way; {pet_gen} Air Sun watches and wonders. The bridge: give them something to look at while you stay close.",
        "tr": "Senin Su Güneşin hissederek ilerler, {pet_gen} Hava Güneşi izler ve merak eder. Köprü: sen yakında kalırken ona bakacak bir şey ver.",
        "ru": "Твоё водное Солнце идёт на ощупь, воздушное Солнце {pet_gen} наблюдает и удивляется. Мостик: оставайся рядом и дай питомцу, на что посмотреть.",
        "zh": "你的水象太阳凭感觉走，{pet}的风象太阳一边看一边好奇。小桥：你待在旁边，给它一样可以看的东西。"},
    "sun_pair_Water|Water": {
        "en": "Two Water Suns: quiet closeness comes easily. Keep some playtime in the day too, so the calm has a counterpart.",
        "tr": "İki Su Güneşi: sessiz yakınlık kolayca geliyor. Güne biraz oyun da koyun ki sakinliğin bir karşılığı olsun.",
        "ru": "Два водных Солнца: тихая близость даётся легко. Оставьте в дне и время для игры, чтобы у спокойствия был противовес.",
        "zh": "两个水象太阳：安静的亲近来得很自然。每天也留一点玩耍时间，让平静有个对照。"},
    "sun_el_several": {
        "en": "{Pet_gen} Sun could be in {signs}, so no single element is named: the Sun part of the index averages {elements}.",
        "tr": "{Pet_gen} Güneşi şu burçlardan birinde olabilir: {signs}. Bu yüzden tek bir element söylenmiyor; endeksin Güneş kısmı {elements} ortalamasını alıyor.",
        "ru": "Солнце {pet_gen} может быть в одном из знаков: {signs}, поэтому одна стихия не называется: солнечная часть индекса усредняет {elements}.",
        "zh": "{pet}的太阳可能在{signs}之一，所以不指定单一元素：指数里的太阳部分取{elements}的平均。"},
    "sun_el_unknown": {
        "en": "Without a birth month the Sun sign stays unknown, so the breed's temperament speaks for itself here.",
        "tr": "Doğum ayı olmadan Güneş burcu bilinmiyor; burada ırk mizacı kendi adına konuşuyor.",
        "ru": "Без месяца рождения солнечный знак неизвестен, поэтому здесь говорит сам темперамент породы.",
        "zh": "没有出生月份，太阳星座就无从得知，这里由品种性情自己说话。"},
    "temperament": {
        "en": "Breed temperament: {el}. It is read from the breed's ratings (energy, play, sociability, independence, affection), not from the stars, and describes the breed's everyday style. {Pet} will show you how much of it fits.",
        "tr": "Irk mizacı: {el}. Yıldızlardan değil, ırkın puanlarından (enerji, oyun, sosyallik, bağımsızlık, sevgi) okunur ve ırkın gündelik tarzını anlatır. Bunun ne kadarının tuttuğunu {pet} sana gösterecek.",
        "ru": "Темперамент породы: {el}. Он читается по оценкам породы (энергия, игривость, общительность, независимость, ласковость), а не по звёздам, и описывает её повседневный стиль. Насколько он подходит, покажет {pet}.",
        "zh": "品种性情：{el}。它来自品种的评分（精力、玩心、社交、独立、亲人程度），而不是星象，描述的是这个品种的日常风格。有多少符合，{pet}会告诉你。"},
    # Breed part of the index ("lifestyle" component): told from the breed's
    # energy rating only, never from the owner's Sun sign.
    "life_calm": {
        "en": "Breed temperament: a calm breed. Quiet company and unhurried games suit it.",
        "tr": "Irk mizacı: sakin bir ırk. Sessiz birliktelik ve acelesiz oyunlar ona göre.",
        "ru": "Темперамент породы: спокойная порода. Ей подходят тихое общество и неспешные игры.",
        "zh": "品种性情：安静型品种。安静的陪伴和不慌不忙的游戏很适合它。"},
    "life_balanced": {
        "en": "Breed temperament: an even-paced breed. It enjoys both play and rest.",
        "tr": "Irk mizacı: dengeli tempolu bir ırk. Hem oyunu hem dinlenmeyi sever.",
        "ru": "Темперамент породы: порода ровного темпа. Она любит и игры, и отдых.",
        "zh": "品种性情：节奏均衡的品种。玩耍和休息它都喜欢。"},
    "life_active": {
        "en": "Breed temperament: a lively breed. A regular daily slot for movement suits it.",
        "tr": "Irk mizacı: hareketli bir ırk. Her gün düzenli bir hareket zamanı ona göre.",
        "ru": "Темперамент породы: подвижная порода. Ей подходит регулярное время для движения каждый день.",
        "zh": "品种性情：活跃型品种。每天固定一段活动时间很适合它。"},
    # pet aspect nature labels (aspects are not scored)
    "nature_blend": {"en": "Blend", "tr": "Kaynaşma", "ru": "Слияние", "zh": "交融"},
    "nature_flow": {"en": "Flow", "tr": "Akış", "ru": "Поток", "zh": "顺流"},
    "nature_growth": {"en": "Growth point", "tr": "Gelişim noktası", "ru": "Точка роста", "zh": "成长点"},
    "rel_natural": {
        "en": "Your Sun sign, {sign}, is one of the signs this breed's temperament fits most easily. One part of the picture; the index above weighs everything we know.",
        "tr": "Güneş burcun {sign}, bu ırkın mizacına en kolay uyan burçlardan biri. Resmin bir parçası; yukarıdaki endeks bildiğimiz her şeyi tartıyor.",
        "ru": "Твой солнечный знак — {sign}, один из тех, с которыми темперамент этой породы сходится легче всего. Это часть картины; индекс выше учитывает всё, что известно.",
        "zh": "你的太阳星座{sign}，是这个品种性情最容易合拍的星座之一。这只是一部分；上面的指数综合了我们知道的一切。"},
    "rel_growth": {
        "en": "Your Sun sign, {sign}, and this breed's temperament move to different rhythms, so this is the part with the most to teach you both. One part of the picture, not the whole. The bridge: begin every game slowly and let the pace build.",
        "tr": "Güneş burcun {sign} ile bu ırkın mizacı farklı ritimlerde akıyor; bu yüzden ikinize en çok şey öğretecek kısım burası. Resmin bir parçası, tamamı değil. Köprü: her oyuna yavaş başla, tempo kendiliğinden artsın.",
        "ru": "Твой солнечный знак — {sign}, и у него с темпераментом этой породы разные ритмы, поэтому именно эта часть больше всего научит вас обоих. Это часть картины, а не вся она. Мостик: начинай каждую игру медленно и дай темпу нарасти.",
        "zh": "你的太阳星座{sign}和这个品种的性情节奏不同，所以这正是最能让你们互相学习的部分。这只是一部分，不是全部。小桥：每个游戏都慢慢开始，让节奏自己加快。"},
    "rel_balanced": {
        "en": "Your Sun sign, {sign}, sits in the middle of this breed's range: no strong pull either way. The index above weighs everything we know.",
        "tr": "Güneş burcun {sign}, bu ırkın yelpazesinin ortasında: iki yöne de güçlü bir çekim yok. Yukarıdaki endeks bildiğimiz her şeyi tartıyor.",
        "ru": "Твой солнечный знак — {sign}, он в середине диапазона этой породы: сильного притяжения ни в одну сторону нет. Индекс выше учитывает всё, что известно.",
        "zh": "你的太阳星座{sign}处在这个品种范围的中间：没有明显偏向哪一边。上面的指数综合了我们知道的一切。"},
    # certainty notes
    "cert_month": {
        "en": "Only the birth month is known, so the reading uses what a month can support.",
        "tr": "Yalnızca doğum ayı biliniyor; bu yüzden yorum, bir ayın destekleyebileceği bilgileri kullanır.",
        "ru": "Известен только месяц рождения, поэтому чтение опирается лишь на то, что можно знать по месяцу.",
        "zh": "只知道出生月份，所以解读只使用一个月份能支持的信息。"},
    "cert_season": {
        "en": "Only the birth season is known ({season} {year}), so we use the Sun signs that season covers and leave the Moon out.",
        "tr": "Yalnızca doğum mevsimi biliniyor ({year} {season}); bu yüzden o mevsimin kapsadığı Güneş burçlarını kullanıyor, Ay'ı dışarıda bırakıyoruz.",
        "ru": "Известен только сезон рождения ({season} {year}), поэтому мы берём солнечные знаки этого сезона и не учитываем Луну.",
        "zh": "只知道出生季节（{year}年{season}），所以我们使用该季节涵盖的太阳星座，不计入月亮。"},
    "cert_year": {
        "en": "Only the birth year is known: there is no Sun or Moon sign, only the Chinese year animal.",
        "tr": "Yalnızca doğum yılı biliniyor: Güneş ya da Ay burcu yok, yalnızca Çin burcu hayvanı var.",
        "ru": "Известен только год рождения: солнечного и лунного знака нет, есть лишь животное китайского года.",
        "zh": "只知道出生年份：没有太阳或月亮星座，只有生肖。"},
    "cert_unknown": {
        "en": "The birth date is unknown, so the reading uses breed temperament only.",
        "tr": "Doğum tarihi bilinmiyor; bu yüzden yorum yalnızca ırk mizacını kullanır.",
        "ru": "Дата рождения неизвестна, поэтому чтение опирается только на темперамент породы.",
        "zh": "出生日期不详，所以解读只使用品种性情。"},
    "cert_breed_only": {
        "en": "Breed and lifestyle only: with no birth data the harmony index stays close to the middle of the scale.",
        "tr": "Yalnızca ırk ve yaşam tarzı: doğum bilgisi olmadan uyum endeksi ölçeğin ortasına yakın kalır.",
        "ru": "Только порода и образ жизни: без данных о рождении индекс гармонии остаётся ближе к середине шкалы.",
        "zh": "仅依据品种与生活方式：没有出生信息时，和谐指数会停留在量表中间附近。"},
    "cert_partial_core": {
        "en": "Some birth data is missing, so the harmony index is pulled toward the middle of the scale in proportion.",
        "tr": "Doğum bilgisinin bir kısmı eksik; bu yüzden uyum endeksi eksik payı oranında ölçeğin ortasına doğru çekilir.",
        "ru": "Часть данных о рождении неизвестна, поэтому индекс гармонии соразмерно смещён к середине шкалы.",
        "zh": "部分出生信息缺失，所以和谐指数会按比例向量表中间收拢。"},
    "cert_add_gotcha": {
        "en": "Tip: add the day {pet} came home to get a gotcha-day celebration chart.",
        "tr": "İpucu: {pet_gen} eve geldiği günü eklersen bir eve geliş günü kutlama haritası alırsın.",
        "ru": "Совет: добавь день, когда {pet} появилась дома, — и получишь праздничную карту этого дня.",
        "zh": "小提示：添加{pet}到家的那一天，就能得到一张到家纪念日庆祝星盘。"},
    "cert_owner_no_time": {
        "en": "Your birth time isn't known, so your Ascendant and houses are left out.",
        "tr": "Doğum saatin bilinmiyor; bu yüzden yükselen burcun ve evlerin hesaba katılmıyor.",
        "ru": "Твоё время рождения неизвестно, поэтому асцендент и дома не учитываются.",
        "zh": "你的出生时间不详，所以不计入你的上升星座和宫位。"},
    "cert_owner_moon": {
        "en": "Your Moon sign isn't certain from the birth data, so the Moon part is left out.",
        "tr": "Doğum bilgilerinden Ay burcun kesin değil; bu yüzden Ay kısmı hesaba katılmıyor.",
        "ru": "По данным рождения твой лунный знак не определён точно, поэтому лунная часть не учитывается.",
        "zh": "根据出生信息无法确定你的月亮星座，所以不计入月亮部分。"},
    "cert_sun_several": {
        "en": "Possible Sun signs: {signs}. We average them and never name one element as {pet_gen}.",
        "tr": "Olası Güneş burçları: {signs}. Bunların ortalamasını alıyor, hiçbir elementi {pet_gen} elementi diye söylemiyoruz.",
        "ru": "Возможные солнечные знаки: {signs}. Мы усредняем их и не называем ни одну стихию стихией {pet_gen}.",
        "zh": "可能的太阳星座：{signs}。我们取它们的平均，不会把某一个元素说成{pet}的元素。"},
    "cert_moon_unknown": {
        "en": "The Moon changes sign every two to three days, so without an exact birth day it is left out.",
        "tr": "Ay iki üç günde bir burç değiştirir; kesin doğum günü olmadan Ay hesaba katılmaz.",
        "ru": "Луна меняет знак каждые два-три дня, поэтому без точного дня рождения она не учитывается.",
        "zh": "月亮每两三天换一个星座，所以没有确切的出生日期时不计入月亮。"},
    "cert_moon_changed": {
        "en": "The Moon changed sign on the birth day, so it is left out.",
        "tr": "Ay doğum gününde burç değiştirdi; bu yüzden hesaba katılmıyor.",
        "ru": "В день рождения Луна сменила знак, поэтому она не учитывается.",
        "zh": "出生当天月亮换了星座，所以不计入月亮。"},
    "cert_chinese_two": {
        "en": "Born close to Lunar New Year: the year animal could be {animals}, so both are averaged.",
        "tr": "Ay Yeni Yılı'na yakın doğmuş: yıl hayvanı {animals} olabilir; ikisinin ortalaması alınıyor.",
        "ru": "Рождение близко к Лунному Новому году: животным года может быть {animals}, поэтому учитываются оба.",
        "zh": "出生时间接近农历新年：生肖可能是{animals}，所以两者取平均。"},
    "cert_no_year": {
        "en": "The birth year is unknown, so there is no Chinese year animal.",
        "tr": "Doğum yılı bilinmiyor; bu yüzden Çin burcu hayvanı yok.",
        "ru": "Год рождения неизвестен, поэтому животного китайского года нет.",
        "zh": "出生年份不详，所以没有生肖。"},
    "cert_no_time": {
        "en": "A pet's birth time is never assumed, so there is no Ascendant and there are no houses.",
        "tr": "Evcil dostların doğum saati asla varsayılmaz; bu yüzden yükselen burç ve evler yok.",
        "ru": "Время рождения питомца мы никогда не придумываем, поэтому асцендента и домов нет.",
        "zh": "我们从不假设宠物的出生时间，所以没有上升星座，也没有宫位。"},
    # gotcha day
    "gd_title": {"en": "Gotcha-day chart", "tr": "Eve geliş günü haritası",
                 "ru": "Карта дня, когда питомец появился дома", "zh": "到家纪念日星盘"},
    "gd_text": {
        "en": "{date}: the Sun was in {sign}, and {pet} came home. {line}",
        "tr": "{date}: Güneş {sign_in}ydı ve {pet} eve geldi. {line}",
        "ru": "{date}: Солнце стояло {sign_in}, и {pet} появилась дома. {line}",
        "zh": "{date}，太阳在{sign}，{pet}来到了你家。{line}"},
    "gd_note": {
        "en": "This is a celebration chart for the day you became family, not a birth chart: it doesn't change the harmony index.",
        "tr": "Bu, aile olduğunuz günün kutlama haritasıdır, doğum haritası değildir: uyum endeksini değiştirmez.",
        "ru": "Это праздничная карта дня, когда вы стали семьёй, а не карта рождения: на индекс гармонии она не влияет.",
        "zh": "这是你们成为家人那一天的庆祝星盘，不是出生星盘：它不会改变和谐指数。"},
    # quick check tip (positive wording for the 'growth' owner signs)
    "tip_growth": {
        "en": "{sign} and the {breed}'s temperament move to different rhythms. The bridge: start every game slowly.",
        "tr": "{sign} burcu ile {breed} mizacı farklı ritimlerde akıyor. Köprü: her oyuna yavaş başla.",
        "ru": "У знака {sign} и темперамента породы «{breed}» разные ритмы. Мостик: начинай каждую игру медленно.",
        "zh": "{sign}和{breed}的性情节奏不同。小桥：每个游戏都慢慢开始。"},
    "tip_compat": {
        "en": "{sign} and the {breed}: one of the breed's best-matched signs.",
        "tr": "{sign} burcu ve {breed}: bu ırkın en iyi eşleştiği burçlardan biri.",
        "ru": "Знак {sign} и порода «{breed}»: один из знаков, с которыми эта порода сходится лучше всего.",
        "zh": "{sign}和{breed}：这个品种最合拍的星座之一。"},
    # errors
    "err_precision": {
        "en": "birth_date_precision must be one of: exact, month, season, year, unknown.",
        "tr": "birth_date_precision şunlardan biri olmalı: exact, month, season, year, unknown.",
        "ru": "birth_date_precision должно быть одним из: exact, month, season, year, unknown.",
        "zh": "birth_date_precision 必须是以下之一：exact、month、season、year、unknown。"},
    "err_need": {
        "en": "For this birth-date precision, please add the {what}.",
        "tr": "Bu doğum tarihi kesinliği için lütfen şunu da ekle: {what}.",
        "ru": "Для такой точности даты рождения добавь, пожалуйста: {what}.",
        "zh": "对于这种出生日期精度，请补充：{what}。"},
    "err_season": {
        "en": "Season must be spring, summer, autumn or winter.",
        "tr": "Mevsim spring, summer, autumn ya da winter olmalı.",
        "ru": "Сезон должен быть spring, summer, autumn или winter.",
        "zh": "季节必须是 spring、summer、autumn 或 winter。"},
    "err_date_format": {
        "en": "We couldn't read that date. Use YYYY-MM-DD (or YYYY-MM, or YYYY).",
        "tr": "Bu tarihi okuyamadık. YYYY-AA-GG (ya da YYYY-AA veya YYYY) biçimini kullan.",
        "ru": "Не удалось прочитать дату. Используй формат ГГГГ-ММ-ДД (или ГГГГ-ММ, или ГГГГ).",
        "zh": "无法识别该日期。请使用 YYYY-MM-DD（或 YYYY-MM、YYYY）格式。"},
    "err_adoption_future": {
        "en": "The gotcha day can't be in the future.",
        "tr": "Eve geliş günü gelecekte olamaz.",
        "ru": "День, когда питомец появился дома, не может быть в будущем.",
        "zh": "到家纪念日不能是未来的日期。"},
    "err_adoption_before": {
        "en": "The gotcha day can't be before the birth date.",
        "tr": "Eve geliş günü doğum tarihinden önce olamaz.",
        "ru": "День, когда питомец появился дома, не может быть раньше даты рождения.",
        "zh": "到家纪念日不能早于出生日期。"},
    "err_breed_suggest": {
        "en": "We don't know the breed “{breed}” yet. Did you mean: {suggestions}? If you're not sure, choose “{mixed}”.",
        "tr": "“{breed}” ırkını henüz tanımıyoruz. Bunlardan birini mi demek istedin: {suggestions}? Emin değilsen “{mixed}” seçeneğini seç.",
        "ru": "Породу «{breed}» мы пока не знаем. Может быть, ты имеешь в виду: {suggestions}? Если сомневаешься, выбери «{mixed}».",
        "zh": "我们还不认识“{breed}”这个品种。你是不是想找：{suggestions}？如果不确定，请选择“{mixed}”。"},
    "err_breed_mixed": {
        "en": "We don't know the breed “{breed}” yet. If you're not sure, choose “{mixed}”.",
        "tr": "“{breed}” ırkını henüz tanımıyoruz. Emin değilsen “{mixed}” seçeneğini seç.",
        "ru": "Породу «{breed}» мы пока не знаем. Если сомневаешься, выбери «{mixed}».",
        "zh": "我们还不认识“{breed}”这个品种。如果不确定，请选择“{mixed}”。"},
    "err_type": {
        "en": "Unknown pet type “{t}”. Choose cat or dog.",
        "tr": "Bilinmeyen hayvan türü: “{t}”. Kedi ya da köpek seç.",
        "ru": "Неизвестный вид питомца: «{t}». Выбери кошку или собаку.",
        "zh": "未知的宠物类型“{t}”。请选择猫或狗。"},
    "err_sign": {
        "en": "Unknown Sun sign “{sign}”.",
        "tr": "Bilinmeyen Güneş burcu: “{sign}”.",
        "ru": "Неизвестный солнечный знак: «{sign}».",
        "zh": "未知的太阳星座“{sign}”。"},
    "err_internal": {
        "en": "Something went wrong while preparing this reading. Please try again.",
        "tr": "Bu yorum hazırlanırken bir şeyler ters gitti. Lütfen tekrar dene.",
        "ru": "Что-то пошло не так при подготовке чтения. Попробуй ещё раз.",
        "zh": "准备解读时出了点问题，请再试一次。"},
}
NEED_WHAT = {
    "year": {"en": "birth year", "tr": "doğum yılı", "ru": "год рождения", "zh": "出生年份"},
    "month": {"en": "birth month", "tr": "doğum ayı", "ru": "месяц рождения", "zh": "出生月份"},
    "day": {"en": "birth day", "tr": "doğum günü", "ru": "день рождения", "zh": "出生日"},
    "season": {"en": "birth season (or a month in it)", "tr": "doğum mevsimi (ya da içindeki bir ay)",
               "ru": "сезон рождения (или месяц в нём)", "zh": "出生季节（或该季节中的某个月）"},
}

# One celebration idea per Sun sign of the gotcha day.
GOTCHA_LINE = {
    "Aries": {"en": "Celebrate with something new: a fresh game, a new route or a brand-new toy.",
              "tr": "Yeni bir şeyle kutla: yeni bir oyun, yeni bir rota ya da yepyeni bir oyuncak.",
              "ru": "Отпразднуй чем-то новым: новой игрой, новым маршрутом или совсем новой игрушкой.",
              "zh": "用新鲜事来庆祝：一个新游戏、一条新路线，或一件全新的玩具。"},
    "Taurus": {"en": "Celebrate slowly: a cosy blanket, a long brushing and an unhurried afternoon together.",
               "tr": "Yavaşça kutla: sıcacık bir battaniye, uzun bir tarama ve birlikte acelesiz bir öğleden sonra.",
               "ru": "Празднуй неспешно: уютный плед, долгое вычёсывание и спокойный день вместе.",
               "zh": "慢慢地庆祝：一条温暖的毯子、一次长长的梳毛和一个悠闲的下午。"},
    "Gemini": {"en": "Celebrate with chatter and games: teach a tiny new trick or play hide-and-seek.",
               "tr": "Sohbet ve oyunla kutla: minik yeni bir numara öğret ya da saklambaç oyna.",
               "ru": "Празднуй с разговорами и играми: разучите маленький новый трюк или поиграйте в прятки.",
               "zh": "用聊天和游戏来庆祝：教一个小小的新把戏，或者玩捉迷藏。"},
    "Cancer": {"en": "Celebrate at home: build a snug nest and spend a quiet evening close together.",
               "tr": "Evde kutla: sıcacık bir yuva hazırla ve sakin bir akşamı yan yana geçir.",
               "ru": "Празднуй дома: устрой уютное гнёздышко и проведи тихий вечер рядом.",
               "zh": "在家庆祝：搭一个温暖的小窝，安安静静地依偎一晚。"},
    "Leo": {"en": "Celebrate in style: a photo shoot, extra praise and a moment in the spotlight.",
            "tr": "Gösterişli kutla: bir fotoğraf çekimi, bolca övgü ve sahnenin tam ortasında bir an.",
            "ru": "Празднуй с размахом: фотосессия, побольше похвалы и минута в центре внимания.",
            "zh": "隆重地庆祝：拍一组照片，多多夸奖，让它当一回主角。"},
    "Virgo": {"en": "Celebrate with care: a gentle grooming session and a tidy, fresh resting spot.",
              "tr": "Özenle kutla: nazik bir bakım seansı ve tertemiz, ferah bir dinlenme köşesi.",
              "ru": "Празднуй с заботой: бережный уход и чистое, свежее место для отдыха.",
              "zh": "用心地庆祝：一次轻柔的梳理，再准备一个干净清爽的休息角。"},
    "Libra": {"en": "Celebrate together: invite a favourite person or animal friend for a calm visit.",
              "tr": "Birlikte kutla: sevdiği bir insanı ya da hayvan dostunu sakin bir ziyarete davet et.",
              "ru": "Празднуйте вместе: пригласи любимого человека или пушистого друга в спокойные гости.",
              "zh": "一起庆祝：邀请它喜欢的人或动物朋友来家里安静地做客。"},
    "Scorpio": {"en": "Celebrate with a little mystery: hide a favourite toy and let them track it down.",
                "tr": "Biraz gizemle kutla: sevdiği oyuncağı sakla ve izini sürmesine izin ver.",
                "ru": "Празднуй с загадкой: спрячь любимую игрушку и дай питомцу её отыскать.",
                "zh": "带点神秘感地庆祝：把它最爱的玩具藏起来，让它自己找出来。"},
    "Sagittarius": {"en": "Celebrate with an adventure: a new place to sniff, explore or look out from.",
                    "tr": "Bir maceraya çıkarak kutla: koklanacak, keşfedilecek ya da seyredilecek yeni bir yer.",
                    "ru": "Празднуй приключением: новое место, чтобы понюхать, исследовать или просто посмотреть вокруг.",
                    "zh": "来一场冒险来庆祝：去一个可以嗅闻、探索或眺望的新地方。"},
    "Capricorn": {"en": "Celebrate your routine: keep the day's rhythm and add one proud little achievement.",
                  "tr": "Rutininizi kutla: günün ritmini koru ve buna gurur verici küçük bir başarı ekle.",
                  "ru": "Отпразднуй ваш распорядок: сохрани ритм дня и добавь одно маленькое достижение.",
                  "zh": "庆祝你们的日常：保持当天的节奏，再加上一个值得骄傲的小成就。"},
    "Aquarius": {"en": "Celebrate your own way: invent a ritual that only the two of you share.",
                 "tr": "Kendi usulünüzce kutla: yalnızca ikinizin paylaştığı bir ritüel icat et.",
                 "ru": "Празднуйте по-своему: придумай ритуал, который есть только у вас двоих.",
                 "zh": "用你们自己的方式庆祝：创造一个只属于你们俩的小仪式。"},
    "Pisces": {"en": "Celebrate softly: calm music, slow strokes and a dreamy nap side by side.",
               "tr": "Yumuşacık kutla: sakin bir müzik, yavaş okşamalar ve yan yana rüya gibi bir şekerleme.",
               "ru": "Празднуй мягко: спокойная музыка, неторопливые поглаживания и сладкий сон бок о бок.",
               "zh": "温柔地庆祝：舒缓的音乐、慢慢的抚摸，再并排睡个香甜的午觉。"},
}


# Archetype (TEMPLATE_PROPOSALS §10): breed temperament element | pet Sun element.
# Always "a bit of a …"; the diagonal cell is used when the Sun is unknown.
ARCHETYPE = {
    "Fire|Fire": ({"en": "Bright Spark", "tr": "Parlak Kıvılcım", "ru": "Яркая искра", "zh": "小火花"},
        {"en": "first up, first out, first to the toy", "tr": "ilk kalkan, ilk çıkan, oyuncağa ilk koşan", "ru": "раньше всех на ногах, за дверью и у игрушки", "zh": "最早起、最先出门、最先扑向玩具"}),
    "Fire|Earth": ({"en": "Steady Flame", "tr": "Sakin Alev", "ru": "Ровное пламя", "zh": "稳稳的小火苗"},
        {"en": "big energy with a love of routine: the same walk, at full speed", "tr": "rutini seven büyük bir enerji: hep aynı yürüyüş, tam hızda", "ru": "много энергии и любовь к распорядку: та же прогулка, но на полной скорости", "zh": "精力十足又爱规律：同一条路线，全速前进"}),
    "Fire|Air": ({"en": "Social Sprinter", "tr": "Sosyal Koşucu", "ru": "Общительный спринтер", "zh": "社交小飞毛腿"},
        {"en": "off to every visitor and every new sound", "tr": "her misafire ve her yeni sese koşan", "ru": "навстречу каждому гостю и каждому новому звуку", "zh": "每个访客、每种新声音都要冲过去看看"}),
    "Fire|Water": ({"en": "Warm Heart", "tr": "Sıcak Yürek", "ru": "Тёплое сердце", "zh": "暖心宝"},
        {"en": "lively out there, cuddly at home", "tr": "dışarıda hareketli, evde sokulgan", "ru": "живость на улице и нежность дома", "zh": "在外活泼，在家黏人"}),
    "Earth|Fire": ({"en": "Brave Homebody", "tr": "Cesur Ev Kuşu", "ru": "Смелый домосед", "zh": "勇敢的宅宝"},
        {"en": "loves the sofa, yet first to the door when something happens", "tr": "koltuğu sever ama bir şey olunca kapıya ilk o koşar", "ru": "любовь к дивану, но к двери — первым, если что-то происходит", "zh": "爱沙发，可一有动静就第一个到门口"}),
    "Earth|Earth": ({"en": "Hearth Keeper", "tr": "Ocak Bekçisi", "ru": "Хранитель очага", "zh": "守家小卫士"},
        {"en": "knows exactly where everything belongs, and when", "tr": "her şeyin nereye ve ne zaman ait olduğunu bilen", "ru": "точное знание, где всему место и когда", "zh": "清楚每样东西该在哪儿、什么时候"}),
    "Earth|Air": ({"en": "Calm Observer", "tr": "Sakin Gözlemci", "ru": "Спокойный наблюдатель", "zh": "淡定观察家"},
        {"en": "watches the whole house from one comfortable spot", "tr": "tüm evi rahat bir köşeden izleyen", "ru": "весь дом под наблюдением из одного удобного места", "zh": "从一个舒服的位置看着整个家"}),
    "Earth|Water": ({"en": "Gentle Anchor", "tr": "Yumuşak Çapa", "ru": "Тихий якорь", "zh": "温柔的小锚"},
        {"en": "steady, close, and always somewhere near you", "tr": "istikrarlı, yakın ve hep yakınında bir yerde", "ru": "устойчивость, близость и всегда где-то рядом с тобой", "zh": "安稳、亲近，总在你附近"}),
    "Air|Fire": ({"en": "Bold Explorer", "tr": "Cesur Kâşif", "ru": "Смелый исследователь", "zh": "大胆探险家"},
        {"en": "every new room is an expedition", "tr": "her yeni oda bir keşif gezisi", "ru": "каждая новая комната — экспедиция", "zh": "每个新房间都是一次远征"}),
    "Air|Earth": ({"en": "Practical Genius", "tr": "Pratik Dahi", "ru": "Практичный гений", "zh": "实干小天才"},
        {"en": "works out how doors, boxes and routines work", "tr": "kapıların, kutuların ve rutinlerin nasıl işlediğini çözen", "ru": "разгадка того, как устроены двери, коробки и распорядок", "zh": "琢磨门、盒子和日常是怎么运作的"}),
    "Air|Air": ({"en": "Window Philosopher", "tr": "Pencere Filozofu", "ru": "Философ у окна", "zh": "窗边哲学家"},
        {"en": "checks every window at dusk and has opinions about birds", "tr": "akşamüstü her pencereyi kontrol eden ve kuşlar hakkında fikirleri olan", "ru": "обход всех окон в сумерках и особое мнение о птицах", "zh": "黄昏时巡视每扇窗，对鸟儿自有看法"}),
    "Air|Water": ({"en": "Quiet Listener", "tr": "Sessiz Dinleyici", "ru": "Тихий слушатель", "zh": "安静的倾听者"},
        {"en": "ears always turning, especially towards your voice", "tr": "kulakları hep dönen, özellikle senin sesine", "ru": "уши всегда в движении, особенно на твой голос", "zh": "耳朵总在转，尤其朝着你的声音"}),
    "Water|Fire": ({"en": "Brave Softie", "tr": "Cesur Pamuk Kalp", "ru": "Храбрый неженка", "zh": "勇敢的软萌宝"},
        {"en": "bold in play, soft the moment it's over", "tr": "oyunda cesur, oyun biter bitmez yumuşacık", "ru": "смелость в игре и мягкость, как только она закончилась", "zh": "玩的时候勇敢，一结束就软乎乎"}),
    "Water|Earth": ({"en": "Cosy Shadow", "tr": "Sıcak Gölge", "ru": "Уютная тень", "zh": "暖暖的小影子"},
        {"en": "follows you room to room and settles wherever you sit", "tr": "odadan odaya peşinden gelen ve sen nereye oturursan oraya yerleşen", "ru": "из комнаты в комнату следом за тобой и рядом там, где ты сядешь", "zh": "跟着你从一个房间到另一个房间，你坐哪儿它就在哪儿安顿"}),
    "Water|Air": ({"en": "Curious Dreamer", "tr": "Meraklı Hayalperest", "ru": "Любопытный мечтатель", "zh": "好奇的小梦想家"},
        {"en": "half watching the world, half somewhere in a daydream", "tr": "yarısı dünyayı izleyen, yarısı bir hayalin içinde", "ru": "наполовину наблюдение за миром, наполовину где-то в мечтах", "zh": "一半看着世界，一半在白日梦里"}),
    "Water|Water": ({"en": "Moon Child", "tr": "Ay Çocuğu", "ru": "Дитя Луны", "zh": "月亮宝宝"},
        {"en": "quiet, close, and happiest in a soft, dim corner", "tr": "sessiz, yakın ve en mutlu hâli yumuşak, loş bir köşede", "ru": "тишина, близость и самое счастливое место — мягкий полутёмный угол", "zh": "安静、亲近，在柔软昏暗的角落最开心"}),
}
ARCHETYPE_LINE = {"en": "A bit of a {name}: {image}.", "tr": "Biraz {name}: {image}.", "ru": "Немного «{name}»: {image}.", "zh": "有点像{name}：{image}。"}


def archetype(lang: str, temperament_el: str, sun_el=None):
    """{key, name, text} for the bond's archetype cell, or None."""
    if not temperament_el:
        return None
    key = f"{temperament_el}|{sun_el or temperament_el}"
    row = ARCHETYPE.get(key)
    if not row:
        return None
    l2 = lang if lang in ARCHETYPE_LINE else "en"
    name = row[0][l2]
    return {"key": key, "name": name, "sun_used": bool(sun_el),
            "text": ARCHETYPE_LINE[l2].format(name=name, image=row[1][l2])}


def say(lang: str, key: str, pet_type=None, element=None, **kw) -> str:
    """TXT[key][lang] (English fallback) with pet word forms and values filled in."""
    row = TXT[key]
    tpl = row.get(lang) or row["en"]
    l2 = lang if lang in PET else "en"
    ctx: Dict[str, str] = {}
    if pet_type is not None:
        ctx.update(PET[l2][_pet_type(pet_type)])
    if element is not None:
        ctx["el"] = element_name(l2, element)
        ctx["el_gen"] = ELEMENT_GEN_RU.get(element, element)
    ctx.update(kw)
    return tpl.format(**ctx)
