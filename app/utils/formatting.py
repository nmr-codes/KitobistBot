from __future__ import annotations

import html
from urllib.parse import quote

# Exact Uzbek messages & default dynamic content from telegram_referral_contest_bot_plan.md

SUBSCRIPTION_PROMPT_TEXT = (
    "⚠️ Botdan to'liq foydalanish uchun quyidagi kanallarga a'zo bo'ling:"
)

SUBSCRIPTION_INCOMPLETE_ALERT = (
    "❌ Siz hali barcha kanallarga a'zo bo'lmadingiz! "
    "Iltimos, barcha kanallarga a'zo bo'lib qayta tekshiring."
)

SUBSCRIPTION_API_ERROR_ALERT = (
    "⚠️ Obunani tekshirishda vaqtinchalik xatolik yuz berdi. "
    "Iltimos, birozdan so'ng qayta urinib ko'ring."
)

PHONE_REQUEST_TEXT = (
    "Juda yaxshi!\n\n"
    "Sizga bog'lana olishimiz uchun pastdagi “📲 Raqamni ulashish” tugmasini bosib "
    "telefon raqamingizni yuboring yoki raqamingizni 931234567 kabi yozib yuboring."
)

INVALID_PHONE_TEXT = (
    "❌ Noto'g'ri telefon raqami formati! Iltimos, pastdagi tugmani bosing "
    "yoki raqamingizni 931234567 shaklida yozib yuboring."
)

FOREIGN_CONTACT_TEXT = (
    "❌ Iltimos, faqat o'zingizning telefon raqamingizni ulashing!"
)

BANNED_USER_TEXT = (
    "🚫 Sizning hisobingiz tanlov qoidalarini buzganlik sababli bloklangan."
)

DEFAULT_PROMO_CAPTION = """😍 <b>DIQQAT, AJOYIB KONKURS!</b>

Kitobsevarlar uchun qimmatbaho kitoblar to'plami sovg'aga berilmoqda! 📚✨

🎁 <b>G'oliblarni kutayotgan kitoblar:</b>

<blockquote>🥇 1-O'rin: "Ko'zlaringni haromdan saqla"
🥈 2-O'rin: "Uzrnoma"
🥉 3-O'rin: "Fotimaning bolasi"
🏅 4-O'rin: "Barchaning yarasi oiladir"
🏅 5-O'rin: "Jannatda ham birga bo'laylik"
🏅 6-O'rin: "Ey qizim"
🏅 7-O'rin: "Odam bo'lish qiyin"
🎖 8-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 50% CHEGIRMA (1 oylik)
🎖 9-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 35% CHEGIRMA (1 oylik)
🎖 10-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 20% CHEGIRMA (1 oylik)</blockquote>

📖 <b>Qatnashish sharti juda oddiy:</b>

USHBU SHAXSIY HAVOLANGIZNI DO'STLARINGIZGA ULASHING VA HAR BIR QO'SHILGAN DO'ST UCHUN +1 BALL OLING VA 1 HAFTA ICHIDA ENG KO'P BALL YIG'IB, G'OLIBLAR SAFIGA KIRING! VAQT CHEKLANGAN — HOZIROQ BOSHLANG! ⬇️

👉 <b>Sizning shaxsiy taklif havolangiz:</b>
{referral_link}"""

DEFAULT_PRIZES_CAPTION = """🎁 <b>KONKURS SOVG'ALARI BILAN TANISHING!</b>

G'olib bo'lgan kitobxonlarimizni quyidagi sara kitoblar to'plami kutmoqda:

<blockquote>🥇 1-O'rin: "Ko'zlaringni haromdan saqla"
🥈 2-O'rin: "Uzrnoma"
🥉 3-O'rin: "Fotimaning bolasi"
🏅 4-O'rin: "Barchaning yarasi oiladir"
🏅 5-O'rin: "Jannatda ham birga bo'laylik"
🏅 6-O'rin: "Ey qizim"
🏅 7-O'rin: "Odam bo'lish qiyin"
🎖 8-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 50% CHEGIRMA (1 oylik)
🎖 9-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 35% CHEGIRMA (1 oylik)
🎖 10-O'rin: (YUSUF ACADEMYY) Arab tili kursiga 20% CHEGIRMA (1 oylik)</blockquote>

⚡ <b>Qanday yutib olish mumkin?</b> Sovg'alar o'z shaxsiy taklif havolasi orqali botga eng ko'p do'stlarini taklif qilgan eng faol 10 nafar ishtirokchiga taqdim etiladi.

🔗 Imkoniyatni boy bermang — bot menyusidan «🔗 <b>Mening shaxsiy linkim</b>» tugmasini bosing, do'stlaringizni taklif qiling va ushbu kitoblardan birini o'zingizniki qiling! 🚀"""

