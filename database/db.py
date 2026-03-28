import sqlite3
import logging
from config import DB_PATH

logger = logging.getLogger(__name__)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    
    # Yoshlar asosiy jadvali
    c.execute("""
        CREATE TABLE IF NOT EXISTS yoshlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tartib_raqam TEXT,
            viloyat TEXT NOT NULL,
            tuman TEXT NOT NULL,
            mfy TEXT,
            fish TEXT NOT NULL,
            telefon TEXT,
            toifa TEXT NOT NULL,
            tashkilot TEXT,
            ish_joyi TEXT,
            masul_fish TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Foydalanuvchilar jadvali
    c.execute("""
        CREATE TABLE IF NOT EXISTS foydalanuvchilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            full_name TEXT,
            phone TEXT,
            is_active INTEGER DEFAULT 1,
            added_by INTEGER,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP
        )
    """)
    
    # Log jadvali
    c.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER,
            action TEXT,
            detail TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Import tarixi
    c.execute("""
        CREATE TABLE IF NOT EXISTS import_tarix (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fayl_nomi TEXT,
            qator_soni INTEGER,
            admin_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info("Database initialized")


# ============ YOSHLAR ============

def get_viloyatlar():
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT viloyat FROM yoshlar ORDER BY viloyat"
    ).fetchall()
    conn.close()
    return [r["viloyat"] for r in rows]


def get_tumanlar(viloyat: str):
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT tuman FROM yoshlar WHERE viloyat=? ORDER BY tuman",
        (viloyat,)
    ).fetchall()
    conn.close()
    return [r["tuman"] for r in rows]


def get_mfylar(viloyat: str, tuman: str):
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT COALESCE(NULLIF(TRIM(mfy),''), '(MFY belgilanmagan)') as mfy FROM yoshlar WHERE viloyat=? AND tuman=? ORDER BY mfy",
        (viloyat, tuman)
    ).fetchall()
    conn.close()
    return [r["mfy"] for r in rows]


def get_toifalar(viloyat: str, tuman: str, mfy: str = None):
    conn = get_conn()
    if mfy and mfy != "(MFY belgilanmagan)":
        rows = conn.execute(
            "SELECT DISTINCT toifa FROM yoshlar WHERE viloyat=? AND tuman=? AND TRIM(mfy)=? ORDER BY toifa",
            (viloyat, tuman, mfy)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT DISTINCT toifa FROM yoshlar WHERE viloyat=? AND tuman=? AND (mfy IS NULL OR TRIM(mfy)='') ORDER BY toifa",
            (viloyat, tuman)
        ).fetchall()
    conn.close()
    return [r["toifa"] for r in rows]


