from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import PAGE_SIZE


def viloyatlar_keyboard(viloyatlar: list) -> InlineKeyboardMarkup:
    buttons = []
    for v in viloyatlar:
        safe = v.replace(" ", "_")[:30]
        buttons.append([InlineKeyboardButton(f"🏙 {v}", callback_data=f"vil_{safe}")])
    buttons.append([
        InlineKeyboardButton("📊 Statistika", callback_data="stats"),
    ])
    return InlineKeyboardMarkup(buttons)


def tumanlar_keyboard(tumanlar: list, viloyat: str) -> InlineKeyboardMarkup:
    vil_safe = viloyat.replace(" ", "_")[:25]
    buttons = []
    for t in tumanlar:
        safe = t.replace(" ", "_")[:30]
        buttons.append([InlineKeyboardButton(f"📍 {t}", callback_data=f"tum_{vil_safe}|{safe}")])
    buttons.append([InlineKeyboardButton("◀️ Ortga", callback_data="back_vil")])
    return InlineKeyboardMarkup(buttons)


def toifalar_keyboard(toifalar: list, viloyat: str, tuman: str) -> InlineKeyboardMarkup:
    vil_safe = viloyat.replace(" ", "_")[:20]
    tum_safe = tuman.replace(" ", "_")[:20]
    buttons = []
    for t in toifalar:
        safe = t.replace(" ", "_")[:25]
        buttons.append([InlineKeyboardButton(f"🏷 {t}", callback_data=f"toi_{vil_safe}|{tum_safe}|{safe}")])
    buttons.append([InlineKeyboardButton("◀️ Ortga", callback_data=f"back_tum_{vil_safe}")])
    return InlineKeyboardMarkup(buttons)


def yoshlar_keyboard(yoshlar: list, viloyat: str, tuman: str, toifa: str, page: int = 0) -> InlineKeyboardMarkup:
    vil_safe = viloyat.replace(" ", "_")[:15]
    tum_safe = tuman.replace(" ", "_")[:15]
    toi_safe = toifa.replace(" ", "_")[:15]
    
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    page_yoshlar = yoshlar[start:end]
    
    buttons = []
    for y in page_yoshlar:
        name = y["fish"][:35]
        buttons.append([InlineKeyboardButton(
            f"👤 {name}",
            callback_data=f"detail_{y['id']}"
        )])
    
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(
            "⬅️", callback_data=f"yosh_{vil_safe}|{tum_safe}|{toi_safe}|{page-1}"
        ))
    
    total_pages = (len(yoshlar) + PAGE_SIZE - 1) // PAGE_SIZE
    if total_pages > 1:
        nav_buttons.append(InlineKeyboardButton(
            f"📄 {page+1}/{total_pages}", callback_data="noop"
        ))
    
    if end < len(yoshlar):
        nav_buttons.append(InlineKeyboardButton(
            "➡️", callback_data=f"yosh_{vil_safe}|{tum_safe}|{toi_safe}|{page+1}"
        ))
    
    if nav_buttons:
        buttons.append(nav_buttons)
    
    buttons.append([
        InlineKeyboardButton("◀️ Toifalar", callback_data=f"back_toi_{vil_safe}|{tum_safe}"),
        InlineKeyboardButton("🏠 Bosh menyu", callback_data="main_menu")
    ])
    
    return InlineKeyboardMarkup(buttons)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 Qidirish", callback_data="back_vil")],
        [InlineKeyboardButton("📊 Statistika", callback_data="stats")],
    ])


def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📤 Excel yuklash", callback_data="admin_upload"),
            InlineKeyboardButton("📥 Ma'lumot yuklab olish", callback_data="admin_export_data"),
        ],
        [
            InlineKeyboardButton("👥 Foydalanuvchilar", callback_data="admin_users"),
            InlineKeyboardButton("➕ Foydalanuvchi qo'sh", callback_data="admin_add_user"),
        ],
        [
            InlineKeyboardButton("📊 Statistika", callback_data="admin_stats"),
            InlineKeyboardButton("📋 Loglar", callback_data="admin_logs"),
        ],
        [
            InlineKeyboardButton("📤 F.lar eksport", callback_data="admin_export_users"),
            InlineKeyboardButton("📢 Xabar yuborish", callback_data="admin_broadcast"),
        ],
        [InlineKeyboardButton("🗑 Bazani tozalash", callback_data="admin_clear_db")],
        [InlineKeyboardButton("◀️ Chiqish", callback_data="main_menu")],
    ])


def users_list_keyboard(users: list, page: int, total: int, page_size: int = 8) -> InlineKeyboardMarkup:
    buttons = []
    for u in users:
        status = "✅" if u["is_active"] else "❌"
        name = (u.get("full_name") or u.get("username") or str(u["telegram_id"]))[:25]
        buttons.append([InlineKeyboardButton(
            f"{status} {name}",
            callback_data=f"user_detail_{u['telegram_id']}"
        )])
    
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"admin_users_p_{page-1}"))
    
    total_pages = (total + page_size - 1) // page_size
    if total_pages > 1:
        nav.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="noop"))
    
    if (page + 1) * page_size < total:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"admin_users_p_{page+1}"))
    
    if nav:
        buttons.append(nav)
    
    buttons.append([
        InlineKeyboardButton("➕ Qo'shish", callback_data="admin_add_user"),
        InlineKeyboardButton("◀️ Ortga", callback_data="admin_menu"),
    ])
    return InlineKeyboardMarkup(buttons)


def user_detail_keyboard(telegram_id: int, is_active: bool) -> InlineKeyboardMarkup:
    toggle_text = "🔴 Bloklash" if is_active else "🟢 Faollashtirish"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_text, callback_data=f"toggle_user_{telegram_id}")],
        [InlineKeyboardButton("◀️ Ro'yxatga qaytish", callback_data="admin_users")],
    ])


def confirm_keyboard(confirm_cb: str, cancel_text: str = "Bekor qilish") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Ha, tasdiqlash", callback_data=confirm_cb),
            InlineKeyboardButton(f"❌ {cancel_text}", callback_data="cancel"),
        ]
    ])
