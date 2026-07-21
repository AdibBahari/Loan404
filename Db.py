import sqlite3
from datetime import datetime, timedelta
import json

conn = None
cur = None

def init_db(path="loanbot.db"):
    """اتصال به دیتابیس و ایجاد جدول‌ها در صورت عدم وجود"""
    global conn, cur
    conn = sqlite3.connect(path, check_same_thread=False)
    cur = conn.cursor()

    # جدول کاربران
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT
    )
    """)

    # جدول applications
    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        status TEXT,
        loan_type TEXT,
        data TEXT,
        registration_fee INTEGER,
        receipt_submitted_at TIMESTAMP
    )
    """)
    conn.commit()

    # بررسی وجود ستون‌ها (در صورت دیتابیس قدیمی)
    cur.execute("PRAGMA table_info(applications)")
    columns = [col[1] for col in cur.fetchall()]
    if "receipt_submitted_at" not in columns:
        cur.execute("ALTER TABLE applications ADD COLUMN receipt_submitted_at TIMESTAMP")
    if "loan_type" not in columns:
        cur.execute("ALTER TABLE applications ADD COLUMN loan_type TEXT")
    if "data" not in columns:
        cur.execute("ALTER TABLE applications ADD COLUMN data TEXT")
    if "registration_fee" not in columns:
        cur.execute("ALTER TABLE applications ADD COLUMN registration_fee INTEGER")
    conn.commit()

def add_or_update_user(user_id, username, first_name, last_name):
    """افزودن یا بروزرسانی کاربر"""
    cur.execute(
        "INSERT OR REPLACE INTO users (id, username, first_name, last_name) VALUES (?, ?, ?, ?)",
        (user_id, username, first_name, last_name)
    )
    conn.commit()

def save_application(user_id, loan_type, data_dict, registration_fee):
    """ذخیره اپلیکیشن جدید و برگشت app_id"""
    now = datetime.now(timezone.utc)
    data_json = json.dumps(data_dict, ensure_ascii=False)
    cur.execute(
        "INSERT INTO applications (user_id, status, loan_type, data, registration_fee, receipt_submitted_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, "awaiting_confirmation", loan_type, data_json, registration_fee, now)
    )
    conn.commit()
    return cur.lastrowid

def get_application(app_id):
    """گرفتن یک اپلیکیشن بر اساس id"""
    cur.execute("SELECT id, user_id, status, loan_type, data, registration_fee, receipt_submitted_at FROM applications WHERE id=?", (app_id,))
    row = cur.fetchone()
    if row:
        return {
            "id": row[0],
            "user_id": row[1],
            "status": row[2],
            "loan_type": row[3],
            "data": json.loads(row[4]) if row[4] else {},
            "registration_fee": row[5],
            "receipt_submitted_at": row[6]
        }
    return None

def set_application_status(app_id, status, tracking_code=None):
    """بروزرسانی وضعیت اپلیکیشن"""
    cur.execute(
        "UPDATE applications SET status=? WHERE id=?",
        (status, app_id)
    )
    conn.commit()

def get_expired_awaiting(hours):
    """گرفتن اپلیکیشن‌هایی که در وضعیت awaiting_confirmation مانده و منقضی شده‌اند"""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    cur.execute(
        "SELECT id FROM applications WHERE status='awaiting_confirmation' AND receipt_submitted_at <= ?",
        (cutoff,)
    )
    rows = cur.fetchall()
    return [{"id": r[0]} for r in rows]

def delete_application(app_id):
    """حذف اپلیکیشن"""
    cur.execute("DELETE FROM applications WHERE id=?", (app_id,))
    conn.commit()
