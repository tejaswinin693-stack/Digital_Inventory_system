import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent / "inventory.db"


def get_db_connection():
    """Create and return a SQLite database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initialize database tables and seed default admin and sample stationery products."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Stationery',
            price REAL NOT NULL CHECK(price >= 0),
            stock_quantity INTEGER NOT NULL CHECK(stock_quantity >= 0),
            low_stock_threshold INTEGER NOT NULL DEFAULT 10,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL DEFAULT 'Walk-in Customer',
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_code TEXT NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            FOREIGN KEY (sale_id) REFERENCES sales (id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products (id)
        );
        """
    )

    # Seed default admin user if not present
    existing_admin = cursor.execute(
        "SELECT id FROM users WHERE username = ?", ("admin",)
    ).fetchone()
    if not existing_admin:
        cursor.execute(
            "INSERT INTO users (username, password_hash, full_name) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "Shop Administrator"),
        )

    # Seed sample stationery products if products table is empty
    product_count = cursor.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if product_count == 0:
        sample_products = [
            ("STN-101", "Classmate Ruled Notebook (200 Pages)", "Notebooks", 65.00, 45, 10),
            ("STN-102", "Reynolds Trimax Gel Pen (Blue)", "Pens & Pencils", 50.00, 60, 15),
            ("STN-103", "A4 Copier Paper Rim (500 Sheets)", "Paper", 280.00, 18, 8),
            ("STN-104", "Faber-Castell HB Pencil Box (10 pcs)", "Pens & Pencils", 75.00, 8, 10),
            ("STN-105", "Camlin Permanent Marker (Black)", "Markers", 30.00, 35, 10),
            ("STN-106", "Kangaro No.10 Stapler", "Office Supplies", 120.00, 6, 8),
            ("STN-107", "3M Post-it Sticky Notes (3x3 inch)", "Paper", 55.00, 28, 10),
            ("STN-108", "Classmate Asteroid Geometry Box", "Instruments", 185.00, 14, 5),
            ("STN-109", "Fevistik Glue Stick (15g)", "Adhesives", 40.00, 5, 10),
            ("STN-110", "Plastic Document File Folder", "Files & Folders", 35.00, 50, 12),
            ("STN-111", "Luxor Highlighter Set (5 Colors)", "Markers", 110.00, 16, 8),
            ("STN-112", "Apsara Non-Dust Eraser Pack (10 pcs)", "Pens & Pencils", 45.00, 22, 10),
        ]
        cursor.executemany(
            """
            INSERT INTO products (product_code, name, category, price, stock_quantity, low_stock_threshold)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_products,
        )

    conn.commit()
    conn.close()
