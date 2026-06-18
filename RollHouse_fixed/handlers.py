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
    get_window_keyboard, confirm_booking_inline, share_inline_button,
    get_main_menu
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


# ─── /start ───────────────────────────────────────────────────────────────────

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer_photo(
        photo=FSInputFile("images/photo.jpg.jpg"),
        caption=(
            "🏮 *Здравствуйте! Я бот бронирования столиков ресторана ROLLHOUSE* 🏮\n\n"
            "Мы — уютное место с панорамным видом, авторской кухней и живой музыкой по пятницам.\n\n"
            "📍 *Наш адрес:* ул. Мира, Д10\n\n"
            "🕒 *Режим работы:* Ежедневно с 10:00 до 23:00\n\n"
            "🍣 *Особенности:*\n"
            "• Собственная парковка\n"
            "• Детское меню и стульчики\n"
            "• WI-FI бесплатно\n"
            "• Живая музыка по пятницам и субботам\n\n"
            "📌 *Как забронировать столик:*\n"
            "1️⃣ Нажмите «📅 Бронирование»\n"
            "2️⃣ Выберите дату, время, количество гостей\n"
            "3️⃣ Внесите депозит (он вычитается из счёта)\n"
            "4️⃣ Получите подтверждение и поделитесь бронью с друзьями\n\n"
            "❗️ *Важно:* депозит возвращается при отмене за 2 часа до визита.\n\n"
            "Приятного аппетита! 🍣🥢"
        ),
        parse_mode="Markdown",
        reply_markup=get_main_menu()
    )


# ─── Главное меню (Reply-кнопки) ──────────────────────────────────────────────

@router.message(F.text == "📅 Бронирование")
@router.message(Command("book"))
async def cmd_book(message: Message, state: FSMContext, bot: Bot):
    await state.set_state(BookingState.waiting_for_date)
    booked_dates = database.get_booked_dates()
    msg = await message.answer(
        "📅 Выберите дату бронирования:\n\n"
        "🟢 — свободно\n"
        "🔴 — занято\n\n"
        "Даты обновляются каждые 2 минуты",
        reply_markup=get_available_dates_keyboard(booked_dates)
    )
    await state.update_data(main_message_id=msg.message_id)
    asyncio.create_task(update_dates_message(bot, message.chat.id, msg.message_id))


@router.message(F.text == "📋 Мои бронирования")
@router.message(Command("mybookings"))
async def my_bookings(message: Message):
    bookings = database.get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer("У вас пока нет активных броней.\n\nНажмите «📅 Бронирование», чтобы создать.", reply_markup=get_main_menu())
        return

    text = "📋 *Ваши бронирования:*\n\n"
    for b in bookings:
        status_emoji = "✅" if b[4] == "paid" else "⏳"
        text += f"{status_emoji} *ID:* `{b[5]}`\n"
        text += f"📅 {b[0]}  ⏰ {b[1]}\n"
        text += f"👥 {b[2]} чел.  🪟 У окна: {b[3]}\n"
        status_text = "Оплачено" if b[4] == "paid" else "Ожидает оплаты"
        text += f"💳 {status_text}\n\n"

    text += "_Для отмены: /cancel <ID>_"
    await message.answer(text, parse_mode="Markdown", reply_markup=get_main_menu())


# ─── FSM: выбор даты ──────────────────────────────────────────────────────────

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
        f"📅 Дата: *{date_str}*\n\n⏰ Теперь выберите время:",
        parse_mode="Markdown",
        reply_markup=get_time_keyboard()
    )
    await call.answer()


# ─── FSM: выбор времени ───────────────────────────────────────────────────────

@router.callback_query(BookingState.waiting_for_time, F.data.startswith("time_"))
async def process_time(call: CallbackQuery, state: FSMContext):
    time_str = call.data.split("_")[1]
    data = await state.get_data()
    await state.update_data(time=time_str)
    await state.set_state(BookingState.waiting_for_guests)
    await call.message.edit_text(
        f"📅 Дата: *{data['date']}*\n"
        f"⏰ Время: *{time_str}*\n\n"
        f"👥 Выберите количество гостей (1–4):",
        parse_mode="Markdown",
        reply_markup=get_guests_keyboard()
    )
    await call.answer()


# ─── FSM: количество гостей ───────────────────────────────────────────────────

