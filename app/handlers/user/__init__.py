from aiogram import Router

from app.handlers.user import (
    account,
    leaderboard,
    prizes,
    referral,
    registration,
    rules,
    start,
    subscription,
)
from app.middlewares.subscription import SubscriptionMiddleware


def build_user_router() -> Router:
    """Assemble all user-facing routers with subscription middleware."""
    user_router = Router(name="user")
    user_router.message.middleware(SubscriptionMiddleware())
    user_router.callback_query.middleware(SubscriptionMiddleware())

    user_router.include_router(start.router)
    user_router.include_router(subscription.router)
    user_router.include_router(registration.router)
    user_router.include_router(referral.router)
    user_router.include_router(prizes.router)
    user_router.include_router(account.router)
    user_router.include_router(rules.router)
    user_router.include_router(leaderboard.router)
    return user_router
