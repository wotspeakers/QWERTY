import re
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command

from config import BOT_TOKEN
from database import *
from states import Booking
from keyboards import *

router = Router()

# Вспомогательная функция для генерации дат на неделю
def get_week_dates():
    today = datetime.now()
    return [(today + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]

# /start
@router.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🍽 Добро пожаловать в RollHouse!\n"
        "Я помогу вам забронировать столик.\n\n"
        "📌 /book — начать бронирование\n"
        "📋 /mybookings — мои брони\n"
        "❌ /cancel — отменить текущее бронирование"
    )

# /book — начало FSM
@router.message(Command("book"))
async def book(message: Message, state: FSMContext):
    await state.set_state(Booking.date)
    dates = get_week_dates()
    await message.answer(
        "📅 Выберите дату (в формате ГГГГ-ММ-ДД):\n\n" + "\n".join(dates),
        reply_markup=cancel_kb()
    )

# Выбор даты
@router.message(Booking.date)
async def process_date(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Бронирование отменено.", reply_markup=None)
        return

    date_str = message.text.strip()
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except:
        await message.answer("❌ Неверный формат. Введите дату как ГГГГ-ММ-ДД", reply_markup=cancel_kb())
        return

    await state.update_data(date=date_str)
    await state.set_state(Booking.time)
    await message.answer(
        "⏰ Введите время (например, 17:00).\n"
        "Доступно с 17:00 до 23:00.\n"
        "В 20:00 — час пик (доплата 300₽).",
        reply_markup=back_cancel_kb()
    )

# Выбор времени
@router.message(Booking.time)
async def process_time(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Бронирование отменено.", reply_markup=None)
        return
    if message.text == "⬅️ Назад":
        await state.set_state(Booking.date)
        await message.answer("📅 Выберите дату заново:", reply_markup=cancel_kb())
        return

    time_str = message.text.strip()
    if not re.match(r"^(17|18|19|20|21|22|23):00$", time_str):
        await message.answer("❌ Время должно быть от 17:00 до 23:00 (например, 18:00)", reply_markup=back_cancel_kb())
        return

    data = await state.get_data()
    date_str = data.get("date")

    if not is_slot_available(date_str, time_str):
        await message.answer("❌ Это время уже занято. Выберите другое.", reply_markup=back_cancel_kb())
        return

    await state.update_data(time=time_str)
    await state.set_state(Booking.guests)
    await message.answer("👥 Сколько гостей? (от 1 до 4)", reply_markup=guests_kb())

# Количество гостей
@router.message(Booking.guests)
async def process_guests(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Бронирование отменено.", reply_markup=None)
        return
    if message.text == "⬅️ Назад":
        await state.set_state(Booking.time)
        await message.answer("⏰ Введите время заново:", reply_markup=back_cancel_kb())
        return

    try:
        guests = int(message.text)
        if guests < 1 or guests > 4:
            raise ValueError
    except:
        await message.answer("❌ Введите число от 1 до 4.", reply_markup=guests_kb())
        return

    await state.update_data(guests=guests)
    await state.set_state(Booking.window)
    await message.answer("🪟 Хотите место у окна?", reply_markup=window_kb())

# Место у окна
@router.message(Booking.window)
async def process_window(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Бронирование отменено.", reply_markup=None)
        return
    if message.text == "⬅️ Назад":
        await state.set_state(Booking.guests)
        await message.answer("👥 Сколько гостей?", reply_markup=guests_kb())
        return

    window = message.text.lower() in ["да", "yes"]
    if message.text.lower() not in ["да", "нет", "yes", "no"]:
        await message.answer("❌ Ответьте Да или Нет.", reply_markup=window_kb())
        return

    await state.update_data(window=window)
    data = await state.get_data()

    # Проверка на час пик
    is_peak = data["time"] == "20:00"
    text = f"📋 Проверьте данные:\nДата: {data['date']}\nВремя: {data['time']}\nГости: {data['guests']}\nУ окна: {'Да' if window else 'Нет'}"
    if is_peak:
        text += "\n⚠️ Час пик (20:00) — доплата 300₽"

    text += "\n\nДля подтверждения нажмите кнопку ниже."

    await state.set_state(Booking.confirm)
    await message.answer(text, reply_markup=confirm_kb())

# Подтверждение и оплата
@router.callback_query(F.data == "confirm_pay")
async def confirm_booking(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = callback.from_user.id

    # Сохраняем в БД
    add_booking(user_id, data["date"], data["time"], data["guests"], data["window"])
    booking_id = get_booking_by_user_and_time(user_id, data["date"], data["time"])[0]

    is_peak = data["time"] == "20:00"
    amount = 300 if is_peak else 0

    # Тестовая оплата
    if amount == 0:
        mark_paid(booking_id)
        await callback.message.edit_text(
            "✅ Бронирование подтверждено! Депозит не требуется.",
            reply_markup=after_pay_kb()
        )
    else:
        # Имитация оплаты
        await callback.message.edit_text(
            f"💳 Требуется депозит {amount}₽ (час пик).\n"
            "Оплатите по ссылке: https://test-pay.example.com\n\n"
            "После оплаты нажмите 'Оплачено' (симуляция)."
        )
        # В реальном проекте здесь был бы инлайн-платеж
        # Для ДЗ просто помечаем как оплачено
        mark_paid(booking_id)
        await callback.message.answer(
            "✅ Оплата прошла успешно (тестовый режим). Бронь подтверждена!",
            reply_markup=after_pay_kb()
        )

    await state.clear()

@router.callback_query(F.data == "cancel_booking")
async def cancel_booking_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Бронирование отменено.")

@router.callback_query(F.data == "main_menu")
async def main_menu(callback: CallbackQuery):
    await callback.message.edit_text("🏠 Вы в главном меню. Используйте /book для бронирования.")

# /mybookings
@router.message(Command("mybookings"))
async def my_bookings(message: Message):
    bookings = get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer("📭 У вас нет активных броней.")
        return
    text = "📋 Ваши брони:\n\n"
    for b in bookings:
        text += f"📅 {b[0]} {b[1]} | {b[2]} чел. | У окна: {'Да' if b[3] else 'Нет'} | Оплачено: {'Да' if b[4] else 'Нет'}\n"
    await message.answer(text)

# /cancel
@router.message(Command("cancel"))
async def cancel_booking_cmd(message: Message):
    # Здесь можно реализовать отмену последней брони или по дате/времени
    await message.answer("❌ Чтобы отменить бронь, напишите дату и время (например, 2026-06-16 18:00)")