import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from config import SUPPORT_USERNAME, ADMIN_IDS
from database.db import (
    is_allowed, get_viloyatlar, get_tumanlar, get_mfylar,
    get_toifalar, get_yoshlar, get_yosh_by_id, get_stats,
    update_last_seen, add_log
)

logger = logging.getLogger(__name__)
PAGE_SIZE = 10


async def _safe_edit(query, text, **kwargs):
    """Wrap edit_message_text to silently ignore 'Message is not modified' errors."""
    try:
        await query.edit_message_text(text, **kwargs)
    except Exception as e:
        if "not modified" not in str(e).lower():
            raise


# ── Keyboards ─────────────────────────────────────────────────────────────────

def _viloyatlar_kb(viloyatlar, is_admin=False):
    buttons = []
    if is_admin:
        buttons.append([InlineKeyboardButton("⚙️ Admin panel", callback_data="admin_menu")])
    for i, v in enumerate(viloyatlar):
        buttons.append([InlineKeyboardButton(f"🏙 {v}", callback_data=f"V{i}")])
    buttons.append([InlineKeyboardButton("📊 Statistika", callback_data="stats")])
    return InlineKeyboardMarkup(buttons)


def _tumanlar_kb(tumanlar):
    buttons = []
    for i, t in enumerate(tumanlar):
        buttons.append([InlineKeyboardButton(f"📍 {t}", callback_data=f"T{i}")])
    buttons.append([InlineKeyboardButton("◀️ Ortga", callback_data="back_vil")])
    return InlineKeyboardMarkup(buttons)


def _mfylar_kb(mfylar):
    buttons = []
    for i, m in enumerate(mfylar):
        label = m if len(m) <= 40 else m[:38] + "…"
        buttons.append([InlineKeyboardButton(f"🏘 {label}", callback_data=f"M{i}")])
    buttons.append([InlineKeyboardButton("◀️ Ortga", callback_data="back_tum")])
    return InlineKeyboardMarkup(buttons)


def _toifalar_kb(toifalar):
    buttons = []
    for i, t in enumerate(toifalar):
        label = t if len(t) <= 40 else t[:38] + "…"
        buttons.append([InlineKeyboardButton(f"🏷 {label}", callback_data=f"C{i}")])
    buttons.append([InlineKeyboardButton("◀️ Ortga", callback_data="back_mfy")])
    return InlineKeyboardMarkup(buttons)


def _yoshlar_kb(yoshlar, page):
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    buttons = []
    for y in yoshlar[start:end]:
        name = y['fish'][:40] if y['fish'] else "Noma'lum"
        buttons.append([InlineKeyboardButton(f"👤 {name}", callback_data=f"D{y['id']}")])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"P{page-1}"))
    total_pages = (len(yoshlar) + PAGE_SIZE - 1) // PAGE_SIZE
    if total_pages > 1:
        nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="noop"))
    if end < len(yoshlar):
        nav.append(InlineKeyboardButton("➡️", callback_data=f"P{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([
        InlineKeyboardButton("◀️ Toifalar", callback_data="back_toi"),
        InlineKeyboardButton("🏠 Menyu", callback_data="main_menu"),
    ])
    return InlineKeyboardMarkup(buttons)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _breadcrumb(ctx):
    parts = []
    if ctx.user_data.get("viloyat"):
        parts.append(f"🏙 {ctx.user_data['viloyat']}")
    if ctx.user_data.get("tuman"):
        parts.append(f"📍 {ctx.user_data['tuman']}")
    if ctx.user_data.get("mfy"):
        parts.append(f"🏘 {ctx.user_data['mfy']}")
    if ctx.user_data.get("toifa"):
        parts.append(f"🏷 {ctx.user_data['toifa']}")
    return " › ".join(parts)


# ── Handlers ──────────────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    update_last_seen(user.id)
    add_log(user.id, "start")

    if user.id in ADMIN_IDS:
        await show_main_menu(update, context, is_admin=True)
        return

    if not is_allowed(user.id):
        text = (
            f"👋 Salom, <b>{user.first_name}</b>!\n\n"
            f"🔒 Kechirasiz, bu botdan foydalanish uchun sizda <b>ruxsat yo'q</b>.\n\n"
            f"Agar xodim bo'lsangiz, ruxsat olish uchun:\n"
            f"👉 <b>{SUPPORT_USERNAME}</b> ga yozing"
        )
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)
        return

    await show_main_menu(update, context)


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, is_admin=False):
    user = update.effective_user
    viloyatlar = get_viloyatlar()
    context.user_data["viloyatlar"] = viloyatlar

    if not viloyatlar:
        text = (
            f"👋 Salom, <b>{user.first_name}</b>!\n\n"
            f"📭 Hozircha ma'lumotlar bazasi bo'sh.\n"
            f"Admin tomonidan ma'lumotlar yuklanishini kuting."
        )
        btns = []
        if is_admin:
            btns.append([InlineKeyboardButton("⚙️ Admin panel", callback_data="admin_menu")])
        btns.append([InlineKeyboardButton("📊 Statistika", callback_data="stats")])
        kb = InlineKeyboardMarkup(btns)
        if update.message:
            await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)
        else:
            await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    text = f"👋 Salom, <b>{user.first_name}</b>!\n\n🗺 Quyidan <b>viloyatni</b> tanlang:"
    kb = _viloyatlar_kb(viloyatlar, is_admin=is_admin)
    if update.message:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)
    else:
        await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await show_main_menu(update, context, is_admin=query.from_user.id in ADMIN_IDS)


