import os

# Bot token - @BotFather dan oling
BOT_TOKEN = os.getenv("BOT_TOKEN", "8042553659:AAElZoJgBKYVBrVOmdGC4Qq_1_ziA6_u_EY")

# Admin Telegram ID lari (bir nechta bo'lishi mumkin)
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "2110945697").split(",")))

# Ruxsat so'rash uchun admin username
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@BaxaTech25")

# Database fayl nomi
DB_PATH = os.getenv("DB_PATH", "yoshlar.db")

# Sahifa o'lchami (pagination)
PAGE_SIZE = 10
USERS_PAGE_SIZE = 8
