"""
Rasm qayta ishlash handleri - Gemini AI bilan (100% bepul)
"""

import asyncio
import logging
import os
import tempfile
import time
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from config import MAX_FILE_SIZE_BYTES
from handlers.auth import authorized_only
from services import gemini_service, excel_service, report_service

logger = logging.getLogger(__name__)

# Foydalanuvchilar holati: {user_id: "waiting_image"}
user_states: dict[int, str] = {}


# ── Callback: tugma bosildi ────────────────────────────────────────────────────
@authorized_only
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")],
        [InlineKeyboardButton("ℹ️ Qo'llanma", callback_data="help")],
    ])
    if query.data == "mode_image_to_excel":
        user_states[query.from_user.id] = "waiting_image"
        await query.message.reply_text(
            "📸 <b>Jadval rasmini yuboring</b>\n\n"
            "✅ <b>Maslahat:</b> Rasmni <b>\"Fayl sifatida\"</b> yuboring\n"
            "   (Telegram → 📎 → Fayl → Rasm tanlang)\n\n"
            "Bu siqilishni oldini olib, aniqroq natija beradi.\n\n"
            "Qo'llab-quvvatlanadigan: PNG, JPG, JPEG, WEBP",
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
    elif query.data == "help":
        await query.message.reply_text(
            "📖 <b>Bot haqida ma'lumot</b>\n\n"
            "🆓 <b>100% Bepul</b> — Google Gemini AI ishlatiladi\n"
            "📊 Kuniga <b>1500 ta</b> jadval tahlil qilish mumkin\n\n"
            "<b>✅ Qabul qiladigan:</b>\n"
            "• Jadval rasmlari (PNG, JPG, WEBP)\n"
            "• Murakkab birlashtirilgan katakchali jadvallar\n"
            "• Ranglar va formatlash bilan jadvallar\n\n"
            "<b>❌ Rad etadigan:</b>\n"
            "• Jadval bo'lmagan rasmlar\n"
            "• Juda xiralashgan yoki qiyshiq rasmlar",
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )


# ── Fayl sifatida yuborilgan rasm ────────────────────────────────────────────
@authorized_only
async def document_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    doc = update.message.document
    if not doc:
        return

    mime = doc.mime_type or ""
    allowed_mimes = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")],
        [InlineKeyboardButton("ℹ️ Qo'llanma", callback_data="help")],
    ])
    if mime not in allowed_mimes:
        await update.message.reply_text(
            "❌ Faqat <b>rasm fayli</b> yuboring (PNG, JPG, WEBP).\n"
            "Avval <b>📊 Image → Excel</b> tugmasini bosing.",
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
        return

    if user_states.get(user.id) != "waiting_image":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")]])
        await update.message.reply_text("Avval quyidagi tugmani bosing:", reply_markup=kb)
        return

    await _process_image(update, context, is_document=True)


# ── Oddiy foto yuborildi ──────────────────────────────────────────────────────
@authorized_only
async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user

    if user_states.get(user.id) != "waiting_image":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")]])
        await update.message.reply_text(
            "ℹ️ Boshlash uchun tugmani bosing:\n\n"
            "💡 <i>Sifat uchun rasmni <b>fayl sifatida</b> yuboring</i>",
            reply_markup=kb, parse_mode=ParseMode.HTML,
        )
        return

    await _process_image(update, context, is_document=False)


# ── Asosiy qayta ishlash ──────────────────────────────────────────────────────
async def _process_image(update: Update, context: ContextTypes.DEFAULT_TYPE, is_document: bool) -> None:
    user = update.effective_user
    message = update.message
    start_time = time.time()

    user_states.pop(user.id, None)

    # ── Faylni yuklab olish ───────────────────────────────────────────────────
    status_msg = await message.reply_text("⏳ Rasm qabul qilindi, tayyorlanmoqda...")

    image_path = None
    excel_path = None

    try:
        if is_document:
            file_obj = message.document
            file_name = file_obj.file_name or "rasm.jpg"
            file_size = file_obj.file_size or 0
        else:
            file_obj = message.photo[-1]
            file_name = "rasm_foto.jpg"
            file_size = file_obj.file_size or 0

        if file_size > MAX_FILE_SIZE_BYTES:
            await status_msg.edit_text(
                f"❌ Fayl hajmi katta. Maksimal: {MAX_FILE_SIZE_BYTES // (1024*1024)} MB"
            )
            return

        tg_file = await context.bot.get_file(file_obj.file_id)
        suffix = _get_suffix(file_name)

        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            image_path = tmp.name

        await tg_file.download_to_drive(image_path)

    except Exception as e:
        logger.error(f"Yuklab olish xatosi: {e}")
        await status_msg.edit_text("❌ Faylni yuklab olishda xato. Qaytadan urinib ko'ring.")
        return

    # Kanalga rasm hisoboti
    await report_service.report_image_received(context.bot, user, image_path, file_name)

    try:
        # ── 1-QADAM: Jadval tekshiruvi ────────────────────────────────────────
        await status_msg.edit_text(
            "🔍 <b>Rasmda jadval tekshirilmoqda...</b>\n"
            "⏱ 5-10 sekund",
            parse_mode=ParseMode.HTML,
        )

        check = await gemini_service.check_image_has_table(image_path)

        if not check.get("has_table", False):
            reason = check.get("reason", "")
            await status_msg.edit_text(
                f"❌ <b>Rasmda jadval topilmadi</b>\n\n"
                f"Iltimos, jadval (table/grid) mavjud rasm yuboring.\n"
                f"{f'<i>Sabab: {reason}</i>' if reason else ''}",
                parse_mode=ParseMode.HTML,
            )
            await report_service.report_error(context.bot, user, "Jadval topilmadi", reason)
            _cleanup(image_path)
            return

        if check.get("quality") == "poor":
            reason = check.get("reason", "")
            await status_msg.edit_text(
                f"⚠️ <b>Rasm sifati past</b>\n\n"
                f"Ma'lumotlarni aniq o'qib bo'lmayapti.\n"
                f"Iltimos, <b>aniq va sifatli</b> rasm yuboring.\n"
                f"{f'<i>Sabab: {reason}</i>' if reason else ''}",
                parse_mode=ParseMode.HTML,
            )
            await report_service.report_error(context.bot, user, "Sifatsiz rasm", reason)
            _cleanup(image_path)
            return

        # ── 2-QADAM: Ma'lumotlarni ajratish ──────────────────────────────────
        await status_msg.edit_text(
            "📖 <b>Jadval ma'lumotlari o'qilmoqda...</b>\n"
            "⏱ Taxminiy vaqt: 15-30 sekund\n\n"
            "⚙️ Gemini AI ishlamoqda...",
            parse_mode=ParseMode.HTML,
        )

        # Progress yangilovchi
        progress_task = asyncio.create_task(_progress_updater(status_msg, start_time))

        try:
            table_data = await gemini_service.extract_table_data(image_path)
        finally:
            progress_task.cancel()
            try:
                await progress_task
            except asyncio.CancelledError:
                pass

        if "error" in table_data:
            await status_msg.edit_text(
                "⚠️ Jadval ma'lumotlarini to'liq o'qib bo'lmadi.\n"
                "Sifatliroq rasm bilan qaytadan urinib ko'ring."
            )
            await report_service.report_error(context.bot, user, "Ma'lumot ajratish xatosi", table_data.get("error", ""))
            _cleanup(image_path)
            return

        # ── 3-QADAM: Excel yaratish ───────────────────────────────────────────
        await status_msg.edit_text(
            "⚙️ <b>Excel fayl tayyorlanmoqda...</b>\n"
            "🏁 Deyarli tayyor!",
            parse_mode=ParseMode.HTML,
        )

        excel_path = excel_service.create_excel_from_data(table_data)
        elapsed = time.time() - start_time

        # ── 4-QADAM: Yuborish ─────────────────────────────────────────────────
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        excel_filename = f"jadval_{timestamp}.xlsx"

        with open(excel_path, "rb") as xls:
            await message.reply_document(
                document=xls,
                filename=excel_filename,
                caption=(
                    f"✅ <b>Excel fayl tayyor!</b>\n"
                    f"⏱ Ishlash vaqti: {elapsed:.1f} sekund\n"
                    f"🆓 Powered by Google Gemini (Bepul)\n\n"
                    f"Yana jadval aylantirish uchun /start bosing."
                ),
                parse_mode=ParseMode.HTML,
            )

        await status_msg.delete()

        # Kanalga hisobot
        await report_service.report_excel_created(context.bot, user, excel_path, elapsed)

    except Exception as e:
        logger.error(f"Qayta ishlash xatosi: {e}", exc_info=True)
        await status_msg.edit_text(
            "❌ Kutilmagan xato yuz berdi.\n"
            "Iltimos, qaytadan urinib ko'ring."
        )
        await report_service.report_error(context.bot, user, "Umumiy xato", str(e))

    finally:
        _cleanup(image_path, excel_path)


# ── Progress yangilovchi ──────────────────────────────────────────────────────
async def _progress_updater(status_msg, start_time: float) -> None:
    messages = [
        "📖 <b>Jadval ma'lumotlari o'qilmoqda...</b>\n⏱ ~25 sekund qoldi\n\n🤖 Gemini AI ishlamoqda...",
        "📖 <b>Ustunlar tahlil qilinmoqda...</b>\n⏱ ~20 sekund qoldi\n\n🤖 Gemini AI ishlamoqda...",
        "📊 <b>Qatorlar qayta ishlanmoqda...</b>\n⏱ ~15 sekund qoldi\n\n🤖 Gemini AI ishlamoqda...",
        "🔢 <b>Sonlar va ma'lumotlar tekshirilmoqda...</b>\n⏱ ~10 sekund qoldi\n\n🤖 Gemini AI ishlamoqda...",
        "✏️ <b>Jadval strukturasi aniqlanmoqda...</b>\n⏱ ~5 sekund qoldi\n\n🤖 Gemini AI ishlamoqda...",
    ]
    for msg in messages:
        await asyncio.sleep(5)
        try:
            await status_msg.edit_text(msg, parse_mode=ParseMode.HTML)
        except Exception:
            pass


# ── Noto'g'ri xabar ───────────────────────────────────────────────────────────
@authorized_only
async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("📊 Image → Excel", callback_data="mode_image_to_excel")]])
    await update.message.reply_text(
        "ℹ️ Men faqat jadval rasmlarini Excel ga aylantiraman.\n"
        "Boshlash uchun tugmani bosing:",
        reply_markup=kb,
    )


# ── Yordamchi ─────────────────────────────────────────────────────────────────
def _get_suffix(filename: str) -> str:
    ext = os.path.splitext(filename)[-1].lower()
    return ext if ext in {".jpg", ".jpeg", ".png", ".gif", ".webp"} else ".jpg"


def _cleanup(*paths) -> None:
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception as e:
            logger.warning(f"O'chirishda xato: {e}")