@router.callback_query(BookingState.waiting_for_guests, F.data.startswith("guests_"))
async def process_guests(call: CallbackQuery, state: FSMContext):
    guests_str = call.data.split("_")[1]
    data = await state.get_data()
    await state.update_data(guests=guests_str)
    await state.set_state(BookingState.waiting_for_window)
    await call.message.edit_text(
        f"📅 Дата: *{data['date']}*\n"
        f"⏰ Время: *{data['time']}*\n"
        f"👥 Гостей: *{guests_str}*\n\n"
        f"🪟 Хотите место у окна?",
        parse_mode="Markdown",
        reply_markup=get_window_keyboard()
    )
    await call.answer()


# ─── FSM: место у окна ────────────────────────────────────────────────────────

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
        f"✅ *Ваша бронь:*\n\n"
        f"📅 Дата: *{data['date']}*\n"
        f"⏰ Время: *{data['time']}*\n"
        f"👥 Гостей: *{data['guests']}*\n"
        f"🪟 У окна: *{data['window_preference']}*\n\n"
        f"💳 Для подтверждения требуется депозит *{DEPOSIT_AMOUNT} {CURRENCY}*\n"
        f"_(вычитается из итогового счёта)_",
        parse_mode="Markdown",
        reply_markup=confirm_booking_inline(booking_id)
    )
    await call.answer()


# ─── Отмена FSM ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "cancel_fsm")
async def cancel_fsm(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        "❌ Бронирование отменено.\n\nВоспользуйтесь кнопками меню ниже 👇"
    )
    # Отправляем отдельное сообщение с меню, т.к. edit_text не поддерживает Reply-клавиатуру
    await call.message.answer("Выберите действие:", reply_markup=get_main_menu())
    await call.answer()


# ─── Оплата ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("pay_"))
async def process_payment(call: CallbackQuery, bot: Bot):
    booking_id = call.data.split("_")[1]
    booking = database.get_booking_by_id(booking_id)
    if not booking:
        await call.message.answer("❌ Бронь не найдена", reply_markup=get_main_menu())
        return

    prices = [LabeledPrice(label="Депозит за столик", amount=DEPOSIT_AMOUNT * 100)]

    await bot.send_invoice(
        chat_id=call.message.chat.id,
        title="Депозит ресторана ROLLHOUSE",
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
    await call.message.edit_text("❌ Бронирование отменено.")
    await call.message.answer("Выберите действие:", reply_markup=get_main_menu())
    await call.answer()


@router.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message):
    booking_id = message.successful_payment.invoice_payload
    database.update_payment_status(booking_id, "paid")

    amount = message.successful_payment.total_amount // 100
    currency = message.successful_payment.currency

    # Сообщение об успешной оплате
    await message.answer(
        f"🎉 *Оплата прошла успешно!*\n\n"
        f"💳 Депозит *{amount} {currency}* внесён.\n"
        f"✅ Бронирование подтверждено!\n\n"
        f"ID брони: `{booking_id}`",
        parse_mode="Markdown",
        reply_markup=share_inline_button(booking_id)
    )

    # Возвращаем главное меню
    await message.answer(
        "Вы вернулись в главное меню 👇",
        reply_markup=get_main_menu()
    )


# ─── /cancel <id> ─────────────────────────────────────────────────────────────

@router.message(Command("cancel"))
async def cancel_command(message: Message):
    args = message.text.split()
    if len(args) < 2:
        await message.answer("❓ Укажите ID брони: /cancel a1b2c3d4", reply_markup=get_main_menu())
        return

    booking_id = args[1]
    database.cancel_booking(message.from_user.id, booking_id)
    await message.answer(f"❌ Бронь `{booking_id}` отменена.", parse_mode="Markdown", reply_markup=get_main_menu())


# ─── Inline: поделиться бронью ────────────────────────────────────────────────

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
                    message_text=(
                        f"🏮 Бронь в ресторане ROLLHOUSE\n\n"
                        f"📅 {booking[1]}\n"
                        f"⏰ {booking[2]}\n"
                        f"👥 {booking[3]} гостей\n"
                        f"🪟 У окна: {booking[4]}\n"
                        f"💳 {booking[5]}"
                    )
                )
            )
            await inline_query.answer([result], cache_time=0)
