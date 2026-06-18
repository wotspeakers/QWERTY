from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

guests_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1"), KeyboardButton(text="2")],
        [KeyboardButton(text="3"), KeyboardButton(text="4")],
        [KeyboardButton(text="5+")]
    ],
    resize_keyboard=True
)

preference_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Около окна"), KeyboardButton(text="В зале")]
    ],
    resize_keyboard=True
)

def get_confirm_keyboard(booking_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Подтвердить и оплатить депозит", callback_data=f"pay_{booking_id}"),
                InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_{booking_id}")
            ]
        ]
    )

def get_cancel_inline(booking_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отменить бронь", callback_data=f"cancel_{booking_id}")]
        ]
    )