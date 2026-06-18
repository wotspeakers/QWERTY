from aiogram import BaseMiddleware
from aiogram.types import Message
from typing import Callable, Dict, Any
import database

class BookingAvailabilityMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable, event: Message, data: Dict[str, Any]):
        user_id = event.from_user.id
        active = database.get_active_bookings(user_id)
        if len(active) >= 3:
            await event.answer("У вас уже есть 3 активных брони. Отмените одну, чтобы создать новую.")
            return
        return await handler(event, data)