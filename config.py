"""
Konfiguratsiya moduli - barcha sozlamalar .env faylidan o'qiladi
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()

# ── Bot asosiy sozlamalari ────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
# Gemini API kaliti, eski GROQ_API_KEY o'rnatilgan bo'lsa, u ham ishlaydi
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", os.getenv("GROQ_API_KEY", ""))

# ── Ruxsat berilgan foydalanuvchilar ──────────────────────────────────────────
def _parse_ids(raw: str) -> set[int]:
    result = set()
    for part in raw.split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            result.add(int(part))
    return result

ALLOWED_USER_IDS: set[int] = _parse_ids(os.getenv("ALLOWED_USER_IDS", ""))

# ── Hisobot kanali ────────────────────────────────────────────────────────────
REPORT_CHANNEL_ID: str = os.getenv("REPORT_CHANNEL_ID", "")

# ── Fayl cheklovlari ──────────────────────────────────────────────────────────
MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "20"))
MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024

# ── Log sozlamalari ───────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

# ── Validatsiya ───────────────────────────────────────────────────────────────
def validate_config() -> None:
    errors = []
    if not BOT_TOKEN:
        errors.append("BOT_TOKEN o'rnatilmagan")
    
    # Gemini API kaliti mavjudligini tekshiramiz
    if not GEMINI_API_KEY:
        errors.append("GEMINI_API_KEY o'rnatilmagan (.env fayliga qo'shing)")
        
    if not ALLOWED_USER_IDS:
        errors.append("ALLOWED_USER_IDS bo'sh - hech kim bot ishlatib olmaydi")
    if not REPORT_CHANNEL_ID:
        errors.append("REPORT_CHANNEL_ID o'rnatilmagan")
    if errors:
        raise ValueError("Konfiguratsiya xatoliklari:\n" + "\n".join(f"  - {e}" for e in errors))