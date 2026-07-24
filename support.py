from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb, users_admin_list_kb
from app.bot.middlewares.admin import IsAdmin
from app.infrastructure.repositories.user_repo import UserRepository

router = Router(name="admin_users")
router.callback_query.filter(IsAdmin())

PAGE_SIZE = 10


@router.callback_query(F.data.startswith("admin:users:"))
async def cb_admin_users_list(callback: CallbackQuery, session: AsyncSession) -> None:
    page = int(callback.data.split(":")[2])
    users_repo = UserRepository(session)
    users = await users_repo.list_all(offset=page * PAGE_SIZE, limit=PAGE_SIZE + 1)
    has_next = len(users) > PAGE_SIZE
    users = users[:PAGE_SIZE]
    total = await users_repo.count()

    if not users and page == 0:
        await callback.message.edit_text("👥 No users yet.", reply_markup=admin_back_kb())
        await callback.answer()
        return

    await callback.message.edit_text(
        f"👥 <b>Users</b> ({total} total)",
        reply_markup=users_admin_list_kb(users, page, has_next),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:user:ban:"))
async def cb_admin_user_ban_toggle(callback: CallbackQuery, session: AsyncSession) -> None:
    user_id = int(callback.data.split(":")[3])
    users_repo = UserRepository(session)
    user = await users_repo.get_by_id(user_id)
    if not user:
        await callback.answer("User not found.", show_alert=True)
        return

    await users_repo.set_banned(user_id, not user.is_banned)
    action = "banned" if not user.is_banned else "unbanned"
    await callback.answer(f"User {action}.")

    users = await users_repo.list_all(limit=PAGE_SIZE + 1)
    has_next = len(users) > PAGE_SIZE
    users = users[:PAGE_SIZE]
    total = await users_repo.count()
    await callback.message.edit_text(
        f"👥 <b>Users</b> ({total} total)",
        reply_markup=users_admin_list_kb(users, 0, has_next),
    )
