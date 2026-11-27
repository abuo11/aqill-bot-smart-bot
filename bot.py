import asyncio
import logging
import os
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB_PATH = os.getenv("DB_PATH", "smart_info.db")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida ko‘rsatilmagan!")

logging.basicConfig(level=logging.INFO)
bot = Bot(TOKEN)
dp = Dispatcher()

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            username TEXT,
            joined_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""")
        con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('enabled','1')")

def is_enabled():
    with db() as con:
        row = con.execute("SELECT value FROM settings WHERE key='enabled'").fetchone()
        return not row or row["value"] == "1"

def main_keyboard():
    kb = ReplyKeyboardBuilder()
    for label in [
        "👤 Profil", "🌐 Tarjimon",
        "✍️ Matn yordamchisi", "🔢 Kalkulyator",
        "💡 Kun maslahati", "📩 Admin bilan aloqa"
    ]:
        kb.button(text=label)
    kb.adjust(2, 2, 2)
    return kb.as_markup(resize_keyboard=True)

class UserFlow(StatesGroup):
    translate = State()
    writing = State()
    calculator = State()
    contact = State()

@dp.message(CommandStart())
async def start(message: Message):
    with db() as con:
        con.execute(
            "INSERT OR IGNORE INTO users(user_id,full_name,username,joined_at) VALUES(?,?,?,?)",
            (message.from_user.id, message.from_user.full_name,
             message.from_user.username, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
    if not is_enabled() and message.from_user.id != ADMIN_ID:
        await message.answer("⏸ Bot vaqtincha texnik xizmatda. Keyinroq urinib ko‘ring.")
        return
    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}! 👋\n\n"
        "Smart Info Bot'ga xush kelibsiz.\nKerakli xizmatni menyudan tanlang:",
        reply_markup=main_keyboard()
    )

@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "📌 Botdan foydalanish:\n"
        "• Tarjimon — matn yuboring, so‘ng til juftligini tanlang.\n"
        "• Matn yordamchisi — matn turini tanlang.\n"
        "• Kalkulyator — masalan: 25*4+10\n"
        "• Profil — hisobingiz haqidagi ma’lumot.\n\n"
        "Bekor qilish: /cancel"
    )

@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Amal bekor qilindi.", reply_markup=main_keyboard())

@dp.message(F.text == "👤 Profil")
async def profile(message: Message):
    with db() as con:
        row = con.execute("SELECT joined_at FROM users WHERE user_id=?", (message.from_user.id,)).fetchone()
    joined = row["joined_at"] if row else "Noma’lum"
    await message.answer(
        f"👤 Profil\n\nIsm: {message.from_user.full_name}\n"
        f"Telegram ID: {message.from_user.id}\n"
        f"Username: @{message.from_user.username or 'yo‘q'}\n"
        f"Ro‘yxatdan o‘tgan: {joined}"
    )

@dp.message(F.text == "🌐 Tarjimon")
async def translate_start(message: Message, state: FSMContext):
    await state.set_state(UserFlow.translate)
    await message.answer(
        "Tarjima qilinadigan matnni yuboring.\n\n"
        "Hozircha inglizcha ↔ o‘zbekcha tarjima ishlaydi.\n/cancel — bekor qilish."
    )

@dp.message(UserFlow.translate)
async def translate_text(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("Iltimos, matn ko‘rinishida yuboring.")
        return
    try:
        from deep_translator import GoogleTranslator
        text = message.text.strip()
        # Oddiy aniqlash: lotin/kirill matnni o‘zbekcha deb hisoblash.
        has_cyrillic = any('\u0400' <= ch <= '\u04FF' for ch in text)
        target = "en" if has_cyrillic or any(ch in "g‘o‘" for ch in text.lower()) else "uz"
        source = "auto"
        result = GoogleTranslator(source=source, target=target).translate(text)
        await message.answer(f"🌐 Tarjima:\n\n{result}\n\nYana matn yuborishingiz mumkin. /cancel")
    except Exception:
        await message.answer(
            "Tarjima xizmatiga ulanib bo‘lmadi. Internet yoki tarjima xizmati vaqtincha ishlamayotgan bo‘lishi mumkin."
        )

@dp.message(F.text == "✍️ Matn yordamchisi")
async def writing_start(message: Message, state: FSMContext):
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎉 Tabrik", callback_data="write:tabrik")],
        [InlineKeyboardButton(text="📱 Instagram bio", callback_data="write:bio")],
        [InlineKeyboardButton(text="📝 Post matni", callback_data="write:post")],
        [InlineKeyboardButton(text="💌 Samimiy xabar", callback_data="write:xabar")]
    ])
    await message.answer("Qanday matn kerak?", reply_markup=buttons)

@dp.callback_query(F.data.startswith("write:"))
async def writing_choice(call: CallbackQuery, state: FSMContext):
    kind = call.data.split(":", 1)[1]
    labels = {
        "tabrik": "Kimni va qaysi munosabat bilan tabriklamoqchisiz? Qisqacha yozing.",
        "bio": "Profilingiz haqida 2-3 ta ma’lumot yuboring.",
        "post": "Post mavzusini yuboring.",
        "xabar": "Kimga va nima haqida xabar yozmoqchisiz?"
    }
    await state.update_data(kind=kind)
    await state.set_state(UserFlow.writing)
    await call.message.answer(labels.get(kind, "Mavzuni yozing."))
    await call.answer()

@dp.message(UserFlow.writing)
async def writing_result(message: Message, state: FSMContext):
    data = await state.get_data()
    kind = data.get("kind", "post")
    subject = message.text or ""
    templates = {
        "tabrik": f"🎉 Sizni chin qalbimdan tabriklayman!\n\n{subject}\n\nBarcha ezgu tilaklaringiz amalga oshsin!",
        "bio": f"✨ {subject}\n🌿 Har kun — yangi imkoniyat\n📩 Aloqa uchun: DM",
        "post": f"✨ {subject}\n\nHar bir yangi kun — yangi imkoniyat. O‘z maqsadingiz sari dadil qadam tashlang! 🚀",
        "xabar": f"Salom! 😊\n\n{subject}\n\nSizga eng yaxshi tilaklarimni bildiraman."
    }
    await message.answer("✍️ Tayyorlangan matn:\n\n" + templates.get(kind, templates["post"]))
    await state.clear()

@dp.message(F.text == "🔢 Kalkulyator")
async def calc_start(message: Message, state: FSMContext):
    await state.set_state(UserFlow.calculator)
    await message.answer("Hisoblash ifodasini yuboring. Masalan: 125*(4+2)\n/cancel — bekor qilish.")

@dp.message(UserFlow.calculator)
async def calc_result(message: Message, state: FSMContext):
    import ast, operator
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
           ast.UAdd: operator.pos, ast.Mod: operator.mod}
    def safe_eval(node):
        if isinstance(node, ast.Expression): return safe_eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](safe_eval(node.left), safe_eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](safe_eval(node.operand))
        raise ValueError("Ruxsat etilmagan ifoda")
    try:
        expr = ast.parse(message.text or "", mode="eval")
        result = safe_eval(expr)
        await message.answer(f"🔢 Natija: {result}")
    except Exception:
        await message.answer("Ifoda noto‘g‘ri. Masalan: 12+5*3")
    await state.clear()

@dp.message(F.text == "💡 Kun maslahati")
async def advice(message: Message):
    tips = [
        "Bugun bitta kichik maqsad tanlang va uni oxirigacha bajaring. 🎯",
        "Yangi bilim olish uchun har kuni 15 daqiqa vaqt ajrating. 📚",
        "Muhim ishlarni ro‘yxat qilib, eng zaruridan boshlang. ✅",
        "Dam olish ham unumli ishlashning bir qismi. 🌿",
        "Xatolardan saboq oling va davom eting. 🚀"
    ]
    import random
    await message.answer(random.choice(tips))

@dp.message(F.text == "📩 Admin bilan aloqa")
async def contact_start(message: Message, state: FSMContext):
    await state.set_state(UserFlow.contact)
    await message.answer("Adminga yubormoqchi bo‘lgan xabaringizni yozing.")

@dp.message(UserFlow.contact)
async def contact_send(message: Message, state: FSMContext):
    if not ADMIN_ID:
        await message.answer("Admin ID sozlanmagan. Hozircha xabar yuborib bo‘lmaydi.")
    else:
        try:
            await bot.send_message(
                ADMIN_ID,
                f"📩 Yangi murojaat\nKimdan: {message.from_user.full_name}\n"
                f"ID: {message.from_user.id}\n\n{message.text or '[matn emas]'}"
            )
            await message.answer("Xabaringiz adminga yuborildi. Rahmat! ✅")
        except Exception:
            await message.answer("Xabar yuborilmadi. Keyinroq urinib ko‘ring.")
    await state.clear()

def admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats")],
        [InlineKeyboardButton(text="📢 Xabar yuborish", callback_data="admin:broadcast")],
        [InlineKeyboardButton(text="⏸ Botni to‘xtatish / ▶️ Yoqish", callback_data="admin:toggle")]
    ])

class AdminFlow(StatesGroup):
    broadcast = State()

@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🛠 Admin panel", reply_markup=admin_keyboard())

@dp.callback_query(F.data.startswith("admin:"))
async def admin_actions(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo‘q.", show_alert=True)
        return
    action = call.data.split(":")[1]
    if action == "stats":
        with db() as con:
            count = con.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        await call.message.answer(f"📊 Jami foydalanuvchilar: {count}")
    elif action == "broadcast":
        await state.set_state(AdminFlow.broadcast)
        await call.message.answer("Barcha foydalanuvchilarga yuboriladigan matnni kiriting. /cancel — bekor qilish.")
    elif action == "toggle":
        new_value = "0" if is_enabled() else "1"
        with db() as con:
            con.execute("UPDATE settings SET value=? WHERE key='enabled'", (new_value,))
        await call.message.answer("Bot to‘xtatildi." if new_value == "0" else "Bot qayta yoqildi.")
    await call.answer()

@dp.message(AdminFlow.broadcast)
async def broadcast(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    with db() as con:
        ids = [row["user_id"] for row in con.execute("SELECT user_id FROM users").fetchall()]
    sent = 0
    failed = 0
    for uid in ids:
        try:
            await bot.send_message(uid, message.text or "")
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
    await message.answer(f"📢 Yuborish yakunlandi.\nYuborildi: {sent}\nYetkazilmadi: {failed}")
    await state.clear()

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
