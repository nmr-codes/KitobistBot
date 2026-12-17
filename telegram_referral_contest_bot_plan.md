# Telegram Referral Contest Bot — Full Development Plan

## 1. Project Overview
This document outlines the complete functional, UI/UX, and technical specification for building an exact replica of the **Telegram Referral Contest Bot** (modeled after the *Kitobist / Yusuf Academyy* contest bot).

- **Bot Interface Language:** Uzbek (Latin script) exclusively.
- **Core Purpose:** Grow Telegram channels by incentivizing users to invite friends via unique referral links in exchange for contest points and prizes.
- **Target Architecture:** Asynchronous Telegram Bot with a persistent database, mandatory channel subscription verification, phone number lead collection, real-time leaderboard, and an Admin Panel.

---

## 2. Complete User Flow (State Machine)

1. **Entry (`/start` or `/start <referrer_id>`):**
   - Bot captures the user's Telegram ID, First Name, Last Name, Username, and optional `referrer_id` (if they clicked a friend's invite link).
   - Bot checks if the user is subscribed to all mandatory Telegram channels.
2. **Mandatory Subscription Gate:**
   - **If NOT subscribed:** Bot blocks access and sends the subscription prompt with channel links and a "Check Subscription" button.
   - **If subscribed:** Bot checks if the user has already shared their phone number.
3. **Phone Number Registration Gate:**
   - **If NO phone number on file:** Bot prompts the user to share their phone number via the Telegram Contact button or by typing it manually.
   - **Once valid phone number is received:**
     - User is marked as **Fully Registered**.
     - **Referral Credit Trigger:** If the user was invited by a `referrer_id` (and has not been credited before, and `referrer_id != user_id`), the referrer is awarded **+1 point** (and optionally receives a notification).
4. **Main Menu (Active Contest State):**
   - User receives the registration success message, quick-action inline buttons, and the persistent **Main Menu Reply Keyboard**.
   - User can freely navigate between:
     - Getting their personal referral post & link (`🔗 Mening shaxsiy linkim`)
     - Viewing prizes (`🎁 Sovg'alar`)
     - Checking their score (`📄 Mening hisobim`)
     - Reading contest rules (`💡 Shartlar`)
     - Viewing the TOP-20 leaderboard (`📊 Reyting`)

---

## 3. Exact Bot Messages, Buttons & UI/UX (Uzbek)

> **Note:** All variables inside `{curly_braces}` are dynamically populated by the bot.

### Step 1: Mandatory Channel Subscription
**Trigger:** User sends `/start` (or interacts with the bot) without being subscribed to all required channels.

**Message Text:**
```text
⚠️ Botdan to'liq foydalanish uchun quyidagi kanallarga a'zo bo'ling:
```

**Inline Keyboard:**
- `[ 📢 Kitobist ]` *(URL Button -> Channel 1 Link)*
- `[ 📢 Yusuf Academyy | Arab tili ]` *(URL Button -> Channel 2 Link)*
- `[ ✅ Obunani tekshirish ]` *(Callback Data: `check_subscription`)*

**Callback Logic (`check_subscription`):**
- If still missing one or more channels: Show a Telegram alert/toast:
  `❌ Siz hali barcha kanallarga a'zo bo'lmadingiz! Iltimos, barcha kanallarga a'zo bo'lib qayta tekshiring.`
- If subscribed to all: Delete the subscription message and proceed to **Step 2** (if unregistered) or **Main Menu** (if already registered).

---

### Step 2: Phone Number Request
**Trigger:** User passes subscription check, but `phone_number` is `NULL` in the database.

**Message Text:**
```text
Juda yaxshi!

Sizga bog'lana olishimiz uchun pastdagi “📲 Raqamni ulashish” tugmasini bosib telefon raqamingizni yuboring yoki raqamingizni 931234567 kabi yozib yuboring.
```

**Reply Keyboard (`resize_keyboard=True`, `one_time_keyboard=True`):**
- `[ 📲 Raqamni ulashish ]` *(Parameter: `request_contact=True`)*

