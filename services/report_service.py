"""
Hisobot xizmati - har bir amal haqida kanalga xabar yuborish
"""

import logging
from datetime import datetime

from telegram import Bot, User
from telegram.constants import ParseMode

from config import REPORT_CHANNEL_ID

logger = logging.getLogger(__name__)


def _user_info(user: User) -> str:
    """Foydalanuvchi haqida to'liq ma'lumot"""
    parts = [
        f"👤 <b>Foydalanuvchi:</b>",
        f"   • ID: <code>{user.id}</code>",
        f"   • Ism: {user.first_name or '—'}",
        f"   • Familiya: {user.last_name or '—'}",
        f"   • Username: {'@' + user.username if user.username else '—'}",
        f"   • Bot: {'Ha' if user.is_bot else 'Yoq'}",
    ]
    return "\n".join(parts)


async def report_image_received(
    bot: Bot,
    user: User,
    image_path: str,
    file_name: str,
) -> None:
    """Yangi rasm qabul qilinganda kanalga xabar + rasmni yuborish"""
    if not REPORT_CHANNEL_ID:
        return

    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    caption = (
        f"📥 <b>Yangi rasm qabul qilindi</b>\n"
        f"🕐 Vaqt: {now}\n"
        f"{'─' * 30}\n"
        f"{_user_info(user)}\n"
        f"{'─' * 30}\n"
        f"📁 Fayl: <code>{file_name}</code>"
    )

    try:
        with open(image_path, "rb") as img:
            await bot.send_photo(
                chat_id=REPORT_CHANNEL_ID,
                photo=img,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
    except Exception as e:
        logger.error(f"Rasm hisobotini yuborishda xato: {e}")


async def report_excel_created(
    bot: Bot,
    user: User,
    excel_path: str,
    processing_seconds: float,
) -> None:
    """Excel tayyor bo'lganda kanalga xabar + excel faylni yuborish"""
    if not REPORT_CHANNEL_ID:
        return

    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    caption = (
        f"✅ <b>Excel fayl yaratildi</b>\n"
        f"🕐 Vaqt: {now}\n"
        f"⏱ Ishlash vaqti: {processing_seconds:.1f} sekund\n"
        f"{'─' * 30}\n"
        f"{_user_info(user)}"
    )

    try:
        with open(excel_path, "rb") as xls:
            await bot.send_document(
                chat_id=REPORT_CHANNEL_ID,
                document=xls,
                filename="jadval.xlsx",
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
    except Exception as e:
        logger.error(f"Excel hisobotini yuborishda xato: {e}")


async def report_error(
    bot: Bot,
    user: User,
    error_type: str,
    detail: str = "",
) -> None:
    """Xatolik haqida kanalga xabar"""
    if not REPORT_CHANNEL_ID:
        return

    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    text = (
        f"⚠️ <b>Xatolik: {error_type}</b>\n"
        f"🕐 Vaqt: {now}\n"
        f"{'─' * 30}\n"
        f"{_user_info(user)}\n"
        f"{'─' * 30}\n"
        f"📝 Tafsilot: {detail or '—'}"
    )

    try:
        await bot.send_message(
            chat_id=REPORT_CHANNEL_ID,
            text=text,
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        logger.error(f"Xatolik hisobotini yuborishda xato: {e}")


async def report_unauthorized(bot: Bot, user: User) -> None:
    """Ruxsatsiz kirish urinishi"""
    if not REPORT_CHANNEL_ID:
        return

    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    text = (
        f"🚫 <b>Ruxsatsiz kirish urinishi</b>\n"
        f"🕐 Vaqt: {now}\n"
        f"{'─' * 30}\n"
        f"{_user_info(user)}"
    )

    try:
        await bot.send_message(
            chat_id=REPORT_CHANNEL_ID,
            text=text,
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        logger.error(f"Ruxsatsiz kirish hisobotida xato: {e}")