async def viloyat_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    idx = int(query.data[1:])
    viloyatlar = context.user_data.get("viloyatlar") or get_viloyatlar()
    context.user_data["viloyatlar"] = viloyatlar
    if idx >= len(viloyatlar):
        await query.answer("Xatolik, qaytadan bosing", show_alert=True)
        return

    viloyat = viloyatlar[idx]
    context.user_data["viloyat"] = viloyat

    tumanlar = get_tumanlar(viloyat)
    context.user_data["tumanlar"] = tumanlar
    add_log(query.from_user.id, "viloyat", viloyat)

    text = f"🏙 <b>{viloyat}</b>\n\n📍 Tuman/shaharni tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_tumanlar_kb(tumanlar))


async def tuman_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    idx = int(query.data[1:])
    tumanlar = context.user_data.get("tumanlar", [])
    viloyat = context.user_data.get("viloyat", "")
    if idx >= len(tumanlar):
        await query.answer("Xatolik, qaytadan bosing", show_alert=True)
        return

    tuman = tumanlar[idx]
    context.user_data["tuman"] = tuman

    mfylar = get_mfylar(viloyat, tuman)
    context.user_data["mfylar"] = mfylar
    add_log(query.from_user.id, "tuman", f"{viloyat} > {tuman}")

    # Agar faqat bitta MFY yoki MFY yo'q bo'lsa, o'tkazib yuboramiz
    if len(mfylar) == 1:
        mfy = mfylar[0]
        context.user_data["mfy"] = mfy
        toifalar = get_toifalar(viloyat, tuman, mfy)
        context.user_data["toifalar"] = toifalar
        text = f"🏙 <b>{viloyat}</b> › 📍 <b>{tuman}</b>\n\n🏷 Toifani tanlang:"
        await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_toifalar_kb(toifalar))
    else:
        text = f"🏙 <b>{viloyat}</b> › 📍 <b>{tuman}</b>\n\n🏘 MFYni tanlang:"
        await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_mfylar_kb(mfylar))


async def mfy_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    idx = int(query.data[1:])
    mfylar = context.user_data.get("mfylar", [])
    viloyat = context.user_data.get("viloyat", "")
    tuman = context.user_data.get("tuman", "")
    if idx >= len(mfylar):
        await query.answer("Xatolik, qaytadan bosing", show_alert=True)
        return

    mfy = mfylar[idx]
    context.user_data["mfy"] = mfy

    toifalar = get_toifalar(viloyat, tuman, mfy)
    context.user_data["toifalar"] = toifalar
    add_log(query.from_user.id, "mfy", f"{tuman} > {mfy}")

    text = f"🏙 <b>{viloyat}</b> › 📍 <b>{tuman}</b> › 🏘 <b>{mfy}</b>\n\n🏷 Toifani tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_toifalar_kb(toifalar))


async def toifa_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    idx = int(query.data[1:])
    toifalar = context.user_data.get("toifalar", [])
    viloyat = context.user_data.get("viloyat", "")
    tuman = context.user_data.get("tuman", "")
    mfy = context.user_data.get("mfy", "")
    if idx >= len(toifalar):
        await query.answer("Xatolik, qaytadan bosing", show_alert=True)
        return

    toifa = toifalar[idx]
    context.user_data["toifa"] = toifa

    yoshlar = get_yoshlar(viloyat, tuman, toifa, mfy)
    context.user_data["yoshlar"] = yoshlar
    add_log(query.from_user.id, "toifa", f"{tuman} > {mfy} > {toifa}")

    if not yoshlar:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ Ortga", callback_data="back_mfy")],
            [InlineKeyboardButton("🏠 Menyu", callback_data="main_menu")],
        ])
        await query.edit_message_text(
            f"{_breadcrumb(context)}\n\n📭 Bu toifada yoshlar topilmadi.",
            parse_mode=ParseMode.HTML, reply_markup=kb
        )
        return

    text = f"{_breadcrumb(context)}\n\n👥 Jami: <b>{len(yoshlar)} nafar</b>\n\nYoshni tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_yoshlar_kb(yoshlar, 0))


async def page_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    page = int(query.data[1:])
    yoshlar = context.user_data.get("yoshlar", [])
    text = f"{_breadcrumb(context)}\n\n👥 Jami: <b>{len(yoshlar)} nafar</b>\n\nYoshni tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_yoshlar_kb(yoshlar, page))