**Validation Rules:**
- **Contact Object:** Extract `message.contact.phone_number`.
- **Manual Text:** Strip spaces, dashes, and `+`. Accept 9-digit Uzbek numbers (e.g., `931234567`) or 12-digit numbers starting with `998` (e.g., `998931234567`).
- **Invalid Input Error Message:**
  `❌ Noto'g'ri telefon raqami formati! Iltimos, pastdagi tugmani bosing yoki raqamingizni 931234567 shaklida yozib yuboring.`

---

### Step 3: Registration Success & Main Menu Activation
**Trigger:** User submits a valid phone number.

**Message 1 (activates the Persistent Main Menu Reply Keyboard):**
```text
<b>{first_name}</b> siz tanlovda ishtirok etish uchun muvaffaqiyatli ro'yxatdan o'tdingiz!

Siz uchun maxsus link tayyorladik, tanishlaringizni faqat shu link orqali kanalga taklif qiling.

Buning uchun pastdagi “🔗 <b>Mening shaxsiy linkim</b>” tugmasini bosib maxsus post va link olasiz va maksimal tanishlarga, guruh va kanallarga tarqatasiz. Siz tashlagan link orqali qo'shilgan har bir do'stingiz uchun <b>1 ball</b> beriladi.

Sizga omad tilaymiz!
```

**Message 2 (Quick Actions):**
```text
👇 Havolangizni olish yoki hisobingizni tekshirish uchun quyidagi tugmalardan foydalanishingiz mumkin:
```

**Inline Keyboard (attached to Message 2):**
- `[ 🔗 Mening shaxsiy linkim ]` *(Callback: `my_link`)*
- `[ 📄 Mening hisobim ]` *(Callback: `my_account`)*
- `[ 📚 Qo'llanma ]` *(Callback: `guide` — displays rules/tutorial)*

---

### Persistent Main Menu (Reply Keyboard)
Displayed at the bottom of the chat for all registered users:

| Row | Button 1 | Button 2 |
| :--- | :--- | :--- |
| **Row 1** | `🔗 Mening shaxsiy linkim` *(Full width)* | — |
| **Row 2** | `🎁 Sovg'alar` | `📄 Mening hisobim` |
| **Row 3** | `💡 Shartlar` | `📊 Reyting` |

---

### Section A: `🔗 Mening shaxsiy linkim` (Personal Referral Post)
**Trigger:** Reply button `🔗 Mening shaxsiy linkim` OR Inline button `my_link`.

**Message Type:** Photo or Video (promotional contest banner) + Caption.

**Caption Text:**
```text
😍 <b>DIQQAT, AJOYIB KONKURS!</b>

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
https://t.me/{bot_username}?start={user_id}
```

**Inline Keyboard:**
- `[ 🚀 Do'stlarga ulashish ]` *(URL Button: `https://t.me/share/url?url=https://t.me/{bot_username}?start={user_id}&text={encoded_promo_text}`)*

---

### Section B: `🎁 Sovg'alar` (Prizes)
**Trigger:** Reply button `🎁 Sovg'alar`.

**Message Type:** Photo or Video + Caption.

**Caption Text:**
```text
🎁 <b>KONKURS SOVG'ALARI BILAN TANISHING!</b>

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

🔗 Imkoniyatni boy bermang — bot menyusidan «🔗 <b>Mening shaxsiy linkim</b>» tugmasini bosing, do'stlaringizni taklif qiling va ushbu kitoblardan birini o'zingizniki qiling! 🚀
```

---

### Section C: `📄 Mening hisobim` (My Account / Score)
**Trigger:** Reply button `📄 Mening hisobim` OR Inline button `my_account`.

**Message Text:**
```text
✅ <b>Hozircha taklif qilgan do'stlaringiz soni: {referral_count}</b>

🚀 Tanlov yakunigacha siz yanada ko'proq tanishlaringizni botimizda ro'yxatdan o'tishga taklif qilishingiz mumkin.

Eng yaxshi sovg'alar sizni kutmoqda ❤️‍🔥
```

---

### Section D: `💡 Shartlar` (Rules & Conditions)
**Trigger:** Reply button `💡 Shartlar` (and optionally Inline button `📚 Qo'llanma`).

