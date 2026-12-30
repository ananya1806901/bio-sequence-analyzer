
import sqlite3
import os

# Project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database location
DATABASE = os.environ.get(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "biosequence.db")
)


def get_db_connection():

    # Create database folder if required
    db_folder = os.path.dirname(DATABASE)

    if db_folder:
        os.makedirs(db_folder, exist_ok=True)

    # Connect to database
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    # Enable foreign key support
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def create_tables():

    conn = get_db_connection()

    try:
        # Users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Analysis history table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                dna TEXT NOT NULL,
                complementary TEXT,
                mrna TEXT,
                protein TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        conn.commit()

    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully!")
