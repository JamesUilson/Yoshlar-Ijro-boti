# 🤖 Yoshlar Bot

Viloyat → Tuman → Toifa bo'yicha yoshlar ma'lumotlarini ko'rsatuvchi Telegram bot.

---

## 📦 O'rnatish

### 1. Talablar
- Python 3.10+
- pip

### 2. Paketlarni o'rnatish
```bash
pip install -r requirements.txt
```

### 3. Sozlash
`.env.example` faylini `.env` nomi bilan nusxalab oling:
```bash
cp .env.example .env
```

`.env` faylini tahrirlang:
```
BOT_TOKEN=7xxxxxxxxx:AAF...   # @BotFather dan olingan token
ADMIN_IDS=123456789            # Sizning Telegram ID ingiz
SUPPORT_USERNAME=@sizning_username
```

**Telegram ID ni bilish:** @userinfobot ga /start yozing

### 4. Botni ishga tushirish
```bash
python bot.py
```

---

## 📊 Excel fayl formati

| № | Viloyati | Shahar tuman nomi | MFY nomi | FISH | Telifon raqam | Toifasi | Biriktirilgan tashkilot | ish joyi va lavozimi | Biriktirilgan mas'ul FISh |
|---|----------|-------------------|----------|------|---------------|---------|------------------------|---------------------|--------------------------|
| 1 | Toshkent | Yunusobod tumani | Yangi hayot MFY | Karimov Bobur | +998901234567 | A toifa | ... | ... | ... |

**Majburiy ustunlar:** Viloyati, Shahar/tuman nomi, FISH, Toifasi

---

## 🗺 Bot navigatsiyasi

```
/start
  └── Ruxsat tekshiruvi
       ├── Ruxsatsiz → "Ruxsat yo'q" xabari
       └── Ruxsat bor → Viloyatlar ro'yxati
                            └── Viloyat tanlash
                                 └── Tumanlar ro'yxati
                                      └── Tuman tanlash
                                             └── Mahallalar ro'yxati
                                                  └── Toifalar ro'yxati
                                                       └── Toifa tanlash
                                                            └── Yoshlar ro'yxati (pagination)
                                                                 └── Yosh → To'liq ma'lumot
     ```

---

## ⚙️ Admin buyruqlari

- `/admin` — Admin panelni ochish

### Admin panel funksiyalari:
| Tugma | Vazifasi |
|-------|---------|
| 📤 Excel yuklash | Yangi ma'lumotlarni bazaga import qilish |
| 📥 Ma'lumot yuklab olish | Barcha ma'lumotlarni Excel ga eksport |
| 👥 Foydalanuvchilar | Ro'yxatni ko'rish, bloklash/faollashtirish |
| ➕ Foydalanuvchi qo'sh | Yangi foydalanuvchiga ruxsat berish |
| 📊 Statistika | Batafsil hisobot |
| 📋 Loglar | Faoliyat tarixi |
| 📤 F.lar eksport | Foydalanuvchilar ro'yxatini Excel ga |
| 📢 Xabar yuborish | Barcha faol foydalanuvchilarga xabar |
| 🗑 Bazani tozalash | Barcha ma'lumotlarni o'chirish |

---

## 🔧 Server da ishga tushirish (systemd)

`/etc/systemd/system/yoshlar_bot.service` fayl yarating:

```ini
[Unit]
Description=Yoshlar Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/yoshlar_bot
EnvironmentFile=/home/ubuntu/yoshlar_bot/.env
ExecStart=/usr/bin/python3 bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable yoshlar_bot
sudo systemctl start yoshlar_bot
sudo systemctl status yoshlar_bot
```

---

## 📁 Fayl tuzilmasi

```
yoshlar_bot/
├── bot.py              # Asosiy fayl
├── config.py           # Sozlamalar
├── requirements.txt    # Paketlar
├── .env                # Token va ID lar (git ga yuklamang!)
├── yoshlar.db          # SQLite baza (avtomatik yaratiladi)
├── database/
│   └── db.py           # Barcha DB operatsiyalar
├── handlers/
│   ├── user.py         # Foydalanuvchi handlerlari
│   └── admin.py        # Admin handlerlari
└── utils/
    ├── keyboards.py    # Tugmalar
    └── excel.py        # Excel import/eksport
```
