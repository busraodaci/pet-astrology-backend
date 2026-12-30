"""
Email service using Resend HTTPS API.

Sends transactional emails (verification codes, etc.) via Resend.
Docs: https://resend.com/docs/api-reference/emails/send-email

Environment variables required:
    RESEND_API_KEY      - Your Resend API key (re_...)
    RESEND_FROM_EMAIL   - Verified "from" address (e.g. noreply@petastrology.com)
    RESEND_FROM_NAME    - Optional display name (defaults to "Pet & Astrology Codex")
"""

import asyncio
import hashlib
import html
import os
import logging
import secrets
from typing import Optional

import requests

from i18n import current_lang

logger = logging.getLogger(__name__)

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.environ.get("RESEND_FROM_EMAIL", "noreply@petastrology.com")
RESEND_FROM_NAME = os.environ.get("RESEND_FROM_NAME", "Pet & Astrology Codex")
RESEND_API_URL = "https://api.resend.com/emails"

EMAIL_ENABLED = bool(RESEND_API_KEY)
# Where the "your email was changed" notice tells people to write if it wasn't them.
SUPPORT_EMAIL = os.environ.get("SUPPORT_EMAIL", "privacy@petastrology.co")


def email_ref(email: str) -> str:
    """Short one-way reference for logs: never write a raw address to the logs."""
    return hashlib.sha256((email or "").strip().lower().encode()).hexdigest()[:12]


def generate_verification_code() -> str:
    """Generate a cryptographically-secure 6-digit numeric code."""
    # secrets.randbelow(1_000_000) → 0..999_999, zero-pad to 6 chars
    return f"{secrets.randbelow(1_000_000):06d}"


# Copy for the two kinds of code email. Everything user-controlled that goes
# into the HTML (the first name) is escaped: otherwise someone could sign up
# with another person's address and a name like "<a href=...>" and make our
# domain deliver their phishing link.
_EMAIL_COPY = {
    "verify": {
        "subject": "Your Pet & Astrology Codex verification code: {code}",
        "subtitle": "Verify your email to continue",
        "intro": "Use the verification code below to confirm your email address.",
        "ignore": "If you didn't create a Pet &amp; Astrology Codex account, you can safely ignore this email.",
        "ignore_text": "If you didn't create a Pet & Astrology Codex account, you can safely ignore this email.",
        "text_lead": "Your Pet & Astrology Codex verification code is",
    },
    "reset": {
        "subject": "Reset your Pet & Astrology Codex password: {code}",
        "subtitle": "Reset your password",
        "intro": "Use the code below in the app to choose a new password.",
        "ignore": "If you didn't ask to reset your password, you can ignore this email: your password stays the same.",
        "ignore_text": "If you didn't ask to reset your password, you can ignore this email: your password stays the same.",
        "text_lead": "Your Pet & Astrology Codex password reset code is",
    },
    "change": {
        "subject": "Confirm your new email for Pet & Astrology Codex: {code}",
        "subtitle": "Confirm your new email address",
        "intro": "Use the code below in the app to confirm this as your new email address.",
        "ignore": "If you didn't ask to change your email, you can ignore this email: nothing will change.",
        "ignore_text": "If you didn't ask to change your email, you can ignore this email: nothing will change.",
        "text_lead": "Your Pet & Astrology Codex email change code is",
    },
}


