# filters/level_filter.py
from aiogram.filters import BaseFilter
from aiogram.types import Message

class LevelFilter(BaseFilter):
    def __init__(self, level: str):
        self.level = level

    async def __call__(self, message: Message) -> bool:
        return message.text.lower() == self.level.lower()