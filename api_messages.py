"""
User-facing API messages (`error` / `message` fields) in TR / RU / ZH.

Call sites keep the English text as the key, so English responses stay
byte-identical:

    msg("Invalid code")                                   → per request language
    msg("Please wait {wait}s before requesting another code.", wait=12)

Only display strings go through here; status codes, response keys and flags
(requires_resend, upgrade_required, code, …) never change. An English text
with no translation falls back to English.
"""

from typing import Dict, Optional

from i18n import current_lang

# English text for the two catch-all keys (every other English text is its own key).
_EN_FALLBACK = {
    "_generic": "Something went wrong while preparing this reading. Please try again.",
    "_invalid_input": "We couldn't read the details you entered. Please check the birth details and try again.",
    "_invalid_input_generic": "We couldn't read the details you entered. Please check them and try again.",
    "_invalid_input_place": "We couldn't read that place or date. Please pick the place again.",
}

MESSAGES: Dict[str, Dict[str, str]] = {
    "tr": {
        "Too many attempts. Please wait a moment and try again.": "Çok fazla deneme yapıldı. Lütfen biraz bekleyip tekrar dene.",
        # auth
        "Names can be at most 50 characters": "İsimler en fazla 50 karakter olabilir",
        "Names can only contain letters, spaces, apostrophes and hyphens":
            "İsimler yalnızca harf, boşluk, kesme işareti ve tire içerebilir",
        "First and last name required": "Ad ve soyad gerekli",
        "Email already registered": "Bu e-posta adresi zaten kayıtlı",
        "Verification code sent to your email": "Doğrulama kodu e-posta adresine gönderildi",
        "Invalid email or code": "E-posta ya da kod geçersiz",
        "No active code. Please request a new one.": "Geçerli bir kod yok. Lütfen yeni bir kod iste.",
        "Too many wrong attempts. Please request a new code.":
            "Çok fazla hatalı deneme yapıldı. Lütfen yeni bir kod iste.",
        "Code expired. Please request a new one.": "Kodun süresi doldu. Lütfen yeni bir kod iste.",
        "Invalid code": "Kod geçersiz",
        "If an account with that email exists, a new code was sent.":
            "Bu e-posta adresiyle bir hesap varsa yeni bir kod gönderildi.",
        "Please wait {wait}s before requesting another code.":
            "Yeni bir kod istemeden önce lütfen {wait} saniye bekle.",
        "If an account exists for that email, we sent a reset code to it.":
            "Bu e-posta adresiyle bir hesap varsa, ona bir sıfırlama kodu gönderdik.",
        "Invalid or expired code. Please request a new one.":
            "Kod geçersiz ya da süresi dolmuş. Lütfen yeni bir kod iste.",
        "Invalid email or password": "E-posta ya da şifre hatalı",
        "Please verify your email to continue. We sent you a new code.":
            "Devam etmek için lütfen e-posta adresini doğrula. Sana yeni bir kod gönderdik.",
        "User not found": "Kullanıcı bulunamadı",
        "Email already in use": "Bu e-posta adresi zaten kullanımda",
        "Current password is incorrect": "Mevcut şifre yanlış",
        "Password changed successfully": "Şifren başarıyla değiştirildi",
        "Account deleted": "Hesabın silindi",
        "Email verified": "E-posta doğrulandı",
        "First & last name": "Ad ve soyad",
        "Phone number": "Telefon numarası",
        "At least one person": "En az bir kişi",
        "Birth data complete": "Doğum bilgileri eksiksiz",
        # credits / reading passes
        "Unknown feature: {feature}": "Bilinmeyen özellik: {feature}",
        "Your plan has no ad bonus.": "Planında reklam bonusu yok.",
        "Bonus already claimed today.": "Bugünün bonusunu zaten aldın.",
        "This reading needs a credit. Please start it again from the app.":
            "Bu okuma için bir kredi gerekiyor. Lütfen okumayı uygulamadan yeniden başlat.",
        "Your reading session expired. Please open the reading again.":
            "Okuma oturumunun süresi doldu. Lütfen okumayı yeniden aç.",
        # subscriptions
        "Feature limit reached": "Bu özelliğin kullanım sınırına ulaştın",
        "Pastrology is currently free for everyone — no checkout needed.":
            "Pastrology şu anda herkes için ücretsiz — ödeme yapmana gerek yok.",
        "Payment processing is not configured. Please contact support.":
            "Ödeme sistemi henüz yapılandırılmadı. Lütfen destek ekibiyle iletişime geç.",
        "Invalid plan or plan not configured": "Plan geçersiz ya da yapılandırılmamış",
        "Failed to create checkout session: {error}": "Ödeme oturumu oluşturulamadı: {error}",
        "Payment processing not configured": "Ödeme sistemi yapılandırılmadı",
        "No active subscription to cancel": "İptal edilecek etkin bir abonelik yok",
        "No Stripe subscription found": "Stripe aboneliği bulunamadı",
        "Subscription will be cancelled at the end of the current billing period":
            "Aboneliğin mevcut fatura döneminin sonunda iptal edilecek",
        "Failed to cancel: {error}": "İptal edilemedi: {error}",
        "No cancelled subscription to reactivate": "Yeniden etkinleştirilecek iptal edilmiş bir abonelik yok",
        "Subscription reactivated": "Aboneliğin yeniden etkinleştirildi",
        "Failed to reactivate: {error}": "Yeniden etkinleştirilemedi: {error}",
        "RevenueCat appUserID must match internal user_id.":
            "RevenueCat appUserID, dahili kullanıcı kimliğiyle eşleşmeli.",
        "You have reached your monthly limit for {feature}. Upgrade to Premium for more.":
            "Bu ay için {feature} sınırına ulaştın. Daha fazlası için Premium'a geç.",
        "Plan impersonation is disabled.": "Plan değiştirme testi kapalı.",
        "You already have Premium.": "Zaten Premium üyeliğin var.",
        "Test plan set to {plan}": "Test planı ayarlandı: {plan}",
        # readings
        "natal must include planets/ascendant data": "Doğum haritası gezegen ya da yükselen verisi içermeli",
        "Unknown spread: {spread}": "Bilinmeyen açılım: {spread}",
        # account security (email change, deletion, validation)
        "To change your email address, use “Change email”: we'll send a confirmation code to the new address.":
            "E-posta adresini değiştirmek için “E-postayı değiştir” seçeneğini kullan: yeni adrese bir onay kodu göndereceğiz.",
        "We sent a confirmation code to your new email address.": "Yeni e-posta adresine bir onay kodu gönderdik.",
        "Your email address has been updated.": "E-posta adresin güncellendi.",
        "That's already your email address.": "Bu zaten senin e-posta adresin.",
        "No email change is pending. Please start again.": "Bekleyen bir e-posta değişikliği yok. Lütfen yeniden başla.",
        "This email is already verified. Please sign in.": "Bu e-posta adresi zaten doğrulandı. Lütfen giriş yap.",
        "Please enter your password to delete your account.": "Hesabını silmek için lütfen şifreni gir.",
        "Some of the details you entered aren't valid. Please check them and try again.":
            "Girdiğin bilgilerin bazıları geçerli değil. Lütfen kontrol edip tekrar dene.",
        # persons
        "Person not found": "Kişi bulunamadı",
        "Name is required": "İsim gerekli",
        "Name cannot be empty": "İsim boş olamaz",
        "Person {name} deleted": "{name} silindi",
        "Your {plan} plan allows only {limit} character. Upgrade to add more.":
            "{plan} planında en fazla {limit} profil kaydedebilirsin. Daha fazlası için planını yükselt.",
        "Your {plan} plan allows only {limit} characters. Upgrade to add more.":
            "{plan} planında en fazla {limit} profil kaydedebilirsin. Daha fazlası için planını yükselt.",
        "This reading was unlocked for a different chart. Please start a new reading for this one.":
            "Bu okuma başka bir harita için açıldı. Bunun için lütfen yeni bir okuma başlat.",
        "Please try again later.": "Lütfen daha sonra tekrar dene.",
        "Something went wrong. Please try again.": "Bir sorun oluştu. Lütfen tekrar dene.",
        "_generic": "Bu okuma hazırlanırken bir sorun oluştu. Lütfen tekrar dene.",
        "_invalid_input": "Girilen bilgiler okunamadı. Lütfen doğum bilgilerini kontrol edip tekrar dene.",
        # platform (device-only data, minimal account, R2-01)
        "First name required":
            "Ad gerekli",
        "First name":
            "Ad",
        "Your email is verified. For your security, please set a new password with “Forgot password”.":
            "E-posta adresin doğrulandı. Güvenliğin için lütfen “Şifremi unuttum” ile yeni bir şifre belirle.",
        "If you subscribed through the App Store, cancel the subscription in Settings → your name → Subscriptions. Deleting your account does not cancel it.":
            "App Store üzerinden abone olduysan aboneliğini Ayarlar → adın → Abonelikler bölümünden iptal et. Hesabını silmek aboneliği iptal etmez.",
        "Your saved profiles were removed from our server. They stay on this phone.":
            "Kayıtlı profillerin sunucumuzdan silindi. Bu telefonda kalmaya devam ediyorlar.",
        "Please sign in again.":
            "Lütfen tekrar giriş yap.",
        "We couldn't find that. Please go back and try again.":
            "Bunu bulamadık. Lütfen geri dönüp tekrar dene.",
        "Some of the birth details aren't valid. Please check the date, time and place.":
            "Doğum bilgilerinin bazıları geçerli değil. Lütfen tarihi, saati ve yeri kontrol et.",
        "_invalid_input_generic":
            "Girdiğin bilgiler okunamadı. Lütfen kontrol edip tekrar dene.",
        "_invalid_input_place":
            "Bu yer ya da tarih okunamadı. Lütfen yeri yeniden seç.",
    },
    "ru": {
        "Too many attempts. Please wait a moment and try again.": "Слишком много попыток. Подожди немного и попробуй ещё раз.",
        "Names can be at most 50 characters": "Имя может содержать не более 50 символов",
        "Names can only contain letters, spaces, apostrophes and hyphens":
            "Имя может содержать только буквы, пробелы, апострофы и дефисы",
        "First and last name required": "Укажи имя и фамилию",
        "Email already registered": "Этот адрес электронной почты уже зарегистрирован",
        "Verification code sent to your email": "Код подтверждения отправлен на твою почту",
        "Invalid email or code": "Неверный адрес почты или код",
        "No active code. Please request a new one.": "Действующего кода нет. Запроси новый.",
        "Too many wrong attempts. Please request a new code.":
            "Слишком много неверных попыток. Запроси новый код.",
        "Code expired. Please request a new one.": "Срок действия кода истёк. Запроси новый.",
        "Invalid code": "Неверный код",
        "If an account with that email exists, a new code was sent.":
            "Если аккаунт с этим адресом существует, новый код уже отправлен.",
        "Please wait {wait}s before requesting another code.":
            "Подожди {wait} с, прежде чем запрашивать новый код.",
        "If an account exists for that email, we sent a reset code to it.":
            "Если аккаунт с этим адресом существует, мы отправили на него код для сброса пароля.",
        "Invalid or expired code. Please request a new one.":
            "Код неверный или устарел. Запроси новый.",
        "Invalid email or password": "Неверный адрес почты или пароль",
        "Please verify your email to continue. We sent you a new code.":
            "Чтобы продолжить, подтверди адрес почты. Мы отправили тебе новый код.",
        "User not found": "Пользователь не найден",
        "Email already in use": "Этот адрес почты уже используется",
        "Current password is incorrect": "Текущий пароль указан неверно",
        "Password changed successfully": "Пароль успешно изменён",
        "Account deleted": "Аккаунт удалён",
        "Email verified": "Почта подтверждена",
        "First & last name": "Имя и фамилия",
        "Phone number": "Номер телефона",
        "At least one person": "Хотя бы один профиль",
        "Birth data complete": "Данные рождения заполнены",
        "Unknown feature: {feature}": "Неизвестная функция: {feature}",
        "Your plan has no ad bonus.": "В твоём тарифе нет бонуса за рекламу.",
        "Bonus already claimed today.": "Сегодняшний бонус уже получен.",
        "This reading needs a credit. Please start it again from the app.":
            "Для этого чтения нужен кредит. Начни его заново в приложении.",
        "Your reading session expired. Please open the reading again.":
            "Сеанс чтения истёк. Открой чтение ещё раз.",
        "Feature limit reached": "Лимит этой функции исчерпан",
        "Pastrology is currently free for everyone — no checkout needed.":
            "Сейчас Pastrology бесплатен для всех — оплата не нужна.",
        "Payment processing is not configured. Please contact support.":
            "Приём платежей не настроен. Обратись в службу поддержки.",
        "Invalid plan or plan not configured": "Тариф недействителен или не настроен",
        "Failed to create checkout session: {error}": "Не удалось создать сеанс оплаты: {error}",
        "Payment processing not configured": "Приём платежей не настроен",
        "No active subscription to cancel": "Нет активной подписки для отмены",
        "No Stripe subscription found": "Подписка Stripe не найдена",
        "Subscription will be cancelled at the end of the current billing period":
            "Подписка будет отменена в конце текущего расчётного периода",
        "Failed to cancel: {error}": "Не удалось отменить: {error}",
        "No cancelled subscription to reactivate": "Нет отменённой подписки, которую можно возобновить",
        "Subscription reactivated": "Подписка возобновлена",
        "Failed to reactivate: {error}": "Не удалось возобновить: {error}",
        "RevenueCat appUserID must match internal user_id.":
            "RevenueCat appUserID должен совпадать с внутренним идентификатором пользователя.",
        "You have reached your monthly limit for {feature}. Upgrade to Premium for more.":
            "Месячный лимит для функции «{feature}» исчерпан. Перейди на Premium, чтобы получить больше.",
        "Plan impersonation is disabled.": "Тестовая смена тарифа отключена.",
        "You already have Premium.": "У тебя уже есть Premium.",
        "Test plan set to {plan}": "Тестовый тариф: {plan}",
        "natal must include planets/ascendant data": "Натальная карта должна содержать данные о планетах или асценденте",
        "Unknown spread: {spread}": "Неизвестный расклад: {spread}",
        "To change your email address, use “Change email”: we'll send a confirmation code to the new address.":
            "Чтобы сменить адрес почты, воспользуйся функцией «Сменить почту»: мы отправим код подтверждения на новый адрес.",
        "We sent a confirmation code to your new email address.": "Мы отправили код подтверждения на твой новый адрес почты.",
        "Your email address has been updated.": "Адрес почты обновлён.",
        "That's already your email address.": "Это и так твой адрес почты.",
        "No email change is pending. Please start again.": "Нет запроса на смену почты. Начни заново.",
        "This email is already verified. Please sign in.": "Этот адрес уже подтверждён. Войди в аккаунт.",
        "Please enter your password to delete your account.": "Чтобы удалить аккаунт, введи пароль.",
        "Some of the details you entered aren't valid. Please check them and try again.":
            "Некоторые введённые данные некорректны. Проверь их и попробуй ещё раз.",
        "Person not found": "Профиль не найден",
        "Name is required": "Укажи имя",
        "Name cannot be empty": "Имя не может быть пустым",
        "Person {name} deleted": "Профиль «{name}» удалён",
        "Your {plan} plan allows only {limit} character. Upgrade to add more.":
            "В тарифе {plan} лимит сохранённых профилей — {limit}. Чтобы добавить ещё, перейди на более высокий тариф.",
        "Your {plan} plan allows only {limit} characters. Upgrade to add more.":
            "В тарифе {plan} лимит сохранённых профилей — {limit}. Чтобы добавить ещё, перейди на более высокий тариф.",
        "This reading was unlocked for a different chart. Please start a new reading for this one.":
            "Это чтение открыто для другой карты. Начни новое чтение для этой.",
        "Please try again later.": "Попробуй позже.",
        "Something went wrong. Please try again.": "Что-то пошло не так. Попробуй ещё раз.",
        "_generic": "При подготовке этого чтения что-то пошло не так. Попробуй ещё раз.",
        "_invalid_input": "Не удалось прочитать введённые данные. Проверь данные рождения и попробуй ещё раз.",
        # platform (device-only data, minimal account, R2-01)
        "First name required":
            "Нужно указать имя",
        "First name":
            "Имя",
        "Your email is verified. For your security, please set a new password with “Forgot password”.":
            "Твой e-mail подтверждён. Для безопасности задай новый пароль через «Забыли пароль».",
        "If you subscribed through the App Store, cancel the subscription in Settings → your name → Subscriptions. Deleting your account does not cancel it.":
            "Если подписка оформлена через App Store, отмени её в «Настройки» → твоё имя → «Подписки». Удаление аккаунта не отменяет подписку.",
        "Your saved profiles were removed from our server. They stay on this phone.":
            "Твои сохранённые профили удалены с нашего сервера. На этом телефоне они остаются.",
        "Please sign in again.":
            "Пожалуйста, войди снова.",
        "We couldn't find that. Please go back and try again.":
            "Не удалось это найти. Вернись назад и попробуй ещё раз.",
        "Some of the birth details aren't valid. Please check the date, time and place.":
            "Некоторые данные рождения неверны. Проверь дату, время и место.",
        "_invalid_input_generic":
            "Не удалось прочитать введённые данные. Проверь их и попробуй ещё раз.",
        "_invalid_input_place":
            "Не удалось прочитать место или дату. Выбери место ещё раз.",
    },
    "zh": {
        "Too many attempts. Please wait a moment and try again.": "尝试次数过多，请稍等片刻再试。",
        "Names can be at most 50 characters": "姓名最多50个字符",
        "Names can only contain letters, spaces, apostrophes and hyphens":
            "姓名只能包含字母、空格、撇号和连字符",
        "First and last name required": "请填写名字和姓氏",
        "Email already registered": "该邮箱已注册",
        "Verification code sent to your email": "验证码已发送到你的邮箱",
        "Invalid email or code": "邮箱或验证码无效",
        "No active code. Please request a new one.": "当前没有有效的验证码，请重新获取。",
        "Too many wrong attempts. Please request a new code.": "错误次数过多，请重新获取验证码。",
        "Code expired. Please request a new one.": "验证码已过期，请重新获取。",
        "Invalid code": "验证码无效",
        "If an account with that email exists, a new code was sent.":
            "如果该邮箱已注册账户，新的验证码已经发送。",
        "Please wait {wait}s before requesting another code.": "请等待{wait}秒后再获取新的验证码。",
        "If an account exists for that email, we sent a reset code to it.":
            "如果该邮箱已注册账户，我们已向其发送重置码。",
        "Invalid or expired code. Please request a new one.": "验证码无效或已过期，请重新获取。",
        "Invalid email or password": "邮箱或密码错误",
        "Please verify your email to continue. We sent you a new code.":
            "请先验证你的邮箱再继续。我们已向你发送了新的验证码。",
        "User not found": "未找到该用户",
        "Email already in use": "该邮箱已被使用",
        "Current password is incorrect": "当前密码不正确",
        "Password changed successfully": "密码修改成功",
        "Account deleted": "账户已删除",
        "Email verified": "邮箱已验证",
        "First & last name": "名字和姓氏",
        "Phone number": "电话号码",
        "At least one person": "至少一位人物",
        "Birth data complete": "出生资料完整",
        "Unknown feature: {feature}": "未知功能：{feature}",
        "Your plan has no ad bonus.": "你的方案不包含广告奖励。",
        "Bonus already claimed today.": "今天的奖励已经领取过了。",
        "This reading needs a credit. Please start it again from the app.":
            "这次解读需要消耗一个点数，请在应用中重新开始。",
        "Your reading session expired. Please open the reading again.":
            "解读会话已过期，请重新打开这次解读。",
        "Feature limit reached": "已达到该功能的使用上限",
        "Pastrology is currently free for everyone — no checkout needed.":
            "Pastrology 目前对所有人免费——无需付款。",
        "Payment processing is not configured. Please contact support.":
            "支付功能尚未配置，请联系客服。",
        "Invalid plan or plan not configured": "方案无效或尚未配置",
        "Failed to create checkout session: {error}": "无法创建付款会话：{error}",
        "Payment processing not configured": "支付功能尚未配置",
        "No active subscription to cancel": "没有可取消的有效订阅",
        "No Stripe subscription found": "未找到 Stripe 订阅",
        "Subscription will be cancelled at the end of the current billing period":
            "订阅将在当前计费周期结束时取消",
        "Failed to cancel: {error}": "取消失败：{error}",
        "No cancelled subscription to reactivate": "没有可重新启用的已取消订阅",
        "Subscription reactivated": "订阅已重新启用",
        "Failed to reactivate: {error}": "重新启用失败：{error}",
        "RevenueCat appUserID must match internal user_id.":
            "RevenueCat appUserID 必须与内部用户 ID 一致。",
        "You have reached your monthly limit for {feature}. Upgrade to Premium for more.":
            "你已达到本月“{feature}”的使用上限。升级到 Premium 即可获得更多。",
        "Plan impersonation is disabled.": "测试切换方案功能已关闭。",
        "You already have Premium.": "你已经是 Premium 会员了。",
        "Test plan set to {plan}": "测试方案已设为 {plan}",
        "natal must include planets/ascendant data": "本命盘必须包含行星或上升点数据",
        "Unknown spread: {spread}": "未知牌阵：{spread}",
        "To change your email address, use “Change email”: we'll send a confirmation code to the new address.":
            "如需更改邮箱地址，请使用“更改邮箱”功能：我们会向新地址发送确认码。",
        "We sent a confirmation code to your new email address.": "我们已向你的新邮箱地址发送了确认码。",
        "Your email address has been updated.": "你的邮箱地址已更新。",
        "That's already your email address.": "这已经是你当前的邮箱地址。",
        "No email change is pending. Please start again.": "当前没有待确认的邮箱更改，请重新开始。",
        "This email is already verified. Please sign in.": "该邮箱已验证，请直接登录。",
        "Please enter your password to delete your account.": "请输入密码以删除你的账户。",
        "Some of the details you entered aren't valid. Please check them and try again.":
            "你输入的部分信息无效，请检查后再试一次。",
        "Person not found": "未找到该人物",
        "Name is required": "请填写名字",
        "Name cannot be empty": "名字不能为空",
        "Person {name} deleted": "已删除 {name}",
        "Your {plan} plan allows only {limit} character. Upgrade to add more.":
            "{plan} 方案最多只能保存 {limit} 个人物。升级即可添加更多。",
        "Your {plan} plan allows only {limit} characters. Upgrade to add more.":
            "{plan} 方案最多只能保存 {limit} 个人物。升级即可添加更多。",
        "This reading was unlocked for a different chart. Please start a new reading for this one.":
            "这次解读是为另一张星盘解锁的，请为这张星盘开始新的解读。",
        "Please try again later.": "请稍后再试。",
        "Something went wrong. Please try again.": "出了点问题，请再试一次。",
        "_generic": "准备这次解读时出了点问题，请再试一次。",
        "_invalid_input": "无法读取输入的信息，请检查出生资料后再试一次。",
        # platform (device-only data, minimal account, R2-01)
        "First name required":
            "请填写名字",
        "First name":
            "名字",
        "Your email is verified. For your security, please set a new password with “Forgot password”.":
            "你的邮箱已验证。为了你的安全，请通过“忘记密码”设置新密码。",
        "If you subscribed through the App Store, cancel the subscription in Settings → your name → Subscriptions. Deleting your account does not cancel it.":
            "如果你是通过 App Store 订阅的，请在“设置”→ 你的名字 →“订阅”中取消订阅。删除账户不会取消订阅。",
        "Your saved profiles were removed from our server. They stay on this phone.":
            "你保存的档案已从我们的服务器删除，仍保留在这部手机上。",
        "Please sign in again.":
            "请重新登录。",
        "We couldn't find that. Please go back and try again.":
            "没有找到该内容。请返回后再试一次。",
        "Some of the birth details aren't valid. Please check the date, time and place.":
            "部分出生资料无效。请检查日期、时间和地点。",
        "_invalid_input_generic":
            "无法读取你输入的信息，请检查后再试一次。",
        "_invalid_input_place":
            "无法读取该地点或日期，请重新选择地点。",
    },
}


