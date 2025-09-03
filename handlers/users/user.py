from aiogram import Router


user_router = Router()

@user_router.message()
async def some_user_handler(message):
    await message.answer("User router ishlayapti")