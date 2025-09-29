import sqlite3
from werkzeug.security import generate_password_hash
import os

# Define the path to your database file
DB_NAME = 'database.db'

def init_db(db_name=DB_NAME):
    """Initializes the database by creating tables if they don't exist."""
    
    # Check if the database file exists, and if so, remove it for a clean start
    # You should remove this line in a production environment!
    if os.path.exists(db_name):
        os.remove(db_name) 

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # --- 1. USERS Table ---
    # Stores user account information.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            is_admin BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # --- 2. BOOKS Table ---
    # Stores book details, including the dynamic rating.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            genre TEXT,
            description TEXT,
            price REAL NOT NULL,
            rating REAL DEFAULT 0.0,
            stock INTEGER DEFAULT 10,
            image_url TEXT
        )
    """)

    # --- 3. REVIEWS Table ---
    # Stores user-submitted ratings and comments for books.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (book_id) REFERENCES books (id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE (book_id, user_id) -- Ensures a user can only review a book once
        )
    """)

    # --- 4. CART Table ---
    # Stores books currently in a user's shopping cart.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (book_id) REFERENCES books (id)
        )
    """)

    # --- 5. WISHLIST Table ---
    # Stores books saved by a user for later purchase.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (book_id) REFERENCES books (id),
            UNIQUE (user_id, book_id)
        )
    """)

    # --- 6. ORDERS Table (Books Sold Summary) ---
    # Stores a summary record for each successful checkout.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            payment_method TEXT,
            status TEXT,
            subtotal REAL,
            shipping REAL,
            tax REAL,
            total REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # --- 7. ORDER_ITEMS Table (Books Sold Detail) ---
    # Stores the specific books and prices for each order.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id),
            FOREIGN KEY (book_id) REFERENCES books (id)
        )
    """)

    conn.commit()
    conn.close()


def add_sample_data(db_name=DB_NAME):
    """Inserts sample data into the tables for testing."""
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # Sample Admin User
    admin_password = generate_password_hash('adminpass')
    cursor.execute(
        "INSERT INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
        ('admin', 'admin@bookstore.com', admin_password, 1)
    )

    # Sample Regular User
    user_password = generate_password_hash('userpass')
    cursor.execute(
        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
        ('testuser', 'test@example.com', user_password)
    )

    # Sample Books
    sample_books = [
        ('The Silent Sea', 'Ava Chen', 'Fiction', 'A gripping tale of deep-sea exploration.', 15.99, 4.5, 12, 'silent_sea.jpg'),
        ('Code of the Cosmos', 'Dr. Lee', 'Science', 'Unraveling the universe’s most complex laws.', 25.50, 4.9, 5, 'cosmos_code.jpg'),
        ('Echoes of the Past', 'Elara Vance', 'History', 'A detailed look at ancient civilizations.', 12.00, 3.8, 20, 'echoes_past.jpg'),
        ('Python Master', 'K. Byte', 'Technology', 'A comprehensive guide to modern programming.', 30.00, 4.7, 8, 'python_master.jpg'),
    ]
    cursor.executemany(
        "INSERT INTO books (title, author, genre, description, price, rating, stock, image_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        sample_books
    )
    
    conn.commit()
    conn.close()

if __name__ == '__main__':
    # This runs the setup if you execute models.py directly
    init_db()
    add_sample_data()
    print(f"Database {DB_NAME} initialized and sample data added.")