async def yosh_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    yosh_id = int(query.data[1:])
    y = get_yosh_by_id(yosh_id)
    if not y:
        await query.answer("Ma'lumot topilmadi!", show_alert=True)
        return

    def line(emoji, label, val):
        if val and str(val).strip():
            return f"{emoji} {label}: <b>{val}</b>\n"
        return ""

    text = (
        f"👤 <b>{y['fish']}</b>\n"
        f"{'─' * 15}\n"
        + line("🏙", "Viloyat", y.get("viloyat"))
        + line("📍", "Tuman", y.get("tuman"))
        + line("🏘", "MFY", y.get("mfy"))
        + line("🏷", "Toifa", y.get("toifa"))
        + line("📞", "Telefon", y.get("telefon"))
        + line("🏢", "Biriktirilgan tashkilot", y.get("tashkilot"))
        + line("👥", "Biriktirilgan mas'ul", y.get("masul_fish"))
    )

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Ro'yxatga qaytish", callback_data="back_toi")],
        [InlineKeyboardButton("🏠 Menyu", callback_data="main_menu")],
    ])
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = get_stats()
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Bosh menyu", callback_data="main_menu")]])
    await update.message.reply_text(_format_stats(stats), parse_mode=ParseMode.HTML, reply_markup=kb)


async def show_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    stats = get_stats()
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Bosh menyu", callback_data="main_menu")]])
    await query.edit_message_text(_format_stats(stats), parse_mode=ParseMode.HTML, reply_markup=kb)


def _format_stats(stats):
    text = (
        f"📊 <b>Umumiy statistika</b>\n{'═' * 15}\n\n"
        f"👥 Jami yoshlar: <b>{stats['total']} nafar</b>\n"
        f"🏙 Viloyatlar: <b>{stats['viloyatlar_soni']} ta</b>\n"
        f"📍 Tumanlar: <b>{stats['tumanlar_soni']} ta</b>\n\n"
    )
    if stats["toifalar"]:
        text += "🏷 <b>Toifalar bo'yicha:</b>\n"
        for t in stats["toifalar"]:
            bar = "█" * min(int(t["n"] / stats["total"] * 15), 15) if stats["total"] else 0
            text += f"  • {t['toifa']}: <b>{t['n']}</b>\n"
    if stats["viloyatlar"]:
        text += "\n🗺 <b>Viloyatlar bo'yicha (top 5):</b>\n"
        for v in stats["viloyatlar"][:5]:
            text += f"  • {v['viloyat']}: <b>{v['n']}</b>\n"
    return text


# ── Back navigation ───────────────────────────────────────────────────────────

async def back_to_viloyat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await show_main_menu(update, context, is_admin=query.from_user.id in ADMIN_IDS)


async def back_to_tuman(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    viloyat = context.user_data.get("viloyat", "")
    tumanlar = context.user_data.get("tumanlar") or get_tumanlar(viloyat)
    context.user_data["tumanlar"] = tumanlar
    text = f"🏙 <b>{viloyat}</b>\n\n📍 Tuman/shaharni tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_tumanlar_kb(tumanlar))


async def back_to_mfy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    viloyat = context.user_data.get("viloyat", "")
    tuman = context.user_data.get("tuman", "")
    mfylar = context.user_data.get("mfylar") or get_mfylar(viloyat, tuman)
    context.user_data["mfylar"] = mfylar
    if len(mfylar) == 1:
        # MFY bitta bo'lsa tumanga qaytamiz
        tumanlar = context.user_data.get("tumanlar") or get_tumanlar(viloyat)
        text = f"🏙 <b>{viloyat}</b>\n\n📍 Tuman/shaharni tanlang:"
        await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_tumanlar_kb(tumanlar))
    else:
        text = f"🏙 <b>{viloyat}</b> › 📍 <b>{tuman}</b>\n\n🏘 MFYni tanlang:"
        await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_mfylar_kb(mfylar))


async def back_to_toifa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yoshlar ro'yxatidan -> Toifalar ro'yxatiga qaytish"""
    query = update.callback_query
    await query.answer()
    viloyat = context.user_data.get("viloyat", "")
    tuman = context.user_data.get("tuman", "")
    mfy = context.user_data.get("mfy", "")
    toifalar = context.user_data.get("toifalar") or get_toifalar(viloyat, tuman, mfy)
    context.user_data["toifalar"] = toifalar
    # Toifa nomini breadcrumb dan olib tashlaymiz
    context.user_data.pop("toifa", None)
    context.user_data.pop("yoshlar", None)
    text = f"🏙 <b>{viloyat}</b> › 📍 <b>{tuman}</b>"
    if mfy and mfy != "(MFY belgilanmagan)":
        text += f" › 🏘 <b>{mfy}</b>"
    text += "\n\n🏷 Toifani tanlang:"
    await _safe_edit(query, text, parse_mode=ParseMode.HTML, reply_markup=_toifalar_kb(toifalar))