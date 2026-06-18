from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineQuery, InlineQueryResultArticle, InputTextMessageContent
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardRemove
import database
import keyboards
from config import config
from states import BookingFSM
from utils import validate_date, validate_time

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🍣 Добро пожаловать в **Роллхаус**!\n\n"
        "Я помогу вам забронировать столик.\n"
        "Используйте команды:\n"
        "/book — начать бронирование\n"
        "/mybookings — мои брони\n"
        "/cancel — отменить бронь\n\n"
        "Приятного вечера! 🥢"
    )


@router.message(Command("book"))
async def cmd_book(message: Message, state: FSMContext):
    await state.set_state(BookingFSM.date)
    await message.answer(
        "📅 Введите дату бронирования в формате **ГГГГ-ММ-ДД** (например, 2026-06-20):",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(BookingFSM.date)
async def process_date(message: Message, state: FSMContext):
    if not validate_date(message.text):
        await message.answer("❌ Неверный формат. Используйте ГГГГ-ММ-ДД (например, 2026-06-20).")
        return
    await state.update_data(date=message.text)
    await state.set_state(BookingFSM.time)
    await message.answer("🕒 Введите время (например, 18:00 или 19:30):")


@router.message(BookingFSM.time)
async def process_time(message: Message, state: FSMContext):
    if not validate_time(message.text):
        await message.answer("❌ Неверный формат. Используйте ЧЧ:ММ (например, 18:00).")
        return
    data = await state.get_data()
    date = data.get("date")
    if not database.is_time_available(date, message.text):
        await message.answer("⛔ Это время уже занято. Пожалуйста, выберите другое.")
        return
    await state.update_data(time=message.text)
    await state.set_state(BookingFSM.guests)
    await message.answer(
        "👥 Сколько гостей будет?",
        reply_markup=keyboards.guests_keyboard
    )


@router.message(BookingFSM.guests, F.text.in_({"1", "2", "3", "4", "5+"}))
async def process_guests(message: Message, state: FSMContext):
    guests = message.text
    if guests == "5+":
        guests = 5
    else:
        guests = int(guests)
    await state.update_data(guests=guests)
    await state.set_state(BookingFSM.preference)
    await message.answer(
        "🍽️ Где предпочитаете сидеть?",
        reply_markup=keyboards.preference_keyboard
    )


@router.message(BookingFSM.guests)
async def invalid_guests(message: Message):
    await message.answer("Пожалуйста, выберите количество гостей с помощью кнопок.")


@router.message(BookingFSM.preference, F.text.in_({"Около окна", "В зале"}))
async def process_preference(message: Message, state: FSMContext):
    await state.update_data(preference=message.text)
    data = await state.get_data()

    booking_id = database.add_booking(
        user_id=message.from_user.id,
        date=data["date"],
        time=data["time"],
        guests=data["guests"],
        preference=data["preference"]
    )

    await state.clear()

    text = (
        f"✅ Ваше бронирование в **Роллхаус**:\n"
        f"📅 Дата: {data['date']}\n"
        f"🕒 Время: {data['time']}\n"
        f"👥 Гостей: {data['guests']}\n"
        f"🍽️ Место: {data['preference']}\n\n"
        f"💳 Для подтверждения требуется депозит {config.DEPOSIT_AMOUNT} руб.\n"
        f"Нажмите кнопку ниже для оплаты."
    )
    await message.answer(
        text,
        reply_markup=keyboards.get_confirm_keyboard(booking_id)
    )


@router.message(BookingFSM.preference)
async def invalid_preference(message: Message):
    await message.answer("Пожалуйста, выберите вариант с помощью кнопок.")


@router.callback_query(F.data.startswith("pay_"))
async def process_pay(callback: CallbackQuery):
    booking_id = int(callback.data.split("_")[1])

    await callback.message.edit_text(
        "💳 Открываем форму оплаты...\n"
        "*(В реальности здесь будет счёт Telegram Payments)*\n\n"
        "После успешной оплаты бронь будет подтверждена."
    )

    database.mark_deposit_paid(booking_id)

    await callback.message.answer(
        "✅ Оплата прошла успешно! Ваше бронирование подтверждено.\n"
        "Ждём вас в **Роллхаус**! 🍣"
    )
    await callback.answer()


@router.message(Command("mybookings"))
async def cmd_mybookings(message: Message):
    bookings = database.get_active_bookings(message.from_user.id)
    if not bookings:
        await message.answer("У вас нет активных броней.")
        return

    text = "📋 Ваши активные брони в **Роллхаус**:\n\n"
    for b in bookings:
        text += (
            f"🔹 ID: {b[0]}\n"
            f"   📅 {b[1]} в {b[2]}\n"
            f"   👥 {b[3]} чел., {b[4]}\n"
            f"   💰 Депозит: {'✅ оплачен' if b[5] else '❌ не оплачен'}\n\n"
        )
    await message.answer(text)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message):
    await message.answer("Введите ID брони, которую хотите отменить (из /mybookings):")


@router.message(F.text.regexp(r"^\d+$"))
async def process_cancel_id(message: Message):
    booking_id = int(message.text)
    if database.cancel_booking(booking_id, message.from_user.id):
        await message.answer(f"✅ Бронь #{booking_id} успешно отменена.")
    else:
        await message.answer("❌ Не найдена активная бронь с таким ID или вы не являетесь её владельцем.")


@router.callback_query(F.data.startswith("cancel_"))
async def cancel_from_inline(callback: CallbackQuery):
    booking_id = int(callback.data.split("_")[1])
    if database.cancel_booking(booking_id, callback.from_user.id):
        await callback.message.edit_text(f"✅ Бронь #{booking_id} отменена.")
    else:
        await callback.message.edit_text("❌ Ошибка отмены.")
    await callback.answer()


@router.inline_query()
async def inline_share(inline_query: InlineQuery):
    user_id = inline_query.from_user.id
    bookings = database.get_active_bookings(user_id)
    if not bookings:
        return

    results = []
    for b in bookings[:5]:
        text = f"🍣 Бронь в Роллхаус!\n📅 {b[1]} в {b[2]}\n👥 {b[3]} чел."
        results.append(
            InlineQueryResultArticle(
                id=str(b[0]),
                title=f"Бронь {b[1]} {b[2]}",
                input_message_content=InputTextMessageContent(text)
            )
        )
    await inline_query.answer(results, cache_time=60)