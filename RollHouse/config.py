import os
from dotenv import load_dotenv
from pathlib import Path

env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)


class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    ADMIN_ID = int(os.getenv('ADMIN_ID', 0))
    DB_PATH = os.getenv('DB_PATH', 'bookings.db')
    DEPOSIT_AMOUNT = int(os.getenv('DEPOSIT_AMOUNT', 500))
    MAX_BOOKINGS_PER_SLOT = int(os.getenv('MAX_BOOKINGS_PER_SLOT', 3))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '')
    WEBHOOK_URL = os.getenv('WEBHOOK_URL', '')
    PAYMENT_PROVIDER_TOKEN = os.getenv('PAYMENT_PROVIDER_TOKEN', '')

    @classmethod
    def validate(cls):
        errors = []
        if not cls.BOT_TOKEN:
            errors.append("BOT_TOKEN не найден в .env файле!")
        if not cls.ADMIN_ID:
            errors.append("ADMIN_ID не найден в .env файле!")
        if errors:
            raise ValueError(
                "❌ Ошибка конфигурации:\n" + "\n".join(errors) + "\n\nСоздайте файл .env на основе .env.example")
        return True

    @classmethod
    def get_safe_repr(cls):
        return {
            'ADMIN_ID': cls.ADMIN_ID,
            'DB_PATH': cls.DB_PATH,
            'DEPOSIT_AMOUNT': cls.DEPOSIT_AMOUNT,
            'MAX_BOOKINGS_PER_SLOT': cls.MAX_BOOKINGS_PER_SLOT,
            'DEBUG': cls.DEBUG,
            'WEBHOOK_URL': cls.WEBHOOK_URL or 'не настроен',
            'PAYMENT_PROVIDER_TOKEN': '***' if cls.PAYMENT_PROVIDER_TOKEN else 'не настроен'
        }


config = Config()
if not config.DEBUG:
    config.validate()