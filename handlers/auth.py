"""
Avtorizatsiya dekoratoru - faqat ruxsat berilgan foydalanuvchilarga ruxsat berish
"""

import logging
from functools import wraps

from telegram import Update
from telegram.ext import ContextTypes

from config import ALLOWED_USER_IDS
from services import report_service

logger = logging.getLogger(__name__)


def authorized_only(func):
    """Faqat .env da ro'yxatdagi foydalanuvchilarga ruxsat beruvchi dekorator"""

    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user = update.effective_user
        if not user:
            return

        if user.id not in ALLOWED_USER_IDS:
            logger.warning(f"Ruxsatsiz kirish: user_id={user.id}, username=@{user.username}")

            await update.effective_message.reply_text(
                "🚫 Kechirasiz, siz bu botdan foydalanish huquqiga ega emassiz.\n"
                "Murojaat uchun bot administratoriga yozing."
            )

            # Kanalga hisobot
            await report_service.report_unauthorized(context.bot, user)
            return

        return await func(update, context, *args, **kwargs)

    return wrapper