def get_yoshlar(viloyat: str, tuman: str, toifa: str, mfy: str = None):
    conn = get_conn()
    if mfy and mfy != "(MFY belgilanmagan)":
        rows = conn.execute(
            "SELECT * FROM yoshlar WHERE viloyat=? AND tuman=? AND TRIM(mfy)=? AND toifa=? ORDER BY fish",
            (viloyat, tuman, mfy, toifa)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM yoshlar WHERE viloyat=? AND tuman=? AND (mfy IS NULL OR TRIM(mfy)='') AND toifa=? ORDER BY fish",
            (viloyat, tuman, toifa)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_yosh_by_id(yosh_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM yoshlar WHERE id=?", (yosh_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) as n FROM yoshlar").fetchone()["n"]
    
    viloyatlar_soni = conn.execute(
        "SELECT COUNT(DISTINCT viloyat) as n FROM yoshlar"
    ).fetchone()["n"]
    
    tumanlar_soni = conn.execute(
        "SELECT COUNT(DISTINCT tuman) as n FROM yoshlar"
    ).fetchone()["n"]
    
    toifalar = conn.execute(
        "SELECT toifa, COUNT(*) as n FROM yoshlar GROUP BY toifa ORDER BY n DESC"
    ).fetchall()
    
    viloyatlar = conn.execute(
        "SELECT viloyat, COUNT(*) as n FROM yoshlar GROUP BY viloyat ORDER BY n DESC"
    ).fetchall()
    
    conn.close()
    return {
        "total": total,
        "viloyatlar_soni": viloyatlar_soni,
        "tumanlar_soni": tumanlar_soni,
        "toifalar": [dict(r) for r in toifalar],
        "viloyatlar": [dict(r) for r in viloyatlar]
    }


def clear_yoshlar():
    conn = get_conn()
    conn.execute("DELETE FROM yoshlar")
    conn.commit()
    conn.close()


def insert_yoshlar_bulk(rows: list):
    conn = get_conn()
    conn.executemany(
        """INSERT INTO yoshlar 
           (tartib_raqam, viloyat, tuman, mfy, fish, telefon, toifa, tashkilot, ish_joyi, masul_fish)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        rows
    )
    conn.commit()
    conn.close()


def add_import_log(fayl_nomi: str, qator_soni: int, admin_id: int):
    conn = get_conn()
    conn.execute(
        "INSERT INTO import_tarix (fayl_nomi, qator_soni, admin_id) VALUES (?,?,?)",
        (fayl_nomi, qator_soni, admin_id)
    )
    conn.commit()
    conn.close()


def get_import_tarix():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM import_tarix ORDER BY created_at DESC LIMIT 10"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ============ FOYDALANUVCHILAR ============

def is_allowed(telegram_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT is_active FROM foydalanuvchilar WHERE telegram_id=?",
        (telegram_id,)
    ).fetchone()
    conn.close()
    if row:
        return bool(row["is_active"])
    return False


def add_user(telegram_id: int, username: str, full_name: str, added_by: int, phone: str = None):
    conn = get_conn()
    try:
        conn.execute(
            """INSERT OR REPLACE INTO foydalanuvchilar 
               (telegram_id, username, full_name, phone, is_active, added_by)
               VALUES (?,?,?,?,1,?)""",
            (telegram_id, username, full_name, phone, added_by)
        )
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"add_user error: {e}")
        return False
    finally:
        conn.close()


def toggle_user(telegram_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT is_active FROM foydalanuvchilar WHERE telegram_id=?",
        (telegram_id,)
    ).fetchone()
    if row:
        new_status = 0 if row["is_active"] else 1
        conn.execute(
            "UPDATE foydalanuvchilar SET is_active=? WHERE telegram_id=?",
            (new_status, telegram_id)
        )
        conn.commit()
        conn.close()
        return bool(new_status)
    conn.close()
    return False


def delete_user(telegram_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM foydalanuvchilar WHERE telegram_id=?", (telegram_id,))
    conn.commit()
    conn.close()


def get_all_users(page: int = 0, page_size: int = 8):
    conn = get_conn()
    offset = page * page_size
    total = conn.execute("SELECT COUNT(*) as n FROM foydalanuvchilar").fetchone()["n"]
    rows = conn.execute(
        "SELECT * FROM foydalanuvchilar ORDER BY added_at DESC LIMIT ? OFFSET ?",
        (page_size, offset)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows], total


def get_user(telegram_id: int):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM foydalanuvchilar WHERE telegram_id=?",
        (telegram_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_last_seen(telegram_id: int):
    conn = get_conn()
    conn.execute(
        "UPDATE foydalanuvchilar SET last_seen=CURRENT_TIMESTAMP WHERE telegram_id=?",
        (telegram_id,)
    )
    conn.commit()
    conn.close()


def get_all_active_user_ids():
    conn = get_conn()
    rows = conn.execute(
        "SELECT telegram_id FROM foydalanuvchilar WHERE is_active=1"
    ).fetchall()
    conn.close()
    return [r["telegram_id"] for r in rows]


def get_users_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) as n FROM foydalanuvchilar").fetchone()["n"]
    active = conn.execute("SELECT COUNT(*) as n FROM foydalanuvchilar WHERE is_active=1").fetchone()["n"]
    conn.close()
    return {"total": total, "active": active, "inactive": total - active}


# ============ LOGS ============

def add_log(telegram_id: int, action: str, detail: str = ""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO logs (telegram_id, action, detail) VALUES (?,?,?)",
        (telegram_id, action, detail)
    )
    conn.commit()
    conn.close()


def get_logs(limit: int = 50):
    conn = get_conn()
    rows = conn.execute(
        """SELECT l.*, f.full_name, f.username 
           FROM logs l 
           LEFT JOIN foydalanuvchilar f ON l.telegram_id = f.telegram_id
           ORDER BY l.created_at DESC LIMIT ?""",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]