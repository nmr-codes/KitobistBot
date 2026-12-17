from aiogram import Router

from app.handlers.admin import (
    broadcast,
    channels,
    content,
    dashboard,
    exports,
    statistics,
    users,
)
from app.middlewares.admin import AdminMiddleware


def build_admin_router() -> Router:
    """Assemble all admin routers protected by server-side AdminMiddleware."""
    admin_router = Router(name="admin")
    admin_router.message.middleware(AdminMiddleware())
    admin_router.callback_query.middleware(AdminMiddleware())

    admin_router.include_router(dashboard.router)
    admin_router.include_router(statistics.router)
    admin_router.include_router(channels.router)
    admin_router.include_router(broadcast.router)
    admin_router.include_router(exports.router)
    admin_router.include_router(content.router)
    admin_router.include_router(users.router)
    return admin_router
