import sqlite3
from datetime import datetime, timedelta

DB_NAME = "bookings.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT,
            time TEXT,
            guests INTEGER,
            window BOOLEAN,
            paid BOOLEAN DEFAULT 0,
            deposit_paid BOOLEAN DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def add_booking(user_id, date, time, guests, window):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bookings (user_id, date, time, guests, window, paid, deposit_paid)
        VALUES (?, ?, ?, ?, ?, 0, 0)
    """, (user_id, date, time, guests, window))
    conn.commit()
    conn.close()

def get_user_bookings(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT date, time, guests, window, paid FROM bookings WHERE user_id=?", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def is_slot_available(date, time):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM bookings WHERE date=? AND time=?", (date, time))
    count = cur.fetchone()[0]
    conn.close()
    return count == 0

def get_booking_by_user_and_time(user_id, date, time):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT id FROM bookings WHERE user_id=? AND date=? AND time=?", (user_id, date, time))
    row = cur.fetchone()
    conn.close()
    return row

def mark_paid(booking_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE bookings SET paid=1, deposit_paid=1 WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()

def cancel_booking(user_id, date, time):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM bookings WHERE user_id=? AND date=? AND time=?", (user_id, date, time))
    conn.commit()
    conn.close()