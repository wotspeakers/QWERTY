import sqlite3

DB_NAME = "bookings.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            guests INTEGER NOT NULL,
            window_preference TEXT NOT NULL,
            payment_status TEXT DEFAULT 'pending',
            booking_id TEXT UNIQUE NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def add_booking(user_id, date, time, guests, window_preference, booking_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bookings (user_id, date, time, guests, window_preference, booking_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, date, time, guests, window_preference, booking_id))
    conn.commit()
    conn.close()

def get_user_bookings(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT date, time, guests, window_preference, payment_status, booking_id FROM bookings WHERE user_id = ?", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def get_booking_by_id(booking_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT user_id, date, time, guests, window_preference, payment_status FROM bookings WHERE booking_id = ?", (booking_id,))
    row = cur.fetchone()
    conn.close()
    return row

def update_payment_status(booking_id, status):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE bookings SET payment_status = ? WHERE booking_id = ?", (status, booking_id))
    conn.commit()
    conn.close()

def cancel_booking(user_id, booking_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM bookings WHERE user_id = ? AND booking_id = ?", (user_id, booking_id))
    conn.commit()
    conn.close()

def get_booked_dates():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT date FROM bookings WHERE payment_status = 'paid'")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]