# Plan feature lines (subscription_routes.SUBSCRIPTION_PLANS `features`), same
# wording as the app's subscription.featureKeys texts.
_PLAN_FEATURES = {
    "tr": {
        "2 readings per day": "Günde 2 okuma",
        "10 readings per day": "Günde 10 okuma",
        "+1 reading by watching a short ad": "Kısa bir reklam izleyerek +1 okuma",
        "1 free Oracle card every day": "Her gün 1 ücretsiz Kehanet kartı",
        "A daily card for you and your pets": "Her gün senin ve evcil dostların için bir kart",
        "Unlimited readings": "Sınırsız okuma",
        "No ads": "Reklam yok",
        "Download readings as PDF": "Okumaları PDF olarak indir",
        "Oracle reading journal": "Kehanet okuma günlüğü",
    },
    "ru": {
        "2 readings per day": "2 прочтения в день",
        "10 readings per day": "10 прочтений в день",
        "+1 reading by watching a short ad": "+1 прочтение за короткую рекламу",
        "1 free Oracle card every day": "1 бесплатная карта Оракула каждый день",
        "A daily card for you and your pets": "Карточка на каждый день для тебя и твоих питомцев",
        "Unlimited readings": "Безлимитные прочтения",
        "No ads": "Без рекламы",
        "Download readings as PDF": "Прочтения в PDF",
        "Oracle reading journal": "Дневник раскладов Оракула",
    },
    "zh": {
        "2 readings per day": "每天2次解读",
        "10 readings per day": "每天10次解读",
        "+1 reading by watching a short ad": "看短广告额外+1次解读",
        "1 free Oracle card every day": "每天1张免费神谕卡",
        "A daily card for you and your pets": "每天为你和你的宠物准备一张卡片",
        "Unlimited readings": "无限解读",
        "No ads": "无广告",
        "Download readings as PDF": "解读可下载为PDF",
        "Oracle reading journal": "神谕解读日志",
    },
}
for _lang, _texts in _PLAN_FEATURES.items():
    for _en, _tr in _texts.items():
        MESSAGES[_lang].setdefault(_en, _tr)


