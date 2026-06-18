import uuid
import asyncio
from aiogram import Router, F, Bot
from aiogram.types import FSInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (Message, CallbackQuery,
                           PreCheckoutQuery, LabeledPrice,
                           InlineQuery, InlineQueryResultArticle,
                           InputTextMessageContent)
from config import PAYMENTS_PROVIDER_TOKEN, DEPOSIT_AMOUNT, CURRENCY
import database
from states import BookingState
from keyboards import (
    get_available_dates_keyboard, get_time_keyboard, get_guests_keyboard,
    get_window_keyboard, confirm_booking_inline, share_inline_button
)

router = Router()


async def update_dates_message(bot: Bot, chat_id: int, message_id: int):
    while True:
        await asyncio.sleep(120)
        booked_dates = database.get_booked_dates()
        try:
            await bot.edit_message_reply_markup(
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=get_available_dates_keyboard(booked_dates)
            )
        except:
            break


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer_photo(
        photo = FSInputFile("../RollHouse_fixed/images/photo.jpg.jpg"),
        caption=(
            "🏮 *Здравствуйте! Я бот бронирования столиков ресторана ROLLHOUSE* 🏮\n\n"
            "Мы — уютное место с панорамным видом, авторской кухней и живой музыкой по пятницам.\n\n"
            "📍 *Наш адрес: ул. Мира, Д10\n\n"
            "🕒 *Режим работы:* Ежедневно с 10:00 до 23:00\n\n"
            "🍣 *Особенности:*\n"
            "• Собственная парковка\n"
            "• Детское меню и стульчики\n"
            "• WI-FI бесплатно\n"
            "• Живая музыка по пятницам и субботам\n\n"
            "📌 *Как забронировать столик:*\n"
            "1️⃣ Нажмите /book\n"
            "2️⃣ Выберите дату, время, количество гостей\n"
            "3️⃣ Внесите депозит (он вычитается из счёта)\n"
            "4️⃣ Получите подтверждение и поделитесь бронью с друзьями\n\n"
            "📋 *Другие команды:*\n"
            "🔹 /mybookings — посмотреть активные брони\n"
            "🔹 /cancel <id> — отменить бронь по ID\n\n"
            "❗️ *Важно:* депозит возвращается при отмене за 2 часа до визита.\n\n"
            "Приятного аппетита! 🍣🥢"
        ),
    )


@router.message(Command("book"))
async def cmd_book(message: Message, state: FSMContext, bot: Bot):
    await state.set_state(BookingState.waiting_for_date)
    booked_dates = database.get_booked_dates()
    msg = await message.answer(
        "📅 Выберите дату бронирования:\n\n"
        "🟢 - свободно\n"
        "🔴 - занято\n\n"
        "Даты обновляются каждые 2 минуты",
        reply_markup=get_available_dates_keyboard(booked_dates)
    )
    await state.update_data(main_message_id=msg.message_id)
    asyncio.create_task(update_dates_message(bot, message.chat.id, msg.message_id))


@router.callback_query(BookingState.waiting_for_date, F.data.startswith("date_"))
async def process_date(call: CallbackQuery, state: FSMContext):
    date_str = call.data.split("_")[1]
    booked_dates = database.get_booked_dates()

    if date_str in booked_dates:
        await call.answer("Эта дата уже занята, выберите другую", show_alert=True)
        return

    await state.update_data(date=date_str)
    await state.set_state(BookingState.waiting_for_time)
    await call.message.edit_text(
        f"📅 Выбрана дата: {date_str}\n\n⏰ Теперь выберите время:",
        reply_markup=get_time_keyboard()
    )
    await call.answer()


@router.callback_query(BookingState.waiting_for_time, F.data.startswith("time_"))
async def process_time(call: CallbackQuery, state: FSMContext):
    time_str = call.data.split("_")[1]
    await state.update_data(time=time_str)
    data = await state.get_data()
    date_str = data.get("date", "не указана")

    await state.set_state(BookingState.waiting_for_guests)
    await call.message.edit_text(
        f"📅 Дата: {date_str}\n"
        f"⏰ Время: {time_str}\n\n"
        f"👥 Теперь выберите количество гостей (1-4):",
        reply_markup=get_guests_keyboard()
    )
    await call.answer()


@router.callback_query(BookingState.waiting_for_guests, F.data.startswith("guests_"))
async def process_guests(call: CallbackQuery, state: FSMContext):
    guests_str = call.data.split("_")[1]
    await state.update_data(guests=guests_str)
    data = await state.get_data()
    date_str = data.get("date", "не указана")
    time_str = data.get("time", "не указано")

    await state.set_state(BookingState.waiting_for_window)
    await call.message.edit_text(
        f"📅 Дата: {date_str}\n"
        f"⏰ Время: {time_str}\n"
        f"👥 Гостей: {guests_str}\n\n"
        f"Хотите место у окна?",
        reply_markup=get_window_keyboard()
    )
    await call.answer()