# Shared lines, per language. English values are the original copy.
# `valid_html` is HTML (already escaped); every other value is plain text,
# except the per-kind "ignore" lines, which come in an HTML and a text form.
_COMMON = {
    "en": {
        "hi_html": "Hi {name},",
        "hi_text": "Hi {name},",
        "valid_html": "This code is valid for <strong>15 minutes</strong>.",
        "expires_text": "This code expires in 15 minutes.",
        "footer_html": "© Pet &amp; Astrology Codex · Pet astrology, where the cosmos meets your companion.",
    },
    "tr": {
        "hi_html": "Merhaba {name},",
        "hi_text": "Merhaba {name},",
        "valid_html": "Bu kod <strong>15 dakika</strong> boyunca geçerlidir.",
        "expires_text": "Bu kodun süresi 15 dakika içinde dolar.",
        "footer_html": "© Pet &amp; Astrology Codex · Evrenin can dostunla buluştuğu evcil hayvan astrolojisi.",
    },
    "ru": {
        "hi_html": "Привет, {name}!",
        "hi_text": "Привет, {name}!",
        "valid_html": "Код действует <strong>15 минут</strong>.",
        "expires_text": "Срок действия кода — 15 минут.",
        "footer_html": "© Pet &amp; Astrology Codex · Астрология для питомцев: там, где космос встречается с твоим другом.",
    },
    "zh": {
        "hi_html": "{name}，你好：",
        "hi_text": "{name}，你好：",
        "valid_html": "该验证码在 <strong>15 分钟</strong>内有效。",
        "expires_text": "该验证码将在 15 分钟后失效。",
        "footer_html": "© Pet &amp; Astrology Codex · 宠物占星——让星空与你的伙伴相遇。",
    },
    # Czech: a greeting without the name. A Czech greeting needs the vocative
    # ("Ahoj, Petře!"), which can't be built reliably from free input, and the
    # nominative ("Ahoj, Petr!") reads wrong.
    "cs": {
        "hi_html": "Ahoj!",
        "hi_text": "Ahoj!",
        "valid_html": "Kód platí <strong>15 minut</strong>.",
        "expires_text": "Platnost kódu vyprší za 15 minut.",
        "footer_html": "© Pet &amp; Astrology Codex · Astrologie pro mazlíčky: tam, kde se vesmír potkává s tvým parťákem.",
    },
    "hi": {
        "hi_html": "नमस्ते {name},",
        "hi_text": "नमस्ते {name},",
        "valid_html": "यह कोड <strong>15 मिनट</strong> तक मान्य है।",
        "expires_text": "यह कोड 15 मिनट में समाप्त हो जाएगा।",
        "footer_html": "© Pet &amp; Astrology Codex · पालतू ज्योतिष, जहाँ ब्रह्मांड आपके साथी से मिलता है।",
    },
}