DEFAULT_RULES_TEXT = """🏆 <b>KONKURS SHARTLARI VA QOIDALARI</b> 📖

Konkursimizda ishtirok eting va qimmatbaho sovg'alarni yutib oling! G'oliblar o'z shaxsiy taklif havolasi (referal) orqali eng ko'p do'stlarini taklif qilganlar orasidan aniqlanadi.

<b>Qatnashish uchun oddiy 3 qadam:</b>

<b>Havolangizni oling:</b> Bot menyusidagi «🔗 <b>Mening shaxsiy linkim</b>» tugmasini bosing va o'zingizga tegishli noyob taklif havolasini nusxalab oling.

<b>Ulashing:</b> Ushbu havolani do'stlaringizga, guruhlarga yoki ijtimoiy tarmoqlardagi sahifalaringizga yuboring.

<b>Ball to'plang:</b> Sizning havolangiz orqali botga kirib, uni ishga tushirgan (va kanalga a'zo bo'lgan) har bir faol foydalanuvchi uchun sizga <b>1 ball (ochko)</b> beriladi.

⚠️ <b>Muhim qoidalar:</b>

<b>Haqiqiy obunachilar:</b> Taklif qilingan foydalanuvchilar botning majburiy kanallariga a'zo bo'lishi va kamida konkurs yakunigacha obunani saqlab qolishi shart.

<b>Halol o'yin:</b> Har xil botlar, nakrutka (fake akkauntlar) orqali ball yig'ish qat'iyan man etiladi. Tekshiruv vaqtida bunday ishtirokchilar ogohlantirishsiz chetlashtiriladi.

<b>Reyting:</b> O'z natijangiz va o'rningizni botdagi «📊 <b>Reyting</b>» bo'limi orqali istalgan vaqtda kuzatib borishingiz mumkin."""


def escape_html(text: str | None) -> str:
    """Escape HTML special characters for Telegram HTML parse mode."""
    if not text:
        return ""
    return html.escape(text, quote=False)


def build_full_name(first_name: str | None, last_name: str | None) -> str:
    """Combine Telegram first_name and last_name safely."""
    parts = [part.strip() for part in (first_name, last_name) if part and part.strip()]
    return " ".join(parts) or "Foydalanuvchi"


def format_registration_success_message(first_name: str) -> str:
    safe_name = escape_html(first_name)
    return (
        f"<b>{safe_name}</b> siz tanlovda ishtirok etish uchun muvaffaqiyatli ro'yxatdan o'tdingiz!\n\n"
        "Siz uchun maxsus link tayyorladik, tanishlaringizni faqat shu link orqali kanalga taklif qiling.\n\n"
        "Buning uchun pastdagi “🔗 <b>Mening shaxsiy linkim</b>” tugmasini bosib maxsus post va link olasiz "
        "va maksimal tanishlarga, guruh va kanallarga tarqatasiz. Siz tashlagan link orqali qo'shilgan "
        "har bir do'stingiz uchun <b>1 ball</b> beriladi.\n\n"
        "Sizga omad tilaymiz!"
    )


def format_account_message(referral_count: int) -> str:
    return (
        f"✅ <b>Hozircha taklif qilgan do'stlaringiz soni: {referral_count}</b>\n\n"
        "🚀 Tanlov yakunigacha siz yanada ko'proq tanishlaringizni botimizda "
        "ro'yxatdan o'tishga taklif qilishingiz mumkin.\n\n"
        "Eng yaxshi sovg'alar sizni kutmoqda ❤️‍🔥"
    )


def format_referrer_notification(new_user_name: str) -> str:
    safe_name = escape_html(new_user_name)
    return (
        f"🎉 Tabriklaymiz! Sizning havolangiz orqali yangi do'stingiz ({safe_name}) "
        "ro'yxatdan o'tdi. Hisobingizga +1 ball qo'shildi!"
    )


def build_referral_link(bot_username: str, user_id: int) -> str:
    return f"https://t.me/{bot_username}?start={user_id}"


def build_share_url(referral_link: str, promo_text: str) -> str:
    encoded_url = quote(referral_link, safe="")
    encoded_text = quote(promo_text, safe="")
    return f"https://t.me/share/url?url={encoded_url}&text={encoded_text}"


def format_promo_caption(template: str, bot_username: str, user_id: int) -> str:
    referral_link = build_referral_link(bot_username, user_id)
    if (
        "{referral_link}" in template
        or "{bot_username}" in template
        or "{user_id}" in template
    ):
        return (
            template.replace("{referral_link}", referral_link)
            .replace("{bot_username}", bot_username)
            .replace("{user_id}", str(user_id))
        )
    return f"{template}\n\n👉 <b>Sizning shaxsiy taklif havolangiz:</b>\n{referral_link}"
