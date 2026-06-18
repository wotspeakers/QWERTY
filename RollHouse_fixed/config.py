import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
PAYMENTS_PROVIDER_TOKEN = os.getenv("PAYMENTS_PROVIDER_TOKEN")
DEPOSIT_AMOUNT = int(os.getenv("DEPOSIT_AMOUNT", 1000))
CURRENCY = os.getenv("CURRENCY", "RUB")