# Per-kind copy in the other languages (English is _EMAIL_COPY above). The
# brand name "Pet & Astrology Codex" is not translated.
_EMAIL_COPY_I18N = {
    "tr": {
        "verify": {
            "subject": "Pet & Astrology Codex doğrulama kodun: {code}",
            "subtitle": "Devam etmek için e-posta adresini doğrula",
            "intro": "E-posta adresini onaylamak için aşağıdaki doğrulama kodunu kullan.",
            "ignore": "Bir Pet &amp; Astrology Codex hesabı oluşturmadıysan bu e-postayı görmezden gelebilirsin.",
            "ignore_text": "Bir Pet & Astrology Codex hesabı oluşturmadıysan bu e-postayı görmezden gelebilirsin.",
            "text_lead": "Pet & Astrology Codex doğrulama kodun",
        },
        "reset": {
            "subject": "Pet & Astrology Codex şifreni sıfırla: {code}",
            "subtitle": "Şifreni sıfırla",
            "intro": "Yeni bir şifre belirlemek için aşağıdaki kodu uygulamada kullan.",
            "ignore": "Şifre sıfırlama isteğinde bulunmadıysan bu e-postayı görmezden gelebilirsin: şifren aynı kalır.",
            "ignore_text": "Şifre sıfırlama isteğinde bulunmadıysan bu e-postayı görmezden gelebilirsin: şifren aynı kalır.",
            "text_lead": "Pet & Astrology Codex şifre sıfırlama kodun",
        },
        "change": {
            "subject": "Pet & Astrology Codex yeni e-posta adresini onayla: {code}",
            "subtitle": "Yeni e-posta adresini onayla",
            "intro": "Bu adresi yeni e-posta adresin olarak onaylamak için aşağıdaki kodu uygulamada kullan.",
            "ignore": "E-posta adresini değiştirmek istemediysen bu e-postayı görmezden gelebilirsin: hiçbir şey değişmez.",
            "ignore_text": "E-posta adresini değiştirmek istemediysen bu e-postayı görmezden gelebilirsin: hiçbir şey değişmez.",
            "text_lead": "Pet & Astrology Codex e-posta değiştirme kodun",
        },
    },
    "ru": {
        "verify": {
            "subject": "Твой код подтверждения Pet & Astrology Codex: {code}",
            "subtitle": "Подтверди адрес почты, чтобы продолжить",
            "intro": "Введи код ниже, чтобы подтвердить адрес электронной почты.",
            "ignore": "Если аккаунт Pet &amp; Astrology Codex создан не тобой, просто не обращай внимания на это письмо.",
            "ignore_text": "Если аккаунт Pet & Astrology Codex создан не тобой, просто не обращай внимания на это письмо.",
            "text_lead": "Твой код подтверждения Pet & Astrology Codex",
        },
        "reset": {
            "subject": "Сброс пароля Pet & Astrology Codex: {code}",
            "subtitle": "Сброс пароля",
            "intro": "Введи этот код в приложении, чтобы задать новый пароль.",
            "ignore": "Если запрос на сброс пароля отправлен не тобой, просто не обращай внимания на это письмо: пароль останется прежним.",
            "ignore_text": "Если запрос на сброс пароля отправлен не тобой, просто не обращай внимания на это письмо: пароль останется прежним.",
            "text_lead": "Твой код для сброса пароля Pet & Astrology Codex",
        },
        "change": {
            "subject": "Подтверди новый адрес почты в Pet & Astrology Codex: {code}",
            "subtitle": "Подтверди новый адрес почты",
            "intro": "Введи этот код в приложении, чтобы подтвердить этот адрес как новый.",
            "ignore": "Если запрос на смену адреса отправлен не тобой, просто не обращай внимания на это письмо: ничего не изменится.",
            "ignore_text": "Если запрос на смену адреса отправлен не тобой, просто не обращай внимания на это письмо: ничего не изменится.",
            "text_lead": "Твой код для смены адреса почты в Pet & Astrology Codex",
        },
    },
    "zh": {
        "verify": {
            "subject": "你的 Pet & Astrology Codex 验证码：{code}",
            "subtitle": "验证邮箱以继续",
            "intro": "请使用下方的验证码确认你的邮箱地址。",
            "ignore": "如果你没有注册 Pet &amp; Astrology Codex 账户，可以放心忽略这封邮件。",
            "ignore_text": "如果你没有注册 Pet & Astrology Codex 账户，可以放心忽略这封邮件。",
            "text_lead": "你的 Pet & Astrology Codex 验证码是",
        },
        "reset": {
            "subject": "重置你的 Pet & Astrology Codex 密码：{code}",
            "subtitle": "重置密码",
            "intro": "请在应用中输入下方的验证码来设置新密码。",
            "ignore": "如果你没有申请重置密码，可以忽略这封邮件：你的密码不会改变。",
            "ignore_text": "如果你没有申请重置密码，可以忽略这封邮件：你的密码不会改变。",
            "text_lead": "你的 Pet & Astrology Codex 密码重置码是",
        },
        "change": {
            "subject": "确认你在 Pet & Astrology Codex 的新邮箱：{code}",
            "subtitle": "确认你的新邮箱地址",
            "intro": "请在应用中输入下方的验证码，确认将此地址设为你的新邮箱。",
            "ignore": "如果你没有申请更改邮箱，可以忽略这封邮件：账户不会有任何变化。",
            "ignore_text": "如果你没有申请更改邮箱，可以忽略这封邮件：账户不会有任何变化。",
            "text_lead": "你的 Pet & Astrology Codex 邮箱更改验证码是",
        },
    },
    # Czech: informal "ty"; present tense ("nežádáš ty") instead of a past
    # tense that would agree with the reader's gender.
    "cs": {
        "verify": {
            "subject": "Tvůj ověřovací kód pro Pet & Astrology Codex: {code}",
            "subtitle": "Ověř svůj e-mail a pokračuj",
            "intro": "Pomocí ověřovacího kódu níže potvrď svou e-mailovou adresu.",
            "ignore": "Pokud účet Pet &amp; Astrology Codex nezakládáš ty, můžeš tento e-mail klidně ignorovat.",
            "ignore_text": "Pokud účet Pet & Astrology Codex nezakládáš ty, můžeš tento e-mail klidně ignorovat.",
            "text_lead": "Tvůj ověřovací kód pro Pet & Astrology Codex",
        },
        "reset": {
            "subject": "Obnova hesla pro Pet & Astrology Codex: {code}",
            "subtitle": "Obnov si heslo",
            "intro": "Zadej kód níže v aplikaci a zvol si nové heslo.",
            "ignore": "Pokud o obnovu hesla nežádáš ty, můžeš tento e-mail ignorovat: tvoje heslo zůstane beze změny.",
            "ignore_text": "Pokud o obnovu hesla nežádáš ty, můžeš tento e-mail ignorovat: tvoje heslo zůstane beze změny.",
            "text_lead": "Tvůj kód pro obnovu hesla v Pet & Astrology Codex",
        },
        "change": {
            "subject": "Potvrď svůj nový e-mail pro Pet & Astrology Codex: {code}",
            "subtitle": "Potvrď svou novou e-mailovou adresu",
            "intro": "Zadej kód níže v aplikaci a potvrď tuto adresu jako svůj nový e-mail.",
            "ignore": "Pokud o změnu e-mailu nežádáš ty, můžeš tento e-mail ignorovat: nic se nezmění.",
            "ignore_text": "Pokud o změnu e-mailu nežádáš ty, můžeš tento e-mail ignorovat: nic se nezmění.",
            "text_lead": "Tvůj kód pro změnu e-mailu v Pet & Astrology Codex",
        },
    },
    # Hindi: polite "आप"; no verb agrees with the reader's gender.
    "hi": {
        "verify": {
            "subject": "आपका Pet & Astrology Codex सत्यापन कोड: {code}",
            "subtitle": "आगे बढ़ने के लिए अपना ईमेल सत्यापित करें",
            "intro": "अपना ईमेल पता सत्यापित करने के लिए नीचे दिया गया कोड इस्तेमाल करें।",
            "ignore": "अगर यह Pet &amp; Astrology Codex खाता आपने नहीं बनाया है, तो इस ईमेल को बेझिझक अनदेखा करें।",
            "ignore_text": "अगर यह Pet & Astrology Codex खाता आपने नहीं बनाया है, तो इस ईमेल को बेझिझक अनदेखा करें।",
            "text_lead": "आपका Pet & Astrology Codex सत्यापन कोड",
        },
        "reset": {
            "subject": "अपना Pet & Astrology Codex पासवर्ड रीसेट करें: {code}",
            "subtitle": "अपना पासवर्ड रीसेट करें",
            "intro": "नया पासवर्ड चुनने के लिए ऐप में नीचे दिया गया कोड डालें।",
            "ignore": "अगर पासवर्ड रीसेट करने का अनुरोध आपने नहीं किया है, तो इस ईमेल को अनदेखा करें: आपका पासवर्ड नहीं बदलेगा।",
            "ignore_text": "अगर पासवर्ड रीसेट करने का अनुरोध आपने नहीं किया है, तो इस ईमेल को अनदेखा करें: आपका पासवर्ड नहीं बदलेगा।",
            "text_lead": "आपका Pet & Astrology Codex पासवर्ड रीसेट कोड",
        },
        "change": {
            "subject": "Pet & Astrology Codex के लिए अपने नए ईमेल की पुष्टि करें: {code}",
            "subtitle": "अपने नए ईमेल पते की पुष्टि करें",
            "intro": "इस पते को अपने नए ईमेल पते के रूप में पक्का करने के लिए ऐप में नीचे दिया गया कोड डालें।",
            "ignore": "अगर ईमेल बदलने का अनुरोध आपने नहीं किया है, तो इस ईमेल को अनदेखा करें: कुछ भी नहीं बदलेगा।",
            "ignore_text": "अगर ईमेल बदलने का अनुरोध आपने नहीं किया है, तो इस ईमेल को अनदेखा करें: कुछ भी नहीं बदलेगा।",
            "text_lead": "आपका Pet & Astrology Codex ईमेल बदलने का कोड",
        },
    },
}


