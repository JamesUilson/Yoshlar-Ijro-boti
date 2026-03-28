import openpyxl
import logging
from database.db import insert_yoshlar_bulk, clear_yoshlar, add_import_log

logger = logging.getLogger(__name__)

EXPECTED_HEADERS = [
    "№", "Viloyati", "Shahar tuman nomi", "MFY nomi",
    "FISH", "Telifon raqam", "Toifasi",
    "Biriktirilgan tashkilot", "ish joyi va lavozimi", "Biriktirilgan mas'ul FISh"
]


def import_excel(file_path: str, admin_id: int, replace: bool = True) -> dict:
    """
    Excel faylni import qiladi.
    replace=True bo'lsa avvalgi ma'lumotlar o'chirilib yangi kiritiladi.
    """
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True)
        ws = wb.active
        
        rows_iter = ws.iter_rows(values_only=True)
        
        # Header tekshirish
        header = next(rows_iter, None)
        if header is None:
            return {"success": False, "error": "Fayl bo'sh!"}
        
        # Flexible header mapping
        header_map = {}
        for i, h in enumerate(header):
            if h:
                header_map[str(h).strip().lower()] = i
                # Also map without apostrophes for flexible matching
                header_map[str(h).strip().lower().replace("'", "").replace("’", "")] = i
        
        rows_to_insert = []
        skipped = 0
        
        for row in rows_iter:
            # Bo'sh satrlarni o'tkazib yuborish
            if not any(row):
                continue
            
            def get_val(keys):
                for k in keys:
                    idx = header_map.get(k.lower())
                    if idx is not None and idx < len(row):
                        val = row[idx]
                        return str(val).strip() if val is not None else ""
                return ""
            
            tartib = get_val(["№", "no", "tartib"])
            viloyat = get_val(["viloyati", "viloyat"])
            tuman = get_val(["shahar tuman nomi", "tuman", "shahar/tuman"])
            mfy = get_val(["mfy nomi", "mfy"])
            fish = get_val(["fish"])
            telefon = get_val(["telifon raqam", "telefon", "tel"])
            toifa = get_val(["toifasi", "toifa"])
            tashkilot = get_val(["biriktirilgan tashkilot", "tashkilot"])
            ish_joyi = get_val(["ish joyi va lavozimi", "ish joyi", "lavozim"])
            masul_fish = get_val(["biriktirilgan masul fish", "biriktirilgan mas'ul fish", "masul fish", "mas'ul fish", "masul"])
            
            # Majburiy maydonlarni tekshirish
            if not viloyat or not tuman or not toifa or not fish:
                skipped += 1
                continue
            
            rows_to_insert.append((
                tartib, viloyat, tuman, mfy, fish,
                telefon, toifa, tashkilot, ish_joyi, masul_fish
            ))
        
        wb.close()
        
        if not rows_to_insert:
            return {"success": False, "error": "Import qilinadigan ma'lumot topilmadi!"}
        
        if replace:
            clear_yoshlar()
        
        insert_yoshlar_bulk(rows_to_insert)
        
        import os
        fayl_nomi = os.path.basename(file_path)
        add_import_log(fayl_nomi, len(rows_to_insert), admin_id)
        
        return {
            "success": True,
            "imported": len(rows_to_insert),
            "skipped": skipped
        }
        
    except Exception as e:
        logger.error(f"Excel import xatosi: {e}")
        return {"success": False, "error": str(e)}


def export_users_excel(users: list) -> str:
    """Foydalanuvchilar ro'yxatini Excel ga eksport qiladi"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Foydalanuvchilar"
    
    headers = ["№", "Telegram ID", "Username", "Ism Familiya", "Telefon", "Holati", "Qo'shilgan sana"]
    
    # Header styling
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2C3E50")
    
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    
    for i, u in enumerate(users, 1):
        ws.append([
            i,
            u.get("telegram_id", ""),
            u.get("username", ""),
            u.get("full_name", ""),
            u.get("phone", ""),
            "✅ Faol" if u.get("is_active") else "❌ Bloklangan",
            str(u.get("added_at", ""))[:16]
        ])
    
    # Column widths
    col_widths = [5, 15, 20, 30, 15, 15, 20]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    
    path = "/tmp/foydalanuvchilar_export.xlsx"
    wb.save(path)
    return path


def export_yoshlar_excel() -> str:
    """Barcha yoshlar ma'lumotlarini Excel ga eksport qiladi"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from database.db import get_conn
    
    conn = get_conn()
    rows = conn.execute("SELECT * FROM yoshlar ORDER BY viloyat, tuman, toifa, fish").fetchall()
    conn.close()
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Yoshlar"
    
    headers = ["№", "Viloyati", "Shahar/Tuman", "MFY nomi", "FISH", 
               "Telefon", "Toifasi", "Biriktirilgan tashkilot", 
               "Ish joyi/Lavozimi", "Mas'ul FISH"]
    
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1A5276")
    
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    
    for i, r in enumerate(rows, 1):
        ws.append([
            i, r["viloyat"], r["tuman"], r["mfy"], r["fish"],
            r["telefon"], r["toifa"], r["tashkilot"],
            r["ish_joyi"], r["masul_fish"]
        ])
    
    path = "/tmp/yoshlar_export.xlsx"
    wb.save(path)
    return path