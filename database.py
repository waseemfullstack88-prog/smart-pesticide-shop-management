import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pesticide_shop.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def initialize_database():
    conn = get_connection()
    try:
        cur = conn.cursor()

        cur.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'admin'
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS suppliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                address TEXT,
                email TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                address TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                supplier_id INTEGER,
                purchase_price REAL DEFAULT 0,
                sale_price REAL DEFAULT 0,
                quantity INTEGER DEFAULT 0,
                min_stock INTEGER DEFAULT 5,
                unit TEXT DEFAULT 'Bottle',
                expiry_date TEXT,
                description TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
            );

            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_no TEXT UNIQUE NOT NULL,
                customer_id INTEGER,
                customer_name TEXT,
                total_amount REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                sale_date TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(customer_id) REFERENCES customers(id)
            );

            CREATE TABLE IF NOT EXISTS sale_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT,
                quantity INTEGER,
                unit_price REAL,
                total_price REAL,
                FOREIGN KEY(sale_id) REFERENCES sales(id),
                FOREIGN KEY(product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS stock_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                supplier_id INTEGER,
                quantity INTEGER,
                purchase_price REAL,
                purchase_date TEXT DEFAULT (datetime('now','localtime')),
                notes TEXT,
                FOREIGN KEY(product_id) REFERENCES products(id),
                FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
            );

            CREATE TABLE IF NOT EXISTS customer_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_date TEXT DEFAULT (datetime('now','localtime')),
                notes TEXT,
                FOREIGN KEY(customer_id) REFERENCES customers(id)
            );
        """)

        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                        ("admin", "admin123", "admin"))

        cur.execute("SELECT COUNT(*) FROM products")
        if cur.fetchone()[0] == 0:
            cur.execute("INSERT INTO suppliers (name, phone, address) VALUES (?, ?, ?)",
                        ("Punjab Agri Supplies", "0300-1234567", "Lahore"))
            cur.execute("INSERT INTO suppliers (name, phone, address) VALUES (?, ?, ?)",
                        ("Green Crop Ltd", "0321-9876543", "Multan"))

            products = [
                ("Chlorpyrifos 40%", "Insecticide", 1, 450, 600, 50, 10, "Litre", "2026-12-31"),
                ("Imidacloprid 200SL", "Insecticide", 1, 800, 1100, 30, 8, "Litre", "2026-08-15"),
                ("Glyphosate 41%", "Herbicide", 2, 300, 450, 100, 15, "Litre", "2027-03-20"),
                ("Mancozeb 80%WP", "Fungicide", 2, 250, 380, 20, 5, "Kg", "2025-06-30"),
                ("Cypermethrin 10%", "Insecticide", 1, 350, 500, 60, 10, "Litre", "2027-01-10"),
            ]
            for p in products:
                cur.execute("""INSERT INTO products (name, category, supplier_id, purchase_price,
                    sale_price, quantity, min_stock, unit, expiry_date) VALUES (?,?,?,?,?,?,?,?,?)""", p)

        cur.execute("SELECT COUNT(*) FROM settings")
        if cur.fetchone()[0] == 0:
            cur.execute("INSERT INTO settings (key, value) VALUES ('shop_name', 'Smart Pesticide Shop')")
            cur.execute("INSERT INTO settings (key, value) VALUES ('shop_addr', 'Lahore, Punjab, Pakistan')")
            cur.execute("INSERT INTO settings (key, value) VALUES ('shop_phone', '0300-0000000')")

        conn.commit()
    finally:
        conn.close()

def get_setting(key, default=""):
    conn = get_connection()
    try:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default
    finally:
        conn.close()

def set_setting(key, value):
    conn = get_connection()
    try:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")
