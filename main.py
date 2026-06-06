"""
Telegram Bot - Image to Excel (Bepul versiya - Google Gemini AI)
Asosiy kirish nuqtasi
"""

import logging

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from config import BOT_TOKEN, validate_config
from handlers.image_handler import (
    button_callback,
    document_handler,
    photo_handler,
    unknown_message,
)
from handlers.start_handler import help_command, start_command
from utils.logger import setup_logging

logger = logging.getLogger(__name__)


def main() -> None:
    setup_logging()

    try:
        validate_config()
    except ValueError as e:
        logger.critical(f"Konfiguratsiya xatosi:\n{e}")
        raise SystemExit(1)

    logger.info("Bot ishga tushmoqda... (Gemini AI - Bepul rejim)")

    app = Application.builder().token(BOT_TOKEN).build()

    # Buyruqlar
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))

    # Inline tugmalar
    app.add_handler(CallbackQueryHandler(button_callback))

    # Fayllar (rasm fayl sifatida)
    app.add_handler(MessageHandler(filters.Document.IMAGE, document_handler))

    # Oddiy fotolar
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))

    # Boshqa xabarlar
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_message))

    logger.info("✅ Bot polling rejimida ishga tushdi (Gemini Free Tier)")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
