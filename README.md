# Smart Info Bot

Oddiy Telegram yordamchi bot: profil, tarjimon, matn yordamchisi, kalkulyator, kun maslahati, admin bilan aloqa va admin panel.

## 1. Bot tokenini olish
Telegramda `@BotFather` ga kiring, `/newbot` yuboring va token oling.

## 2. Admin ID
Telegramda `@userinfobot` ga `/start` yuborib o‘z Telegram ID raqamingizni oling.

## 3. Lokal ishga tushirish
Python 3.11 yoki 3.12 tavsiya etiladi.

```bash
pip install -r requirements.txt
```

`.env.example` faylidan nusxa olib `.env` deb nomlang. `BOT_TOKEN` va `ADMIN_ID` qiymatlarini kiriting.

```bash
python bot.py
```

## 4. Render'ga joylash
1. Loyihani GitHub repository'ga yuklang.
2. Render'da **New + → Blueprint** ni tanlang.
3. Repository'ni ulang va `render.yaml` bo‘yicha deploy qiling.
4. Render Environment bo‘limida `BOT_TOKEN` va `ADMIN_ID` ni kiriting.

**Eslatma:** `render.yaml` persistent disk so‘raydi. Render disklarining narxi va mavjudligi tarifga bog‘liq bo‘lishi mumkin. Disk bo‘lmasa SQLite ma’lumotlari qayta deploy/restart paytida yo‘qolishi mumkin.

## Buyruqlar
- `/start` — botni boshlash
- `/help` — yordam
- `/cancel` — joriy amalni bekor qilish
- `/admin` — admin panel (faqat ADMIN_ID uchun)

## Xavfsizlik
- Tokenni hech qachon ommaviy GitHub repository'ga joylamang.
- `.env` faylini GitHub'ga yuklamang.
- Admin ID va tokenni hech kimga yubormang.
