import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from config import ADMIN_IDS, USERS_PAGE_SIZE
from database.db import (
    get_all_users, get_user, add_user, toggle_user, delete_user,
    get_stats, get_users_stats, get_logs, get_all_active_user_ids,
    add_log, get_import_tarix, is_allowed
)
from utils.keyboards import (
    admin_menu_keyboard, users_list_keyboard,
    user_detail_keyboard, confirm_keyboard
)
from utils.excel import import_excel, export_users_excel, export_yoshlar_excel

logger = logging.getLogger(__name__)

# State storage
_states = {}  # {user_id: {"action": ..., "data": ...}}


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ Sizda admin huquqi yo'q!")
        return
    
    text = (
        "⚙️ <b>Admin panel</b>\n\n"
        "Kerakli bo'limni tanlang:"
    )
    
    if update.message:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())
    else:
        await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())


async def admin_menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    text = "⚙️ <b>Admin panel</b>\n\nKerakli bo'limni tanlang:"
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())


async def admin_upload_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    _states[query.from_user.id] = {"action": "waiting_excel"}
    
    tarix = get_import_tarix()
    tarix_text = ""
    if tarix:
        tarix_text = "\n\n📋 <b>Oxirgi importlar:</b>\n"
        for t in tarix[:5]:
            tarix_text += f"  • {t['fayl_nomi']} — {t['qator_soni']} ta ({str(t['created_at'])[:16]})\n"
    
    text = (
        "📤 <b>Excel yuklash</b>\n\n"
        "Excel faylni yuboring.\n\n"
        "📌 <b>Ustunlar tartibi:</b>\n"
        "  1. № (tartib raqam)\n"
        "  2. Viloyati\n"
        "  3. Shahar/Tuman nomi\n"
        "  4. MFY nomi\n"
        "  5. FISH\n"
        "  6. Telefon raqam\n"
        "  7. Toifasi\n"
        "  8. Biriktirilgan tashkilot\n"
        "  9. Ish joyi va lavozimi\n"
        "  10. Biriktirilgan mas'ul FISH\n"
        f"{tarix_text}\n\n"
        "⚠️ <b>Diqqat:</b> Yuklash mavjud ma'lumotlarni <b>o'chirib</b> yangi ma'lumotlar bilan almashtiradi!"
    )
    
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Bekor qilish", callback_data="cancel")]])
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def handle_excel_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    state = _states.get(user_id, {})
    if state.get("action") != "waiting_excel":
        await update.message.reply_text(
            "📤 Excel yuklash uchun avval admin paneldagi "
            "<b>'Excel yuklash'</b> tugmasini bosing.",
            parse_mode=ParseMode.HTML
        )
        return
    
    msg = await update.message.reply_text("⏳ Fayl yuklanmoqda, iltimos kuting...")
    
    try:
        doc = update.message.document
        file = await context.bot.get_file(doc.file_id)
        file_path = f"/tmp/{doc.file_name}"
        await file.download_to_drive(file_path)
        
        result = import_excel(file_path, user_id, replace=True)
        
        os.remove(file_path)
        _states.pop(user_id, None)
        
        if result["success"]:
            text = (
                f"✅ <b>Import muvaffaqiyatli!</b>\n\n"
                f"📊 Yuklangan: <b>{result['imported']} ta</b> yosh\n"
                f"⏭ O'tkazib yuborilgan: <b>{result['skipped']} ta</b> satr\n\n"
                f"📁 Fayl: {doc.file_name}"
            )
            add_log(user_id, "excel_import", f"{doc.file_name}: {result['imported']} ta")
        else:
            text = f"❌ <b>Xatolik:</b>\n{result['error']}"
        
        await msg.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())
        
    except Exception as e:
        logger.error(f"Excel upload error: {e}")
        await msg.edit_text(f"❌ Xatolik yuz berdi:\n<code>{e}</code>", parse_mode=ParseMode.HTML)


