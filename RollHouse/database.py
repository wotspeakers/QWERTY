import sqlite3
from datetime import datetime
from config import config

def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            guests INTEGER NOT NULL,
            preference TEXT,
            deposit_paid BOOLEAN DEFAULT 0,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_booking(user_id, date, time, guests, preference):
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bookings (user_id, date, time, guests, preference)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, date, time, guests, preference))
    conn.commit()
    booking_id = cur.lastrowid
    conn.close()
    return booking_id

def get_active_bookings(user_id):
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, date, time, guests, preference, deposit_paid
        FROM bookings
        WHERE user_id = ? AND status = 'active'
        ORDER BY date, time
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def cancel_booking(booking_id, user_id):
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        UPDATE bookings SET status = 'cancelled'
        WHERE id = ? AND user_id = ?
    """, (booking_id, user_id))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0

def mark_deposit_paid(booking_id):
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        UPDATE bookings SET deposit_paid = 1
        WHERE id = ?
    """, (booking_id,))
    conn.commit()
    conn.close()

def is_time_available(date, time):
    conn = sqlite3.connect(config.DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM bookings
        WHERE date = ? AND time = ? AND status = 'active'
    """, (date, time))
    count = cur.fetchone()[0]
    conn.close()
    return count < config.MAX_BOOKINGS_PER_SLOT