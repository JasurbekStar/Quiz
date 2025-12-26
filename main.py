"""
QuizBot - Telegram Viktorina Boti
Bitta savolli va ko'p variantli javoblar bilan
"""

import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

BOT_TOKEN = "8157782936:AAGeO9ABRmFBIMIMBMR13OMrpQThuxVQn9g"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ==================== DATABASE ====================

def init_db():
    """Database yaratish"""
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    # Foydalanuvchilar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            score INTEGER DEFAULT 0,
            total_questions INTEGER DEFAULT 0,
            joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Savollar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            question TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT,
            difficulty TEXT
        )
    ''')

    # Natijalar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question_id INTEGER,
            user_answer TEXT,
            is_correct BOOLEAN,
            answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    ''')

    conn.commit()
    conn.close()


def add_user(user_id, username, full_name):
    """Foydalanuvchini database ga qo'shish"""
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR IGNORE INTO users (user_id, username, full_name)
        VALUES (?, ?, ?)
    ''', (user_id, username, full_name))

    conn.commit()
    conn.close()


def add_questions():
    """Savollarni database ga qo'shish"""
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    questions = [
        ("Tarix", "Qo'qon qaysı yilda asoslandy?", "1512", "1589", "1640", "1700", "1512", "O'rta"),
        ("Tarix", "O'zbekistonnda nechtа viloyat mavjud?", "12", "13", "14", "15", "13", "Oson"),
        ("Geografiya", "O'zbekistonnning poytaxti qaysi shahar?", "Samarqand", "Buxoro", "Tashkent", "Farg'ona",
         "Tashkent", "Oson"),
        ("Geografiya", "Aralon dengizi qaysi ikki davlat o'rtasida joylashgan?", "O'zbekiston va Turkmaniston",
         "O'zbekiston va Qozog'iston", "Qozog'iston va Turkmaniston", "Turkmaniston va Qozog'iston",
         "O'zbekiston va Qozog'iston", "O'rta"),
        ("Fan", "Suvning kimyoviy formulasi qanday?", "H2O", "CO2", "O2", "H2O2", "H2O", "Oson"),
        ("Fan", "Eng katta sayyora qaysi?", "Saturn", "Yupiter", "Neptun", "Uranus", "Yupiter", "O'rta"),
        ("Adabiyot", "Abdulla Qahhor qaysi davri yozuvchisi?", "XX asrning boshida", "XIX asri", "XXI asri",
         "XVIII asri", "XX asrning boshida", "O'rta"),
        ("Adabiyot", "Alisher Navoiy qaysi asrda yashagan?", "XIV-XV asr", "XV-XVI asr", "XVI-XVII asr",
         "XVII-XVIII asr", "XV-XVI asr", "O'rta"),
        ("Sport", "Futbolda bir jamoada nechtа o'yinchi turadi?", "10", "11", "12", "13", "11", "Oson"),
        ("Sport", "Olimpiya o'yinlari qancha yil oralig'ida o'tkazilyadi?", "3 yil", "4 yil", "5 yil", "6 yil", "4 yil",
         "Oson"),
    ]

    for q in questions:
        cursor.execute('''
            INSERT INTO questions 
            (category, question, option_a, option_b, option_c, option_d, correct_answer, difficulty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', q)

    conn.commit()
    conn.close()


# ==================== STATES ====================

class QuizState(StatesGroup):
    waiting_for_answer = State()
    quiz_in_progress = State()


# ==================== HANDLERS ====================

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Botni boshlash"""
    user = message.from_user
    add_user(user.id, user.username, user.first_name)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Viktorinani Boshlash", callback_data="start_quiz")],
        [InlineKeyboardButton(text="📊 Mening Natijalarim", callback_data="my_results")],
        [InlineKeyboardButton(text="🏆 Top 10 O'yinchilar", callback_data="leaderboard")],
        [InlineKeyboardButton(text="ℹ️ Yordam", callback_data="help")],
    ])

    await message.answer(
        f"👋 Assalamu alaikum, {user.first_name}!\n\n"
        "🎯 <b>QuizBot</b>ga xush kelibsiz!\n\n"
        "Bu bot sizga qiziq viktorina savollariga javob berishga yordam beradi.\n"
        "Har bir to'g'ri javob uchun 1 ball olasiz.\n\n"
        "💡 Tayyorsizmi?",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@dp.callback_query(lambda c: c.data == "start_quiz")
async def start_quiz(callback: types.CallbackQuery, state: FSMContext):
    """Viktorinani boshlash"""
    await callback.answer()

    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 1")
    question = cursor.fetchone()
    conn.close()

    if not question:
        await callback.message.answer("❌ Afsuski, savollar topilmadi!")
        return

    q_id, category, question_text, opt_a, opt_b, opt_c, opt_d, correct, difficulty = question

    # State ga savolni saqlash
    await state.update_data(
        current_question_id=q_id,
        current_question=question_text,
        correct_answer=correct,
        category=category,
        difficulty=difficulty,
        options={
            'A': opt_a,
            'B': opt_b,
            'C': opt_c,
            'D': opt_d
        }
    )

    # Javob tugmalari
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🅰️ {opt_a}", callback_data="answer_A")],
        [InlineKeyboardButton(text=f"🅱️ {opt_b}", callback_data="answer_B")],
        [InlineKeyboardButton(text=f"🅲️ {opt_c}", callback_data="answer_C")],
        [InlineKeyboardButton(text=f"🅳️ {opt_d}", callback_data="answer_D")],
    ])

    emoji_difficulty = "🟢" if difficulty == "Oson" else "🟡" if difficulty == "O'rta" else "🔴"

    await callback.message.edit_text(
        f"<b>{emoji_difficulty} {category}</b>\n"
        f"<b>Savol:</b> {question_text}\n\n"
        f"Zor javobni tanlang:",
        parse_mode="HTML",
        reply_markup=keyboard
    )

    await state.set_state(QuizState.waiting_for_answer)


@dp.callback_query(lambda c: c.data.startswith("answer_"))
async def answer_question(callback: types.CallbackQuery, state: FSMContext):
    """Javobni qayta ishlash"""
    await callback.answer()

    user_answer_key = callback.data.split("_")[1]  # A, B, C, yoki D
    data = await state.get_data()

    correct_answer = data['correct_answer']
    user_id = callback.from_user.id
    question_id = data['current_question_id']

    # Javob to'g'rimi?
    is_correct = (data['options'][user_answer_key] == correct_answer)

    # Natijani database ga saqlash
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO results (user_id, question_id, user_answer, is_correct)
        VALUES (?, ?, ?, ?)
    ''', (user_id, question_id, user_answer_key, is_correct))

    if is_correct:
        cursor.execute("UPDATE users SET score = score + 1 WHERE user_id = ?", (user_id,))

    cursor.execute("UPDATE users SET total_questions = total_questions + 1 WHERE user_id = ?", (user_id,))

    conn.commit()
    conn.close()

    # Javobning natijasini ko'rsatish
    emoji_result = "✅" if is_correct else "❌"
    result_text = f"{emoji_result} <b>To'g'ri javob:</b> {correct_answer}\n"
    if not is_correct:
        result_text += f"<b>Sizning javobingiz:</b> {data['options'][user_answer_key]}"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Keyingi Savol", callback_data="start_quiz")],
        [InlineKeyboardButton(text="📊 Mening Statistikam", callback_data="my_stats")],
        [InlineKeyboardButton(text="🏠 Bosh Menyu", callback_data="main_menu")],
    ])

    await callback.message.edit_text(
        f"{emoji_result} <b>Natija</b>\n\n"
        f"{result_text}\n\n"
        f"Davom etishni xohlaysizmi?",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@dp.callback_query(lambda c: c.data == "my_results")
async def my_results(callback: types.CallbackQuery):
    """Mening natijalarim"""
    await callback.answer()

    user_id = callback.from_user.id
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT score, total_questions FROM users WHERE user_id = ?
    ''', (user_id,))

    result = cursor.fetchone()
    conn.close()

    if result:
        score, total = result
        percentage = (score / total * 100) if total > 0 else 0

        status = "🟢 A'lo" if percentage >= 80 else "🟡 Yaxshi" if percentage >= 60 else "🔴 Yaxshilanish kerak"

        text = (
            f"📊 <b>Sizning Statistikangiz</b>\n\n"
            f"<b>Jami to'g'ri javob:</b> {score}/{total}\n"
            f"<b>Foiz:</b> {percentage:.1f}%\n"
            f"<b>Status:</b> {status}\n\n"
        )
    else:
        text = "📊 Hali birinchi savolga javob bermadingiz!"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Bosh Menyu", callback_data="main_menu")],
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


@dp.callback_query(lambda c: c.data == "leaderboard")
async def leaderboard(callback: types.CallbackQuery):
    """Top 10 o'yinchilar"""
    await callback.answer()

    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT user_id, full_name, score, total_questions
        FROM users
        WHERE total_questions > 0
        ORDER BY score DESC
        LIMIT 10
    ''')

    top_users = cursor.fetchall()
    conn.close()

    if not top_users:
        text = "🏆 Hali top 10 da hech kim yo'q!"
    else:
        text = "🏆 <b>Top 10 O'yinchilar</b>\n\n"
        for idx, (uid, name, score, total) in enumerate(top_users, 1):
            medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"{idx}."
            percentage = (score / total * 100) if total > 0 else 0
            text += f"{medal} {name}: {score}/{total} ({percentage:.0f}%)\n"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Bosh Menyu", callback_data="main_menu")],
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


@dp.callback_query(lambda c: c.data == "help")
async def help_cmd(callback: types.CallbackQuery):
    """Yordam"""
    await callback.answer()

    text = (
        "ℹ️ <b>QuizBot Qo'llanmasi</b>\n\n"
        "<b>🎯 Qanday ishlaydi?</b>\n"
        "1. Botni /start bilan boshlang\n"
        "2. 'Viktorinani Boshlash' tugmasini bosing\n"
        "3. Savolga 4 ta variantdan birini tanlang\n"
        "4. Natijani ko'ring va keyingi savolga o'ting\n\n"
        "<b>🟢 Qiyin daraja:</b> Oson savollar\n"
        "<b>🟡 O'rta daraja:</b> O'rta savollar\n"
        "<b>🔴 Qiyin daraja:</b> Qiyin savollar\n\n"
        "<b>📊 Statistika</b>\n"
        "- Sizning to'g'ri javoblar soni\n"
        "- Foizli ko'rsatkich\n"
        "- Top 10 reyting\n\n"
        "<b>💡 Maslahat:</b>\n"
        "Har kuni savollar ko'tib o'qib, bilimingizni oshiring!"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Bosh Menyu", callback_data="main_menu")],
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


@dp.callback_query(lambda c: c.data == "main_menu")
async def main_menu(callback: types.CallbackQuery):
    """Bosh menyu"""
    await callback.answer()

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Viktorinani Boshlash", callback_data="start_quiz")],
        [InlineKeyboardButton(text="📊 Mening Natijalarim", callback_data="my_results")],
        [InlineKeyboardButton(text="🏆 Top 10 O'yinchilar", callback_data="leaderboard")],
        [InlineKeyboardButton(text="ℹ️ Yordam", callback_data="help")],
    ])

    await callback.message.edit_text(
        "🏠 <b>Bosh Menyu</b>\n\n"
        "Davom etish uchun tugmani bosing:",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@dp.callback_query(lambda c: c.data == "my_stats")
async def my_stats(callback: types.CallbackQuery):
    await my_results(callback)

async def main():
    init_db()
    conn = sqlite3.connect('quiz_bot.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM questions")
    count = cursor.fetchone()[0]
    conn.close()

    if count == 0:
        add_questions()
        print("✅ Savollar database ga qo'shildi")

    print("🤖 QuizBot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
