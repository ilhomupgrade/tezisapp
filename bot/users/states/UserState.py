from aiogram.fsm.state import State, StatesGroup


class UserState(StatesGroup):
    promocode_write = State()
