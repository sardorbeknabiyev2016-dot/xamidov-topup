from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class BuyStates(StatesGroup):
    waiting_uid = State()
    choosing_package = State()
    choosing_payment = State()