def _lang(lang: Optional[str]) -> str:
    lang = lang or current_lang()
    return lang if lang in _COMMON else "en"


def _copy(kind: str, lang: str) -> dict:
    if lang == "en":
        return _EMAIL_COPY[kind]
    return _EMAIL_COPY_I18N[lang][kind]


def _safe_name(first_name: str) -> str:
    return html.escape((first_name or "").strip()[:50])


def _build_verification_html(code: str, first_name: str = "", kind: str = "verify",
                             lang: Optional[str] = None) -> str:
    """Render the HTML body for a code email (verification or password reset)."""
    lang = _lang(lang)
    copy = _copy(kind, lang)
    common = _COMMON[lang]
    safe_name = _safe_name(first_name)
    code = html.escape(code)
    # The name is escaped before it goes into the template; the template
    # itself is ours, so no user text can reach the markup unescaped.
    hi_line = common["hi_html"].replace("{name}", safe_name)
    name_line = (
        f"<p style=\"margin:0 0 16px;font-size:16px;color:#1f2937;\">{hi_line}</p>"
        if safe_name
        else ""
    )
    html_open = "<html>" if lang == "en" else f'<html lang="{"zh-CN" if lang == "zh" else lang}">'
    return f"""<!doctype html>
{html_open}
  <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
  <body style="margin:0;padding:0;background:#0f0a1f;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#0f0a1f;padding:40px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="560" cellspacing="0" cellpadding="0" border="0"
                 style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 24px 48px rgba(0,0,0,0.25);">
            <tr>
              <td style="background:linear-gradient(135deg,#7c3aed 0%,#ec4899 100%);padding:32px 40px;text-align:center;">
                <div style="font-size:32px;line-height:1;margin-bottom:8px;">⭐</div>
                <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.01em;">
                  Pet &amp; Astrology Codex
                </h1>
                <p style="margin:6px 0 0;color:rgba(255,255,255,0.85);font-size:13px;">
                  {copy["subtitle"]}
                </p>
              </td>
            </tr>
            <tr>
              <td style="padding:36px 40px 12px;">
                {name_line}
                <p style="margin:0 0 24px;font-size:15px;line-height:1.55;color:#374151;">
                  {copy["intro"]}
                  {common["valid_html"]}
                </p>
                <div style="text-align:center;margin:8px 0 28px;">
                  <div style="display:inline-block;padding:18px 28px;background:#f5f3ff;border:1px solid #ddd6fe;border-radius:12px;">
                    <div style="font-family:'SFMono-Regular',Menlo,Consolas,monospace;font-size:34px;font-weight:700;letter-spacing:10px;color:#5b21b6;">
                      {code}
                    </div>
                  </div>
                </div>
                <p style="margin:0 0 8px;font-size:13px;color:#6b7280;line-height:1.5;">
                  {copy["ignore"]}
                </p>
              </td>
            </tr>
            <tr>
              <td style="padding:20px 40px 32px;border-top:1px solid #f3f4f6;">
                <p style="margin:0;font-size:12px;color:#9ca3af;text-align:center;">
                  {common["footer_html"]}
                </p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""


def _build_verification_text(code: str, first_name: str = "", kind: str = "verify",
                             lang: Optional[str] = None) -> str:
    lang = _lang(lang)
    copy = _copy(kind, lang)
    common = _COMMON[lang]
    name = (first_name or "").strip()[:50]
    greeting = common["hi_text"].replace("{name}", name) + "\n\n" if name else ""
    colon = "：" if lang == "zh" else ": "
    return (
        f"{greeting}"
        f"{copy['text_lead']}{colon}{code}\n\n"
        f"{common['expires_text']}\n\n"
        f"{copy['ignore_text']}\n\n"
        f"— Pet & Astrology Codex"
    )


def send_password_reset_email(to_email: str, code: str, first_name: str = "",
                              lang: Optional[str] = None) -> dict:
    """Send a 6-digit password reset code via Resend (same delivery as verification)."""
    return send_verification_email(to_email, code, first_name, kind="reset", lang=lang)


def build_email(code: str, first_name: str = "", kind: str = "verify",
                lang: Optional[str] = None) -> dict:
    """Subject, HTML and plain text of a code email, in `lang` (default: the
    language of the current request). Used by the sender and by tests."""
    lang = _lang(lang)
    return {
        "subject": _copy(kind, lang)["subject"].format(code=code),
        "html": _build_verification_html(code, first_name, kind, lang),
        "text": _build_verification_text(code, first_name, kind, lang),
    }


def send_verification_email(to_email: str, code: str, first_name: str = "", kind: str = "verify",
                            lang: Optional[str] = None) -> dict:
    """
    Send a 6-digit code email (verification / reset / change) via Resend, in
    `lang` (default: the language of the request, from current_lang()).

    Blocking (HTTP call to Resend): from request handlers use
    send_in_background() so the response never waits for the provider.

    Returns:
        {"success": True, "id": "..."} on success
        {"success": False, "error": "..."} on failure
    """
    ref = email_ref(to_email)
    if not EMAIL_ENABLED:
        # Dev mode without an API key: log the code (never the address) and
        # pretend success so local development doesn't break.
        logger.warning("RESEND_API_KEY not set — skipping real email send. %s code for %s: %s",
                       kind, ref, code)
        return {"success": True, "id": "dev-mode", "dev_code": code}

    return _deliver({"to": [to_email], **build_email(code, first_name, kind, lang)}, ref, kind)


# ── "Your email was changed" notice (to the OLD address) ─────────────

_NOTICE = {
    "en": {
        "subject": "Your Pet & Astrology Codex email address was changed",
        "body": "The email address for your Pet & Astrology Codex account was changed to {new}. "
                "If you made this change, there's nothing else to do. "
                "If you didn't, contact us right away at {support}.",
    },
    "tr": {
        "subject": "Pet & Astrology Codex e-posta adresin değiştirildi",
        "body": "Pet & Astrology Codex hesabının e-posta adresi {new} olarak değiştirildi. "
                "Bu değişikliği sen yaptıysan başka bir şey yapmana gerek yok. "
                "Sen yapmadıysan hemen {support} adresinden bize ulaş.",
    },
    "ru": {
        "subject": "Адрес почты в Pet & Astrology Codex изменён",
        "body": "Адрес почты твоего аккаунта Pet & Astrology Codex изменён на {new}. "
                "Если это сделано тобой, больше ничего делать не нужно. "
                "Если нет — сразу напиши нам на {support}.",
    },
    "zh": {
        "subject": "你的 Pet & Astrology Codex 邮箱地址已更改",
        "body": "你的 Pet & Astrology Codex 账户邮箱已更改为 {new}。"
                "如果这是你本人的操作，无需再做任何事。"
                "如果不是，请立即通过 {support} 联系我们。",
    },
    "cs": {
        "subject": "E-mailová adresa tvého účtu Pet & Astrology Codex se změnila",
        "body": "E-mailová adresa tvého účtu Pet & Astrology Codex se změnila na {new}. "
                "Pokud jde o tvou změnu, nemusíš nic dalšího dělat. "
                "Pokud ne, hned nám napiš na {support}.",
    },
    "hi": {
        "subject": "आपके Pet & Astrology Codex खाते का ईमेल पता बदल दिया गया है",
        "body": "आपके Pet & Astrology Codex खाते का ईमेल पता बदलकर {new} कर दिया गया है। "
                "अगर यह बदलाव आपने किया है, तो आगे कुछ करने की ज़रूरत नहीं है। "
                "अगर नहीं, तो तुरंत {support} पर हमसे संपर्क करें।",
    },
}


def mask_email(email: str) -> str:
    """'jane.doe@gmail.com' → 'j•••@gmail.com' (enough to recognise, not to harvest)."""
    local, _, domain = (email or "").partition("@")
    return f"{local[:1]}•••@{domain}" if domain else "•••"


def build_email_changed_notice(new_email: str, first_name: str = "",
                               lang: Optional[str] = None) -> dict:
    lang = _lang(lang)
    copy = _NOTICE[lang]
    common = _COMMON[lang]
    body = copy["body"].format(new=mask_email(new_email), support=SUPPORT_EMAIL)
    name = (first_name or "").strip()[:50]
    greeting_text = common["hi_text"].replace("{name}", name) + "\n\n" if name else ""
    greeting_html = (f"<p>{common['hi_html'].replace('{name}', _safe_name(first_name))}</p>"
                     if name else "")
    html_open = "<html>" if lang == "en" else f'<html lang="{"zh-CN" if lang == "zh" else lang}">'
    return {
        "subject": copy["subject"],
        "html": (f"<!doctype html>\n{html_open}<head><meta charset=\"utf-8\"></head><body style=\"font-family:-apple-system,Segoe UI,Roboto,sans-serif;"
                 f"color:#1f2937;\">{greeting_html}<p>{html.escape(body)}</p>"
                 f"<p style=\"color:#9ca3af;font-size:12px;\">{common['footer_html']}</p></body></html>"),
        "text": f"{greeting_text}{body}\n\n— Pet & Astrology Codex",
    }


def send_email_changed_notice(to_email: str, new_email: str, first_name: str = "",
                              lang: Optional[str] = None) -> dict:
    """Tell the OLD address that the account's email was changed (blocking)."""
    ref = email_ref(to_email)
    if not EMAIL_ENABLED:
        logger.warning("RESEND_API_KEY not set — skipping email-changed notice for %s", ref)
        return {"success": True, "id": "dev-mode"}
    return _deliver({"to": [to_email], **build_email_changed_notice(new_email, first_name, lang)},
                    ref, "email_changed")


