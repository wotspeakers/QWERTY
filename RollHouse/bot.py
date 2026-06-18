import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from config import config
from handlers import router
from database import init_db
from middlewares import BookingAvailabilityMiddleware

logging.basicConfig(
    level=logging.INFO if not config.DEBUG else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def set_bot_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="🏠 Начать работу"),
        BotCommand(command="book", description="📅 Забронировать столик"),
        BotCommand(command="mybookings", description="📋 Мои брони"),
        BotCommand(command="cancel", description="❌ Отменить бронь"),
    ]
    await bot.set_my_commands(commands)
    logger.info("✅ Команды бота установлены")


async def main():
    try:
        config.validate()
        logger.info("✅ Конфигурация проверена успешно")
        logger.info(f"🔧 Настройки: {config.get_safe_repr()}")
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)

    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
    )

    dp = Dispatcher()
    dp.include_router(router)
    dp.message.middleware(BookingAvailabilityMiddleware())

    init_db()
    logger.info("✅ База данных инициализирована")

    await set_bot_commands(bot)
    logger.info("🚀 Бот Роллхаус запущен!")

    try:
        if config.WEBHOOK_URL:
            logger.info(f"🌐 Настройка вебхука: {config.WEBHOOK_URL}")
            await bot.set_webhook(
                url=config.WEBHOOK_URL,
                secret_token=config.WEBHOOK_SECRET
            )
            logger.info("✅ Вебхук настроен")
        else:
            logger.info("📡 Используется polling режим")
            await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        raise
    finally:
        await bot.session.close()
        logger.info("🛑 Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Необработанная ошибка: {e}")
        sys.exit(1)