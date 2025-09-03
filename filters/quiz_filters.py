from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery

class QuizFilter(BaseFilter):
    """
    CallbackQuery filter.
    Agar callback_data 'quiz_' bilan boshlansa true qaytaradi.
    """
    def __init__(self, prefix: str = "quiz_"):
        self.prefix = prefix

    async def __call__(self, callback: CallbackQuery) -> bool:
        return callback.data and callback.data.startswith(self.prefix)