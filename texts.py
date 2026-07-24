from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class AdminProductStates(StatesGroup):
    waiting_name = State()
    waiting_diamonds = State()
    waiting_price = State()
    waiting_new_price = State()


class AdminBroadcastStates(StatesGroup):
    waiting_message = State()
    confirm = State()


class AdminOrderStates(StatesGroup):
    waiting_cancel_reason = State()


class AdminSettingsStates(StatesGroup):
    waiting_support_username = State()
    waiting_welcome_message = State()