async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    state = _states.get(user_id, {})
    action = state.get("action")
    text = update.message.text.strip()
    
    if action == "waiting_add_user":
        await _process_add_user(update, context, text, user_id)
    elif action == "waiting_broadcast":
        await _process_broadcast(update, context, text, user_id)
    else:
        await update.message.reply_text(
            "❓ Noma'lum buyruq.\n\n/admin — admin panelni ochish",
            parse_mode=ParseMode.HTML
        )


async def _process_add_user(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, admin_id: int):
    try:
        # Format: telegram_id [ism] yoki @username
        parts = text.split(maxsplit=1)
        tg_id_str = parts[0].lstrip("@")
        name = parts[1] if len(parts) > 1 else "Noma'lum"
        
        # ID raqam bo'lishi kerak
        tg_id = int(tg_id_str)
        
        success = add_user(tg_id, None, name, admin_id)
        _states.pop(admin_id, None)
        
        if success:
            text_reply = (
                f"✅ <b>Foydalanuvchi qo'shildi!</b>\n\n"
                f"🆔 Telegram ID: <code>{tg_id}</code>\n"
                f"👤 Ism: <b>{name}</b>"
            )
            add_log(admin_id, "user_added", f"ID: {tg_id}, Ism: {name}")
            
            # Foydalanuvchiga xabar yuborish
            try:
                await context.bot.send_message(
                    tg_id,
                    "✅ Sizga bot foydalanish ruxsati berildi!\n"
                    "/start buyrug'ini bosing.",
                )
            except Exception:
                text_reply += "\n\n⚠️ Foydalanuvchiga xabar yuborib bo'lmadi (bot bloklanmagan bo'lishi mumkin)"
        else:
            text_reply = "❌ Foydalanuvchi qo'shishda xatolik!"
        
        await update.message.reply_text(text_reply, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())
        
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\n\n"
            "To'g'ri format: <code>123456789 Ism Familiya</code>",
            parse_mode=ParseMode.HTML
        )


async def _process_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, admin_id: int):
    _states.pop(admin_id, None)
    
    user_ids = get_all_active_user_ids()
    sent = 0
    failed = 0
    
    status_msg = await update.message.reply_text(f"📢 Xabar yuborilmoqda... (0/{len(user_ids)})")
    
    for uid in user_ids:
        try:
            await context.bot.send_message(uid, text, parse_mode=ParseMode.HTML)
            sent += 1
        except Exception:
            failed += 1
        
        if (sent + failed) % 20 == 0:
            try:
                await status_msg.edit_text(f"📢 Xabar yuborilmoqda... ({sent+failed}/{len(user_ids)})")
            except Exception:
                pass
    
    add_log(admin_id, "broadcast", f"Yuborildi: {sent}, Xato: {failed}")
    
    await status_msg.edit_text(
        f"✅ <b>Broadcast tugadi!</b>\n\n"
        f"✅ Yuborildi: <b>{sent}</b>\n"
        f"❌ Xato: <b>{failed}</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_menu_keyboard()
    )


async def admin_users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    await _show_users_page(query, 0)


async def admin_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    page = int(query.data.replace("admin_users_p_", ""))
    await _show_users_page(query, page)


async def _show_users_page(query, page: int):
    users, total = get_all_users(page=page, page_size=USERS_PAGE_SIZE)
    
    ustats = get_users_stats()
    text = (
        f"👥 <b>Foydalanuvchilar</b>\n\n"
        f"Jami: <b>{ustats['total']}</b> | "
        f"✅ Faol: <b>{ustats['active']}</b> | "
        f"❌ Bloklangan: <b>{ustats['inactive']}</b>\n\n"
        f"Foydalanuvchini tanlang:"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=users_list_keyboard(users, page, total, USERS_PAGE_SIZE)
    )


