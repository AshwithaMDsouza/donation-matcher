import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "donation.db"


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('donor','recipient','admin')),
            email TEXT UNIQUE NOT NULL,
            city TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS donations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL, item TEXT NOT NULL,
            quantity INTEGER NOT NULL, remaining INTEGER NOT NULL,
            city TEXT NOT NULL,
            status TEXT DEFAULT 'available',
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL, item TEXT NOT NULL,
            quantity INTEGER NOT NULL, remaining INTEGER NOT NULL,
            urgency INTEGER NOT NULL DEFAULT 2,
            city TEXT NOT NULL,
            status TEXT DEFAULT 'open',
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS matches(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id INTEGER NOT NULL, request_id INTEGER NOT NULL,
            qty INTEGER NOT NULL, score REAL NOT NULL,
            status TEXT DEFAULT 'suggested',
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, message TEXT NOT NULL,
            sent INTEGER DEFAULT 0,
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        """)


def q(sql, args=(), one=False):
    with conn() as c:
        rows = c.execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


def run(sql, args=()):
    with conn() as c:
        return c.execute(sql, args).lastrowid


def execute_count(sql, args=()):
    with conn() as c:
        return c.execute(sql, args).rowcount


def notify(user_id, message):
    run("INSERT INTO notifications(user_id,message) VALUES(?,?)", (user_id, message))



def add_donation(user_id, category, item, quantity):
    quantity = int(quantity)
    category = (category or "").strip()
    item = (item or "").strip()

    if quantity <= 0 or not category or not item:
        raise ValueError("Donation must have a category, item, and positive quantity.")

    u = q("SELECT city FROM users WHERE id=?", (user_id,), one=True)

    if not u:
        raise ValueError("Donor account was not found.")

    return run(
        "INSERT INTO donations(user_id,category,item,quantity,remaining,city) VALUES(?,?,?,?,?,?)",
        (user_id, category, item, quantity, quantity, u["city"])
    )


def add_request(user_id, category, item, quantity, urgency):
    quantity = int(quantity)
    category = (category or "").strip()
    item = (item or "").strip()

    if quantity <= 0 or not category or not item:
        raise ValueError("Request must have a category, item, and positive quantity.")

    u = q("SELECT city FROM users WHERE id=?", (user_id,), one=True)

    if not u:
        raise ValueError("Recipient account was not found.")

    return run(
        "INSERT INTO requests(user_id,category,item,quantity,remaining,urgency,city) VALUES(?,?,?,?,?,?,?)",
        (user_id, category, item, quantity, quantity, urgency, u["city"])
    )
)
