from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from datetime import datetime, timedelta


def get_main_menu():
    """Главное меню с Reply-кнопками"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📅 Бронирование"),
                KeyboardButton(text="📋 Мои бронирования"),
            ]
        ],
        resize_keyboard=True,
        persistent=True
    )


def get_available_dates_keyboard(booked_dates):
    today = datetime.now().date()
    dates = []
    for i in range(14):
        date = today + timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        status = "🔴" if date_str in booked_dates else "🟢"
        dates.append(
            InlineKeyboardButton(text=f"{status} {date_str}", callback_data=f"date_{date_str}")
        )

    rows = [dates[i:i + 2] for i in range(0, len(dates), 2)]
    rows.append([InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_fsm")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_time_keyboard():
    times = ["18:00", "19:00", "20:00", "21:00"]
    buttons = [[InlineKeyboardButton(text=t, callback_data=f"time_{t}")] for t in times]
    buttons.append([InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_fsm")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_guests_keyboard():
    guests = ["1", "2", "3", "4"]
    buttons = [[InlineKeyboardButton(text=g, callback_data=f"guests_{g}")] for g in guests]
    buttons.append([InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_fsm")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_window_keyboard():
    buttons = [
        [InlineKeyboardButton(text="✅ Да", callback_data="window_Да")],
        [InlineKeyboardButton(text="❌ Нет", callback_data="window_Нет")],
        [InlineKeyboardButton(text="🚫 Отменить", callback_data="cancel_fsm")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_booking_inline(booking_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Подтвердить и оплатить", callback_data=f"pay_{booking_id}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_booking")]
    ])


def share_inline_button(booking_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 Поделиться бронированием", switch_inline_query=f"booking_{booking_id}")]
    ])