async def admin_user_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    tg_id = int(query.data.replace("user_detail_", ""))
    user = get_user(tg_id)
    
    if not user:
        await query.answer("Foydalanuvchi topilmadi!", show_alert=True)
        return
    
    status = "✅ Faol" if user["is_active"] else "❌ Bloklangan"
    nomalum = "Noma'lum"
    yoq = "Yo'q"
    malum_emas = "Ma'lum emas"
    username_str = ('@' + user['username']) if user.get('username') else yoq
    last_seen_str = str(user.get('last_seen', ''))[:16] or malum_emas
    text = (
        f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n"
        f"{'─' * 28}\n"
        f"🆔 Telegram ID: <code>{user['telegram_id']}</code>\n"
        f"📛 Ism: <b>{user.get('full_name') or nomalum}</b>\n"
        f"📱 Username: {username_str}\n"
        f"📞 Telefon: {user.get('phone') or yoq}\n"
        f"📊 Holati: {status}\n"
        f"📅 Qo'shilgan: {str(user.get('added_at', ''))[:16]}\n"
        f"🕐 Oxirgi faollik: {last_seen_str}"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=user_detail_keyboard(tg_id, bool(user["is_active"]))
    )


async def admin_add_user_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    _states[query.from_user.id] = {"action": "waiting_add_user"}
    
    text = (
        "➕ <b>Foydalanuvchi qo'shish</b>\n\n"
        "Quyidagi formatda yozing:\n\n"
        "<code>TELEGRAM_ID Ism Familiya</code>\n\n"
        "Masalan:\n"
        "<code>123456789 Abdullayev Bobur</code>\n\n"
        "💡 Telegram ID ni bilish uchun foydalanuvchi @userinfobot ga yozsin"
    )
    
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Bekor qilish", callback_data="cancel")]])
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def admin_delete_user_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    _states[query.from_user.id] = {"action": "waiting_del_user"}
    
    text = (
        "🗑 <b>Foydalanuvchini o'chirish</b>\n\n"
        "Foydalanuvchilar ro'yxatidan tanlang:"
    )
    
    users, total = get_all_users(page=0, page_size=USERS_PAGE_SIZE)
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=users_list_keyboard(users, 0, total, USERS_PAGE_SIZE)
    )