@router.callback_query(BookingState.waiting_for_window, F.data.startswith("window_"))
async def process_window(call: CallbackQuery, state: FSMContext):
    window_str = call.data.split("_")[1]
    await state.update_data(window_preference=window_str)

    data = await state.get_data()
    booking_id = str(uuid.uuid4())[:8]

    database.add_booking(
        user_id=call.from_user.id,
        date=data['date'],
        time=data['time'],
        guests=int(data['guests']),
        window_preference=data['window_preference'],
        booking_id=booking_id
    )

    await state.clear()

    await call.message.edit_text(
        f"✅ Ваша бронь:\n\n"
        f"Дата: {data['date']}\n"
        f"Время: {data['time']}\n"
        f"Гостей: {data['guests']}\n"
        f"У окна: {data['window_preference']}\n\n"
        f"Для подтверждения требуется депозит {DEPOSIT_AMOUNT} {CURRENCY}.\n\n",
        reply_markup=confirm_booking_inline(booking_id)
    )
    await call.answer()


@router.callback_query(F.data == "cancel_fsm")
async def cancel_fsm(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("❌ Бронирование отменено. Чтобы начать заново, используйте /book")
    await call.answer()


@router.callback_query(F.data.startswith("pay_"))
async def process_payment(call: CallbackQuery, bot: Bot):
    booking_id = call.data.split("_")[1]
    booking = database.get_booking_by_id(booking_id)
    if not booking:
        await call.message.answer("❌ Бронь не найдена")
        return

    price_amount = DEPOSIT_AMOUNT * 100

    prices = [LabeledPrice(label="Депозит за столик", amount=price_amount)]

    await bot.send_invoice(
        chat_id=call.message.chat.id,
        title="Депозит ресторана",
        description=f"Бронь на {booking[1]} в {booking[2]}, {booking[3]} гостей",
        payload=booking_id,
        provider_token=PAYMENTS_PROVIDER_TOKEN,
        currency=CURRENCY,
        prices=prices,
        start_parameter=f"booking_{booking_id}",
        need_phone_number=False,
        need_email=False
    )
    await call.answer()


@router.callback_query(F.data == "cancel_booking")
async def cancel_inline_booking(call: CallbackQuery):
    await call.message.edit_text("❌ Бронирование отменено")
    await call.answer()


@router.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message):
    booking_id = message.successful_payment.invoice_payload
    database.update_payment_status(booking_id, "paid")
    await message.answer(
        f"Депозит на сумму {message.successful_payment.total_amount // 100} {message.successful_payment.currency} внесён!\n\n"
        f"✅ Бронирование подтверждено!",
        reply_markup=share_inline_button(booking_id)
    )


@router.message(Command("mybookings"))
async def my_bookings(message: Message):
    bookings = database.get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer("Нет активных броней")
        return

    text = "Ваши бронирования:\n\n"
    for b in bookings:
        status_emoji = "✅" if b[4] == "paid" else "⏳"
        text += f"{status_emoji} ID: {b[5]}\n"
        text += f"{b[0]} {b[1]}\n"
        text += f"{b[2]} чел\n"
        text += f"{b[3]}\n"
        text += f"{b[4]}\n\n"
    await message.answer(text)


@router.message(Command("cancel"))
async def cancel_command(message: Message):
    args = message.text.split()
    if len(args) < 2:
        await message.answer("❓ Пример: /cancel a1b2c3d4")
        return

    booking_id = args[1]
    database.cancel_booking(message.from_user.id, booking_id)
    await message.answer(f"❌ Бронь {booking_id} отменена")


@router.inline_query()
async def inline_share(inline_query: InlineQuery):
    query = inline_query.query
    if query.startswith("booking_"):
        booking_id = query.split("_")[1]
        booking = database.get_booking_by_id(booking_id)
        if booking:
            result = InlineQueryResultArticle(
                id=booking_id,
                title="Поделиться бронированием",
                description=f"{booking[1]} {booking[2]} | {booking[3]} гостей",
                input_message_content=InputTextMessageContent(
                    message_text=f"Бронь в ресторане\n\n"
                                 f"{booking[1]}\n"
                                 f"{booking[2]}\n"
                                 f"{booking[3]} гостей\n"
                                 f"{booking[4]}\n"
                                 f"{booking[5]}"
                )
            )
            await inline_query.answer([result], cache_time=0)