import logging
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters
)
from config import BOT_TOKEN, ADMIN_IDS
import handlers.user as user_handler
import handlers.admin as admin_handler
from database.db import init_db

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    # User commands
    app.add_handler(CommandHandler("start", user_handler.start))
    app.add_handler(CommandHandler("stats", user_handler.show_stats))
    app.add_handler(CommandHandler("admin", admin_handler.admin_menu))

    # User navigation — short callback_data patterns
    app.add_handler(CallbackQueryHandler(user_handler.viloyat_selected,    pattern=r"^V\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.tuman_selected,      pattern=r"^T\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.mfy_selected,        pattern=r"^M\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.toifa_selected,      pattern=r"^C\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.page_selected,       pattern=r"^P\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.yosh_detail,         pattern=r"^D\d+$"))
    app.add_handler(CallbackQueryHandler(user_handler.show_stats_callback, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(user_handler.back_to_viloyat,     pattern="^back_vil$"))
    app.add_handler(CallbackQueryHandler(user_handler.back_to_tuman,       pattern="^back_tum$"))
    app.add_handler(CallbackQueryHandler(user_handler.back_to_mfy,         pattern="^back_mfy$"))
    app.add_handler(CallbackQueryHandler(user_handler.back_to_toifa,       pattern="^back_toi$"))
    app.add_handler(CallbackQueryHandler(user_handler.main_menu,           pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(lambda u, c: u.callback_query.answer(), pattern="^noop$"))

    # Admin callbacks
    app.add_handler(CallbackQueryHandler(admin_handler.admin_menu_cb,         pattern="^admin_menu$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_upload_excel,    pattern="^admin_upload$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_users_list,      pattern="^admin_users$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_add_user_prompt, pattern="^admin_add_user$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_delete_user_prompt, pattern="^admin_del_user$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_toggle_user,     pattern=r"^toggle_user_\d+$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_stats,           pattern="^admin_stats$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_clear_db,        pattern="^admin_clear_db$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_clear_confirm,   pattern="^confirm_clear$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_export_users,    pattern="^admin_export_users$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_export_data,     pattern="^admin_export_data$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_broadcast_prompt, pattern="^admin_broadcast$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_logs,            pattern="^admin_logs$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_user_detail,     pattern=r"^user_detail_\d+$"))
    app.add_handler(CallbackQueryHandler(admin_handler.cancel_action,         pattern="^cancel$"))
    app.add_handler(CallbackQueryHandler(admin_handler.admin_page,            pattern=r"^admin_users_p_\d+$"))

    # File & text messages
    app.add_handler(MessageHandler(
        filters.Document.FileExtension("xlsx") & filters.ChatType.PRIVATE,
        admin_handler.handle_excel_upload
    ))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        admin_handler.handle_text_input
    ))

    logger.info("Bot ishga tushdi...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()