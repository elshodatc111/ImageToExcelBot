"""
/start va /help buyruqlari - Gemini bepul versiya
"""

import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes
from handlers.auth import authorized_only

logger = logging.getLogger(__name__)


@authorized_only
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")],
        [InlineKeyboardButton("ℹ️ Qo'llanma", callback_data="help")],
    ])

    await update.message.reply_text(
        f"👋 Assalomu alaykum, {user.first_name}!\n\n"
        f"🤖 Men jadval rasmlarini <b>Excel faylga</b> aylantiraman.\n"
        f"🆓 <b>100% Bepul</b> — Grok AI\n"
        f"📊 Kuniga <b>1500 ta</b> jadval qayta ishlash\n\n"
        f"<b>Qanday ishlaydi?</b>\n"
        f"1️⃣ Quyidagi tugmani bosing\n"
        f"2️⃣ Jadval rasmini yuboring\n"
        f"3️⃣ Excel fayl tayyor bo'lishini kuting\n\n"
        f"⬇️ Boshlash uchun:",
        parse_mode="HTML",
        reply_markup=keyboard,
    )


@authorized_only
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")],
        [InlineKeyboardButton("ℹ️ Qo'llanma", callback_data="help")],
    ])
    await update.message.reply_text(
        "📖 <b>Bot haqida ma'lumot</b>\n\n"
        "🆓 <b>Bepul versiya</b> — Grok AI\n"
        "📊 Kunlik limit: <b>1500 ta rasm</b> (har kuni yangilanadi)\n\n"
        "<b>✅ Qabul qiladigan:</b>\n"
        "• Jadval rasmlari (PNG, JPG, JPEG, WEBP)\n"
        "• Murakkab birlashtirilgan katakchali jadvallar\n"
        "• Ranglar va formatlash bilan jadvallar\n\n"
        "<b>❌ Rad etadigan:</b>\n"
        "• Jadval bo'lmagan rasmlar\n"
        "• Sifatsiz yoki xiralashgan rasmlar\n\n"
        "<b>💡 Eng yaxshi natija uchun:</b>\n"
        "Rasmni <b>fayl sifatida</b> yuboring\n"
        "(📎 → Fayl → rasm tanlang)\n\n"
        "<b>🔑 API kalit olish:</b>\n"
        "aistudio.google.com → Get API Key\n"
        "(Bepul, karta kerak emas)",
        parse_mode="HTML",
        reply_markup=keyboard,
    )
