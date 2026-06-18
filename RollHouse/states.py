from aiogram.fsm.state import State, StatesGroup

class BookingFSM(StatesGroup):
    date = State()
    time = State()
    guests = State()
    preference = State()