def _deliver(message: dict, ref: str, kind: str) -> dict:
    from_field = (
        f"{RESEND_FROM_NAME} <{RESEND_FROM_EMAIL}>" if RESEND_FROM_NAME else RESEND_FROM_EMAIL
    )
    try:
        response = requests.post(
            RESEND_API_URL,
            json={"from": from_field, **message},
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )
    except requests.RequestException as e:
        logger.error("Resend network error sending %s email to %s: %s", kind, ref, type(e).__name__)
        return {"success": False, "error": "Email service unreachable"}

    if response.status_code >= 400:
        try:
            err = response.json()
        except Exception:
            err = {"message": response.text[:300]}
        logger.error("Resend %s error sending %s email to %s: %s",
                     response.status_code, kind, ref, err.get("message") or err)
        return {
            "success": False,
            "error": err.get("message") or "Failed to send verification email",
        }

    try:
        body = response.json()
    except Exception:
        body = {}
    return {"success": True, "id": body.get("id")}


# ── Fire-and-forget sending ──────────────────────────────────────────
# Request handlers must not wait for Resend: it blocks the event loop (a
# synchronous HTTP call) and the response time would reveal whether an email
# was actually sent (account enumeration through forgot-password / resend).

_BACKGROUND = set()   # strong refs so pending sends aren't garbage-collected


def _run_logged(func, args, kwargs, ref):
    try:
        result = func(*args, **kwargs)
        if isinstance(result, dict) and not result.get("success"):
            logger.error("Email send failed (%s) for %s: %s", func.__name__, ref, result.get("error"))
    except Exception as e:  # never let a send failure surface anywhere
        logger.error("Email send crashed (%s) for %s: %s", func.__name__, ref, type(e).__name__)


def send_in_background(func, *args, log_ref: str = "", **kwargs) -> None:
    """Run a blocking send function in a worker thread without awaiting it.
    Outside an event loop (scripts, unit tests) it runs inline."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        _run_logged(func, args, kwargs, log_ref)
        return
    task = loop.create_task(asyncio.to_thread(_run_logged, func, args, kwargs, log_ref))
    _BACKGROUND.add(task)
    task.add_done_callback(_BACKGROUND.discard)
