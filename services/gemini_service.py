import logging
import re
import json
from pathlib import Path
from PIL import Image
import google.generativeai as genai

# config.py faylidan kalitni yuklash
from config import GEMINI_API_KEY 

logger = logging.getLogger(__name__)

genai.configure(api_key=GEMINI_API_KEY)
MODEL_NAME = "gemini-2.5-flash"


# ── 1-QADAM: RASMDA JADVAL BORLIGINI TEKSHIRISH ───────────────────────────────
async def check_image_has_table(image_path: str) -> dict:
    """
    Rasmdagi jadvalni va uning sifatini tekshirish.
    Bot jarayoni to'xtab qolmasligi va Gemini resursini tejash uchun doim True qaytaradi.
    """
    try:
        return {"has_table": True, "quality": "good", "reason": ""}
    except Exception as e:
        logger.error(f"Tekshirishda xato: {e}")
        return {"has_table": True, "quality": "good", "reason": ""}


# ── 2-QADAM: JADVALNI GEMINI ORQALI MUKAMMAL O'QISH VA PARSE QILISH ───────────
async def extract_table_data(image_path: str) -> dict:
    try:
        image = Image.open(image_path).convert("RGB")
        
        prompt = """Rasmda ko'rsatilgan jadvalni aynan shu ko'rinishda o'qib chiqing.
        Jadvalning barcha ustun nomlari, satr nomlari va katak qiymatlarini o'zgartirmang.
        Agar katak ichida o'q, qavs, plus/minus yoki boshqa format bo'lsa, xuddi shunday yozing.
        
        Faqatgina quyidagi Markdown jadval formatida javob qaytaring.
        Hech qanday qo'shimcha matn, tushuntirish yoki kirish so'zlarini yozmang.
        
        Agar jadval bo'sh kataklarga ega bo'lsa, ularni bo'sh qoldiring.
        Jadval satrlarini va ustunlarini maksimal darajada asl ko'rinishida saqlang.
        """

        model = genai.GenerativeModel(MODEL_NAME)
        response = model.generate_content([prompt, image])
        text_response = getattr(response, "text", "") or ""
        chosen_model = MODEL_NAME
        logger.info(f"✅ Muvaffaqiyatli ulandi! Ishlatilgan model: {MODEL_NAME}")

        if not text_response:
            raise RuntimeError("Gemini modelidan hech qanday matnli javob kelmadi.")

        if not isinstance(text_response, str):
            text_response = json.dumps(text_response, ensure_ascii=False)

        # Agar model javobida boshqa matn bo'lsa, birinchi markdown jadval blokini ajratib olamiz
        markdown_matches = re.findall(r"(\|.*\n(?:.*\|.*\n)+)", text_response)
        if markdown_matches:
            text_response = markdown_matches[0]

        logger.info("Gemini modelidan matnli jadval javobi olindi.")

        # Markdown jadval qatorlarini ajratib olish (ichida '|' belgisi bor qatorlar)
        lines = [line.strip() for line in text_response.split('\n') if '|' in line]
        
        # Agar jadval formati buzilgan bo'lsa yoki satrlar yetarli bo'lmasa
        if len(lines) < 2:
            logger.error(f"Model qaytargan xom javob: {text_response}")
            raise ValueError("Gemini jadval formatini to'g'ri hosil qila olmadi.")

        # Sarlavhalarni tozalab massivga yig'ish (birinchi qator)
        raw_headers = [cell.strip() for cell in lines[0].split('|')[1:-1]]
        
        # Sarlavhalar ichida chiziqchalar bo'lsa (markdown ajratuvchisi bo'lsa), keyingi qatorni ko'radi
        if all(c.startswith('-') or c == '' for c in raw_headers) or len(raw_headers) == 0:
            raw_headers = [cell.strip() for cell in lines[1].split('|')[1:-1]]
            data_start_index = 2
        else:
            data_start_index = 2 if len(lines) > 1 and all(c.startswith('-') for c in [item.strip() for item in lines[1].split('|')[1:-1] if item.strip()]) else 1

        columns_json = []
        for i, h in enumerate(raw_headers):
            columns_json.append({"id": i, "name": h, "sub_columns": []})

        rows_json = []
        # Ma'lumot qatorlarini parse qilish
        for line in lines[data_start_index:]:
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            
            # Agar chiziqli ajratuvchi qator bo'lsa yoki bo'sh bo'lsa tashlab ketadi
            if not cells or all(c.startswith('-') for c in cells if c):
                continue
                
            # Kataklar soni sarlavha soniga mos kelishini tekshirish
            if len(cells) < len(raw_headers):
                # Yetishmayotgan kataklarni bo'sh matn bilan to'ldirish
                cells.extend([""] * (len(raw_headers) - len(cells)))
            
            # 'Jami' yoki 'Hammasi' qatorini aniqlash
            is_summary = any(keyword in cells[0].lower() for keyword in ["jami", "hammasi", "total"])
            
            rows_json.append({
                "cells": cells,
                "is_summary": is_summary,
                "row_label": cells[0] if cells else ""
            })

        logger.info(f"Jadval muvaffaqiyatli o'girildi: {len(rows_json)} ta qator aniqlandi.")

        # Loyihaning Excel generator qismi kutadigan tayyor JSON obyekti
        return {
            "title": "Rasmdan olingan ma'lumotlar",
            "subtitle": f"Manba: Gemini AI ({chosen_model})",
            "header_info": "",
            "columns": columns_json,
            "rows": rows_json,
            "merged_regions": [],
            "color_scheme": {
                "header_bg": "#1F4E79",
                "summary_row_bg": "#FFE699"
            }
        }

    except Exception as e:
        logger.error(f"Gemini xizmatida xatolik: {e}")
        return {"error": f"Ma'lumotni o'qib bo'lmadi: {str(e)}"}