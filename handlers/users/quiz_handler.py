from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from filters.quiz_filters import QuizFilter
from handlers.users.main.start import show_main_menu
from keyboards.inline.quiz_button import get_level_keyboard
from utils.database.db import DataBase

router = Router()
db = DataBase()

# Har bir userning quiz sessioni vaqtincha xotirada saqlanadi
user_sessions = {}


# ✅ Fanni tanlash → darajalar chiqadi
@router.callback_query(QuizFilter())
async def quiz_callback_handler(callback: CallbackQuery):
    quiz_name = callback.data.split("_")[1]  # masalan: "math" yoki "english"

    await callback.message.edit_text(
        text=(
            "🎯 *Darajani tanlang!*\n\n"
            "Sizga qaysi darajadagi testlar kerak?\n"
            "👇 Quyidagilardan birini tanlang:\n"
            "• Easy 🟢\n"
            "• Middle 🟡\n"
            "• Difficult 🔴\n\n"
            "💡 Har bir daraja sizning bilim darajangizga mos keladi."
        ),
        reply_markup=get_level_keyboard(quiz_name),
        parse_mode="Markdown"
    )
    await callback.answer()


# ✅ Daraja tanlandi → 15 ta random savoldan test boshlanadi
@router.callback_query(F.data.endswith(("_easy", "_middle", "_difficult")))
async def start_quiz(callback: CallbackQuery):
    quiz_name, level = callback.data.split("_")  # masalan: "math_easy" → ["math", "easy"]

    # DB dan random 15 ta savol olish
    questions = await db.get_random_questions(quiz_name, level, limit=15)

    if not questions:
        await callback.message.answer("❌ Bu daraja uchun savollar topilmadi!")
        await callback.answer()
        return

    # Foydalanuvchi sessiyasini saqlaymiz
    user_sessions[callback.from_user.id] = {
        "quiz_name": quiz_name,
        "level": level,
        "questions": questions,
        "current_index": 0,
        "correct_answers": 0
    }

    await send_question(callback, callback.from_user.id)


# ✅ Savolni yuborish funksiyasi
async def send_question(callback: CallbackQuery, user_id: int):
    session = user_sessions[user_id]
    idx = session["current_index"]
    questions = session["questions"]

    if idx >= len(questions):  # Savollar tugasa → natijani ko‘rsatamiz
        total = len(questions)
        correct = session["correct_answers"]
        percent = round((correct / total) * 100, 1)

        await callback.message.edit_text(
            text=(
                f"✅ Test tugadi!\n\n"
                f"Sizning natijangiz: {correct}/{total} 🎯\n"
                f"Foizda: {percent}%\n\n"
                "👏 Ajoyib ish!"
            ),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="🏠 Asosiy menu", callback_data="go_back")]]
            )
        )
        user_sessions.pop(user_id, None)  # Sessionni tozalaymiz
        return

    question = questions[idx]

    text = (
        f"❓ Savol {idx + 1}/{len(questions)}\n\n"
        f"{question['text']}\n\n"
        + "\n".join([f"{chr(65+i)}) {a['text']}" for i, a in enumerate(question['answers'])])
    )

    # Javob tugmalari
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=chr(65+i),
                    callback_data=f"answer_{session['quiz_name']}_{session['level']}_{idx}_{a['id']}"
                )
            ]
            for i, a in enumerate(question['answers'])
        ]
    )

    await callback.message.edit_text(text, reply_markup=keyboard)


# ✅ Javobni tanlash → keyingi savol
@router.callback_query(F.data.startswith("answer_"))
async def process_answer(callback: CallbackQuery):
    """
    Callback format: answer_{quiz}_{level}_{q_index}_{answer_id}
    Masalan: answer_math_easy_0_12
    """
    parts = callback.data.split("_")
    user_id = callback.from_user.id
    q_index = int(parts[3])
    answer_id = int(parts[4])

    session = user_sessions.get(user_id)
    if not session:
        await callback.answer("❌ Session topilmadi. Qaytadan boshlang.")
        return

    question = session["questions"][q_index]

    # ✅ Javob to‘g‘riligini tekshirish
    chosen_answer = next((a for a in question["answers"] if a["id"] == answer_id), None)
    if chosen_answer and chosen_answer["is_correct"]:
        session["correct_answers"] += 1
        await callback.answer("✅ To‘g‘ri!")
    else:
        await callback.answer("❌ Noto‘g‘ri!")

    # Keyingi savolga o‘tamiz
    session["current_index"] += 1
    await send_question(callback, user_id)


# ✅ Orqaga qaytish → Asosiy menu
@router.callback_query(F.data == "go_back")
async def back_to_main(callback: CallbackQuery):
    await callback.message.delete()  # eski xabarni o‘chiramiz
    await show_main_menu(callback.message)
    await callback.answer()