def msg(english: str, lang: Optional[str] = None, **kw) -> str:
    """`english` (a template) in the request language, then .format(**kw)."""
    lang = lang or current_lang()
    text = english
    if lang != "en":
        text = (MESSAGES.get(lang) or {}).get(english, english)
    return text.format(**kw) if kw else text


def error_text(exc: Exception, lang: Optional[str] = None, context: str = "birth") -> str:
    """User-facing text for an exception caught in an endpoint.

    Only messages that are ours (a key of the tables above, or "Unknown
    spread: …") are shown, translated. Anything else — library errors, stack
    messages, values echoed from the input — becomes a plain localized
    sentence in every language, English included; the detail belongs in the
    server log, not in the response."""
    lang = lang or current_lang()
    raw = str(exc)
    table = MESSAGES.get(lang) or {}
    if raw in MESSAGES["tr"]:          # one of our own messages
        return raw if lang == "en" else table.get(raw, raw)
    if raw.startswith("Unknown spread: "):
        if lang == "en":
            return raw
        return table["Unknown spread: {spread}"].format(spread=raw[len("Unknown spread: "):])
    # `context` picks the wording of the bad-input sentence: 'birth' (birth
    # details), 'place' (place / date lookup) or 'generic' (anything else).
    if isinstance(exc, (ValueError, TypeError, KeyError)):
        key = {"birth": "_invalid_input", "place": "_invalid_input_place"}.get(
            context, "_invalid_input_generic")
    else:
        key = "_generic"
    return _EN_FALLBACK[key] if lang == "en" else table[key]


def is_input_error(exc: Exception) -> bool:
    """Bad input from the caller (log at WARNING, no traceback) vs a server fault."""
    return isinstance(exc, (ValueError, TypeError, KeyError))
