giyimport asyncio
from aiogram import Bot, Dispatcher
from config import TOKEN
from database import init_db
from handlers import router
from middlewares import BookingMiddleware

async def main():
    init_db()
    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    dp.message.middleware(BookingMiddleware())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())