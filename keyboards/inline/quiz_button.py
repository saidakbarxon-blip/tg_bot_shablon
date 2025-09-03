from turtle import back

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

def get_quiz_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Matematika", callback_data="quiz_math"),
                InlineKeyboardButton(text="English", callback_data="quiz_english")
            ]
        ]
    )

def get_level_keyboard(quiz_name: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Easy", callback_data=f"{quiz_name}_easy"),
                InlineKeyboardButton(text="Middle", callback_data=f"{quiz_name}_middle"),
                InlineKeyboardButton(text="Difficult", callback_data=f"{quiz_name}_difficult")
            ],
            [
                InlineKeyboardButton(text="⬅️ Orqaga", callback_data="go_back")
            ]
        ]
    )