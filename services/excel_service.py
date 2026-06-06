"""
Excel yaratish xizmati - jadval ma'lumotlaridan professional Excel fayl yaratish
"""

import logging
import os
import re
import tempfile
from datetime import datetime
from typing import Any, Optional

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    GradientFill,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

# ── Rang yordamchilari ────────────────────────────────────────────────────────

def _hex_to_argb(hex_color: str) -> str:
    """#RRGGBB -> FFRRGGBB"""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    return "FF" + hex_color.upper()


def _make_fill(hex_color: str) -> PatternFill:
    return PatternFill(
        start_color=_hex_to_argb(hex_color),
        end_color=_hex_to_argb(hex_color),
        fill_type="solid",
    )


def _thin_border(color: str = "000000") -> Border:
    side = Side(style="thin", color=color)
    return Border(left=side, right=side, top=side, bottom=side)


def _medium_border() -> Border:
    m = Side(style="medium", color="000000")
    t = Side(style="thin", color="000000")
    return Border(left=m, right=m, top=m, bottom=m)


# ── Asosiy Excel yaratuvchi ───────────────────────────────────────────────────

def create_excel_from_data(table_data: dict) -> str:
    """
    table_data (claude_service.extract_table_data dan kelgan) asosida
    Excel fayl yaratadi va fayl yo'lini qaytaradi.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Jadval"

    # Sahifa sozlamalari
    ws.sheet_view.showGridLines = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True

    color_scheme = table_data.get("color_scheme", {})
    header_bg = color_scheme.get("header_bg", "#1F4E79") or "#1F4E79"
    summary_bg = color_scheme.get("summary_row_bg", "#FFE699") or "#FFE699"

    current_row = 1

    # ── Sarlavha ──────────────────────────────────────────────────────────────
    title = table_data.get("title", "")
    subtitle = table_data.get("subtitle", "")
    header_info = table_data.get("header_info", "")

    columns = table_data.get("columns", [])
    # Jami ustunlar sonini hisoblash
    total_cols = _count_total_columns(columns)
    if total_cols < 2:
        total_cols = 10  # fallback

    if title:
        ws.cell(row=current_row, column=1, value=title)
        ws.merge_cells(
            start_row=current_row, start_column=1,
            end_row=current_row, end_column=total_cols
        )
        title_cell = ws.cell(row=current_row, column=1)
        title_cell.font = Font(name="Arial", bold=True, size=14, color="000000")
        title_cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        title_cell.fill = _make_fill("#DEEAF1")
        ws.row_dimensions[current_row].height = 30
        current_row += 1

    if subtitle:
        ws.cell(row=current_row, column=1, value=subtitle)
        ws.merge_cells(
            start_row=current_row, start_column=1,
            end_row=current_row, end_column=total_cols
        )
        sub_cell = ws.cell(row=current_row, column=1)
        sub_cell.font = Font(name="Arial", bold=True, size=16, color="FF0000")
        sub_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[current_row].height = 28
        current_row += 1

    if header_info:
        ws.cell(row=current_row, column=1, value=header_info)
        ws.merge_cells(
            start_row=current_row, start_column=1,
            end_row=current_row, end_column=total_cols
        )
        hi_cell = ws.cell(row=current_row, column=1)
        hi_cell.font = Font(name="Arial", size=10, color="595959")
        hi_cell.alignment = Alignment(horizontal="right", vertical="center")
        ws.row_dimensions[current_row].height = 18
        current_row += 1

    # ── Ustun sarlavhalari ────────────────────────────────────────────────────
    header_start_row = current_row
    col_idx = 1

    for col in columns:
        col_name = col.get("name", "")
        sub_cols = col.get("sub_columns", [])

        if sub_cols:
            # Birlashtirilgan sarlavha + kichik sarlavhalar
            end_col = col_idx + len(sub_cols) - 1
            ws.merge_cells(
                start_row=header_start_row, start_column=col_idx,
                end_row=header_start_row, end_column=end_col
            )
            header_cell = ws.cell(row=header_start_row, column=col_idx, value=col_name)
            _style_header_cell(header_cell, header_bg)

            for sc in sub_cols:
                sub_cell = ws.cell(row=header_start_row + 1, column=col_idx, value=sc)
                _style_header_cell(sub_cell, header_bg, size=9)
                col_idx += 1
        else:
            # Oddiy sarlavha - 2 qator balandligida
            ws.merge_cells(
                start_row=header_start_row, start_column=col_idx,
                end_row=header_start_row + 1, end_column=col_idx
            )
            header_cell = ws.cell(row=header_start_row, column=col_idx, value=col_name)
            _style_header_cell(header_cell, header_bg)
            col_idx += 1

    ws.row_dimensions[header_start_row].height = 35
    ws.row_dimensions[header_start_row + 1].height = 25
    current_row = header_start_row + 2

    # ── Ma'lumot qatorlari ────────────────────────────────────────────────────
    rows = table_data.get("rows", [])
    for row_idx, row_data in enumerate(rows):
        cells = row_data.get("cells", [])
        is_summary = row_data.get("is_summary", False)
        row_label = row_data.get("row_label", "")

        excel_row = current_row + row_idx
        ws.row_dimensions[excel_row].height = 20

        for ci, cell_value in enumerate(cells):
            cell = ws.cell(row=excel_row, column=ci + 1, value=_parse_value(cell_value))
            _style_data_cell(
                cell,
                is_summary=is_summary,
                row_even=(row_idx % 2 == 0),
                summary_bg=summary_bg,
                cell_value=str(cell_value),
            )

    # ── Birlashtirilgan hududlar ───────────────────────────────────────────────
    for region in table_data.get("merged_regions", []):
        try:
            sr = region["start_row"] + header_start_row + 2
            er = region["end_row"] + header_start_row + 2
            sc = region["start_col"] + 1
            ec = region["end_col"] + 1
            if sr != er or sc != ec:
                ws.merge_cells(
                    start_row=sr, start_column=sc,
                    end_row=er, end_column=ec
                )
        except Exception as e:
            logger.warning(f"Birlashtirish xatosi: {e}")

    # ── Ustun kengliklari ─────────────────────────────────────────────────────
    _auto_column_widths(ws, total_cols)

    # ── Muzlatish ─────────────────────────────────────────────────────────────
    freeze_row = header_start_row + 2
    ws.freeze_panes = ws.cell(row=freeze_row, column=2)

    # ── Saqlash ───────────────────────────────────────────────────────────────
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    tmp_path = os.path.join(tempfile.gettempdir(), f"jadval_{timestamp}.xlsx")
    wb.save(tmp_path)
    logger.info(f"Excel saqlandi: {tmp_path}")
    return tmp_path


# ── Yordamchi funksiyalar ─────────────────────────────────────────────────────

def _count_total_columns(columns: list) -> int:
    total = 0
    for col in columns:
        sub = col.get("sub_columns", [])
        total += max(len(sub), 1)
    return total or 1


def _style_header_cell(cell, bg_hex: str, size: int = 10):
    cell.font = Font(name="Arial", bold=True, size=size, color="FFFFFF")
    cell.fill = _make_fill(bg_hex)
    cell.alignment = Alignment(
        horizontal="center", vertical="center",
        wrap_text=True
    )
    cell.border = _thin_border("FFFFFF")


def _style_data_cell(
    cell,
    is_summary: bool,
    row_even: bool,
    summary_bg: str,
    cell_value: str = "",
):
    # Font
    font_bold = is_summary
    font_color = "000000"

    # Raqamlar uchun rang
    if re.search(r"[↑⬆🔺▲]", cell_value):
        font_color = "C00000"  # qizil - o'sish (kamayish)
    elif re.search(r"[↓⬇🔻▼]", cell_value):
        font_color = "375623"  # yashil - o'sish

    cell.font = Font(name="Arial", bold=font_bold, size=9, color=font_color)

    # Fon
    if is_summary:
        cell.fill = _make_fill(summary_bg)
    elif row_even:
        cell.fill = _make_fill("#F2F2F2")
    else:
        cell.fill = _make_fill("#FFFFFF")

    # Hizalash
    try:
        float(str(cell_value).replace(",", "").replace(" ", "").replace("↑","").replace("↓",""))
        halign = "right"
    except ValueError:
        halign = "center" if len(cell_value) < 20 else "left"

    cell.alignment = Alignment(
        horizontal=halign, vertical="center", wrap_text=True
    )
    cell.border = _thin_border("CCCCCC")


def _parse_value(val: Any) -> Any:
    """Qiymatni Excel uchun mos turga o'girish"""
    if val is None or val == "":
        return ""
    s = str(val).strip()
    # Faqat raqam bo'lsa
    clean = s.replace(",", "").replace(" ", "")
    try:
        if "." in clean:
            return float(clean)
        return int(clean)
    except ValueError:
        return s


def _auto_column_widths(ws, max_cols: int):
    """Har bir ustun kengligini avtomatik sozlash"""
    for col_idx in range(1, max_cols + 1):
        col_letter = get_column_letter(col_idx)
        max_len = 8
        for row in ws.iter_rows(min_col=col_idx, max_col=col_idx):
            for cell in row:
                if cell.value:
                    try:
                        cell_len = len(str(cell.value))
                        if cell_len > max_len:
                            max_len = cell_len
                    except Exception:
                        pass
        ws.column_dimensions[col_letter].width = min(max_len + 2, 30)