async def admin_toggle_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    tg_id = int(query.data.replace("toggle_user_", ""))
    new_status = toggle_user(tg_id)
    
    status_text = "✅ faollashtirildi" if new_status else "❌ bloklandi"
    add_log(query.from_user.id, "toggle_user", f"ID {tg_id}: {status_text}")
    
    await query.answer(f"Foydalanuvchi {status_text}!", show_alert=True)
    
    # Detail sahifani yangilash
    user = get_user(tg_id)
    if user:
        status = "✅ Faol" if user["is_active"] else "❌ Bloklangan"
        nomalum = "Noma'lum"
        yoq = "Yo'q"
        username_str = ('@' + user['username']) if user.get('username') else yoq
        text = (
            f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n"
            f"{'─' * 28}\n"
            f"🆔 Telegram ID: <code>{user['telegram_id']}</code>\n"
            f"📛 Ism: <b>{user.get('full_name') or nomalum}</b>\n"
            f"📱 Username: {username_str}\n"
            f"📊 Holati: {status}\n"
            f"📅 Qo'shilgan: {str(user.get('added_at', ''))[:16]}"
        )
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=user_detail_keyboard(tg_id, bool(user["is_active"]))
        )


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    stats = get_stats()
    ustats = get_users_stats()
    tarix = get_import_tarix()
    
    text = (
        f"📊 <b>Admin statistikasi</b>\n"
        f"{'═' * 30}\n\n"
        f"👥 <b>Yoshlar:</b>\n"
        f"  • Jami: <b>{stats['total']}</b> nafar\n"
        f"  • Viloyatlar: <b>{stats['viloyatlar_soni']}</b> ta\n"
        f"  • Tumanlar: <b>{stats['tumanlar_soni']}</b> ta\n\n"
        f"🔐 <b>Foydalanuvchilar:</b>\n"
        f"  • Jami: <b>{ustats['total']}</b>\n"
        f"  • Faol: <b>{ustats['active']}</b>\n"
        f"  • Bloklangan: <b>{ustats['inactive']}</b>\n\n"
    )
    
    if stats["toifalar"]:
        text += f"🏷 <b>Toifalar:</b>\n"
        for t in stats["toifalar"]:
            text += f"  • {t['toifa']}: <b>{t['n']}</b> ta\n"
    
    if tarix:
        text += f"\n📁 <b>Oxirgi import:</b>\n"
        last = tarix[0]
        text += f"  {last['fayl_nomi']} — {last['qator_soni']} ta ({str(last['created_at'])[:16]})\n"
    
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Ortga", callback_data="admin_menu")]])
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def admin_clear_db(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    stats = get_stats()
    text = (
        f"⚠️ <b>Diqqat!</b>\n\n"
        f"Bazada hozir <b>{stats['total']} ta</b> yosh ma'lumoti bor.\n\n"
        f"Hammasini o'chirishni tasdiqlaysizmi?\n"
        f"Bu amalni ortga qaytarib bo'lmaydi!"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=confirm_keyboard("confirm_clear")
    )


async def admin_clear_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    from database.db import clear_yoshlar
    clear_yoshlar()
    add_log(query.from_user.id, "clear_db", "Baza tozalandi")
    
    await query.edit_message_text(
        "✅ <b>Baza muvaffaqiyatli tozalandi!</b>\n\n"
        "Yangi ma'lumot yuklash uchun Excel yuklash tugmasini bosing.",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_menu_keyboard()
    )


async def admin_export_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    msg = await query.edit_message_text("⏳ Fayl tayyorlanmoqda...")
    
    users, total = get_all_users(page=0, page_size=10000)
    file_path = export_users_excel(users)
    
    add_log(query.from_user.id, "export_users", f"{total} ta foydalanuvchi")
    
    with open(file_path, "rb") as f:
        await context.bot.send_document(
            query.from_user.id,
            document=f,
            filename="foydalanuvchilar.xlsx",
            caption=f"👥 Foydalanuvchilar ro'yxati\nJami: {total} ta"
        )
    
    await msg.edit_text(
        f"✅ Foydalanuvchilar eksport qilindi ({total} ta)",
        reply_markup=admin_menu_keyboard()
    )


async def admin_export_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    stats = get_stats()
    msg = await query.edit_message_text("⏳ Fayl tayyorlanmoqda...")
    
    file_path = export_yoshlar_excel()
    add_log(query.from_user.id, "export_data", f"{stats['total']} ta yosh")
    
    with open(file_path, "rb") as f:
        await context.bot.send_document(
            query.from_user.id,
            document=f,
            filename="yoshlar_malumotlar.xlsx",
            caption=f"📊 Yoshlar ma'lumotlari\nJami: {stats['total']} ta"
        )
    
    await msg.edit_text(
        f"✅ Ma'lumotlar eksport qilindi ({stats['total']} ta)",
        reply_markup=admin_menu_keyboard()
    )


async def admin_broadcast_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    ustats = get_users_stats()
    _states[query.from_user.id] = {"action": "waiting_broadcast"}
    
    text = (
        f"📢 <b>Xabar yuborish</b>\n\n"
        f"Barcha faol foydalanuvchilarga ({ustats['active']} ta) "
        f"xabar yuboriladigan matnni kiriting:\n\n"
        f"HTML formatlash qo'llab-quvvatlanadi:\n"
        f"<code>&lt;b&gt;qalin&lt;/b&gt;</code>, <code>&lt;i&gt;kursiv&lt;/i&gt;</code>"
    )
    
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Bekor qilish", callback_data="cancel")]])
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def admin_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return
    
    logs = get_logs(limit=20)
    
    text = f"📋 <b>Oxirgi 20 ta log</b>\n{'─' * 28}\n\n"
    
    for log in logs:
        name = log.get("full_name") or log.get("username") or str(log["telegram_id"])
        text += (
            f"⏱ {str(log['created_at'])[:16]}\n"
            f"👤 {name} | 🔧 {log['action']}"
        )
        if log.get("detail"):
            text += f"\n📝 {log['detail']}"
        text += "\n\n"
    
    if not logs:
        text += "Hozircha loglar yo'q."
    
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Ortga", callback_data="admin_menu")]])
    await query.edit_message_text(text[:4000], parse_mode=ParseMode.HTML, reply_markup=kb)


async def cancel_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    _states.pop(query.from_user.id, None)
    
    text = "⚙️ <b>Admin panel</b>\n\nKerakli bo'limni tanlang:"
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=admin_menu_keyboard())