**Message Text:**
```text
🏆 <b>KONKURS SHARTLARI VA QOIDALARI</b> 📖

Konkursimizda ishtirok eting va qimmatbaho sovg'alarni yutib oling! G'oliblar o'z shaxsiy taklif havolasi (referal) orqali eng ko'p do'stlarini taklif qilganlar orasidan aniqlanadi.

<b>Qatnashish uchun oddiy 3 qadam:</b>

<b>Havolangizni oling:</b> Bot menyusidagi «🔗 <b>Mening shaxsiy linkim</b>» tugmasini bosing va o'zingizga tegishli noyob taklif havolasini nusxalab oling.

<b>Ulashing:</b> Ushbu havolani do'stlaringizga, guruhlarga yoki ijtimoiy tarmoqlardagi sahifalaringizga yuboring.

<b>Ball to'plang:</b> Sizning havolangiz orqali botga kirib, uni ishga tushirgan (va kanalga a'zo bo'lgan) har bir faol foydalanuvchi uchun sizga <b>1 ball (ochko)</b> beriladi.

⚠️ <b>Muhim qoidalar:</b>

<b>Haqiqiy obunachilar:</b> Taklif qilingan foydalanuvchilar botning majburiy kanallariga a'zo bo'lishi va kamida konkurs yakunigacha obunani saqlab qolishi shart.

<b>Halol o'yin:</b> Har xil botlar, nakrutka (fake akkauntlar) orqali ball yig'ish qat'iyan man etiladi. Tekshiruv vaqtida bunday ishtirokchilar ogohlantirishsiz chetlashtiriladi.

<b>Reyting:</b> O'z natijangiz va o'rningizni botdagi «📊 <b>Reyting</b>» bo'limi orqali istalgan vaqtda kuzatib borishingiz mumkin.
```

---

### Section E: `📊 Reyting` (TOP-20 Leaderboard)
**Trigger:** Reply button `📊 Reyting`.

**Message Text:**
```text
📊 <b>Eng ko'p do'stlarini taklif qilgan faollar (TOP-20):</b>

🥇 {name_1} — {score_1} ta taklif
🥈 {name_2} — {score_2} ta taklif
🥉 {name_3} — {score_3} ta taklif
4. {name_4} (@{username_4}) — {score_4} ta taklif
...
20. {name_20} (@{username_20}) — {score_20} ta taklif

⭐ <b>Sizning ko'rsatkichingiz: {user_referral_count} ta taklif</b>
```

**Formatting Notes:**
- Ranks 1, 2, and 3 use medal emojis (`🥇`, `🥈`, `🥉`) instead of numbers.
- Ranks 4–20 use numbered formatting (`4.`, `5.`, ... `20.`).
- If a user has a Telegram `@username`, display it in parentheses: `Name (@username)`. If not, display only `Name`.
- Sanitize HTML characters (`<`, `>`, `&`) in user names to prevent Telegram HTML parse errors.

---

## 4. Core Business Logic & Anti-Cheat Rules

1. **Mandatory Subscription Middleware:**
   - The bot must be added as an **Administrator** in all mandatory channels so it can call `getChatMember`.
   - Valid statuses: `member`, `administrator`, `creator`.
   - Invalid statuses: `left`, `kicked`, `restricted` (if not a member).
   - Subscription should be verified on `/start`, `check_subscription`, and optionally as a middleware on every button press.
2. **Referral Attribution Logic:**
   - **Self-referral prevention:** If `referrer_id == user_id`, ignore.
   - **Duplicate prevention:** A user can only be referred **once** (first-touch attribution). If an existing user clicks another referral link later, do not change their `referred_by` field.
   - **Qualification trigger:** The `+1` point is awarded to the referrer **only after** the invited user completes BOTH channel subscription AND phone number submission.
   - **Referrer Notification (Recommended):** When a referral is credited, send a message to the referrer:
     `🎉 Tabriklaymiz! Sizning havolangiz orqali yangi do'stingiz ({new_user_name}) ro'yxatdan o'tdi. Hisobingizga +1 ball qo'shildi!`
3. **Leaderboard Tie-Breaking:**
   - Sort by `referral_count DESC`, then by `registered_at ASC` (earlier registrants rank higher in case of a tie).

---

## 5. Admin Panel Features (Required for Contest Management)

Accessible only to Telegram IDs listed in `ADMIN_IDS` via `/admin`:

