from aiogram import Router

auth_router = Router()

@auth_router.message()
async def some_auth_handler(message):
    await message.answer("Auth router ishlayapti")