1. **📊 Statistika (Statistics):**
   - Total users, fully registered users (with phone number), new users today, total referrals, and top 10 users.
2. **📢 Kanallar boshqaruvi (Channel Management):**
   - Add a new mandatory channel (Channel ID + Invite Link + Display Name).
   - Remove an existing mandatory channel.
3. **📨 Xabar yuborish (Broadcast System):**
   - Send text, photo, video, or forwarded messages to all users.
   - Built-in rate limiting (~25–30 messages/second) to avoid Telegram `FloodWait` errors, with a final delivery report (Sent / Blocked by user / Failed).
4. **📥 Excel Export (Winners & Leads):**
   - Export all users (or TOP-50) to `.xlsx` / `.csv` containing: `Telegram ID`, `Full Name`, `Username`, `Phone Number`, `Referral Count`, `Registration Date`.
   - Export a specific user's invited friends list (to manually audit for fake/bot accounts before announcing winners).
5. **⚙️ Kontentni tahrirlash (Dynamic Content Editing):**
   - Update the Prize image/text, Referral post image/text, and Rules text directly from Telegram without restarting the bot.
6. **🚫 Foydalanuvchini bloklash / Ballni tahrirlash (Anti-Cheat):**
   - Ban/disqualify a cheater (removes them from the TOP-20 leaderboard).
   - Manually add or subtract points if needed.

---

## 6. Database Schema

### Table: `users`
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `BIGINT` (PK) | Telegram User ID |
| `full_name` | `VARCHAR(255)` | User's Telegram full name |
| `username` | `VARCHAR(255)` | Telegram `@username` (nullable) |
| `phone_number` | `VARCHAR(20)` | Verified phone number (nullable until registered) |
| `referred_by` | `BIGINT` (FK) | Telegram ID of the referrer (nullable) |
| `referral_counted` | `BOOLEAN` | `True` once the referrer has received the +1 point |
| `referral_count` | `INTEGER` | Cached count of valid referrals (default `0`) |
| `is_banned` | `BOOLEAN` | If `True`, excluded from leaderboard & contest |
| `created_at` | `TIMESTAMP` | First `/start` timestamp |
| `registered_at` | `TIMESTAMP` | Timestamp when phone number was submitted |

### Table: `channels`
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `SERIAL` (PK) | Auto-increment ID |
| `channel_id` | `BIGINT` | Telegram Channel ID (e.g., `-1001234567890`) |
| `title` | `VARCHAR(255)` | Button display text (e.g., `Kitobist`) |
| `invite_link` | `VARCHAR(255)` | Public `@username` URL or private invite link |

### Table: `bot_settings`
| Column | Type | Description |
| :--- | :--- | :--- |
| `key` | `VARCHAR(100)` (PK) | e.g., `promo_photo_id`, `promo_caption`, `prizes_caption`, `rules_text` |
| `value` | `TEXT` | Telegram `file_id` or HTML-formatted text |

---

## 7. Recommended Tech Stack

- **Language:** Python 3.11+
- **Bot Framework:** `aiogram 3.x` (modern, async, built-in FSM, middleware support, HTML blockquote support)
- **Database:** PostgreSQL (with `SQLAlchemy 2.0` + `asyncpg` + `Alembic` for migrations)
- **Cache / FSM Storage:** Redis (stores user registration states and caches the TOP-20 leaderboard for 30–60 seconds to reduce DB load)
- **Exporting:** `openpyxl` or `pandas` for generating Excel reports
- **Deployment:** Docker + Docker Compose on a VPS (Ubuntu 22.04/24.04)

---

## 8. Development Milestones

1. **Phase 1: Core Setup & Onboarding** — Project structure, DB models, `/start` deep-link parsing, Mandatory Channel Subscription middleware, Phone Number collection & validation.
2. **Phase 2: Contest Features** — Main Menu keyboard, Personal Referral Post with Share button, Prizes, My Account, Rules, and TOP-20 Leaderboard.
3. **Phase 3: Admin Panel & Anti-Cheat** — Admin commands, Channel management, Broadcast engine, Excel export, and user ban/audit tools.
4. **Phase 4: Testing & Deployment** — Load testing, edge-case testing (blocked bot, unsubscribed users, invalid phone numbers, HTML escaping), and VPS deployment.