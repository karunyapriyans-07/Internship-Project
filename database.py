import sqlite3

DATABASE = "shelflife.db"


def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def create_tables():

    connection = get_db_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS purchased_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            product_name TEXT NOT NULL,
            store_name TEXT NOT NULL,
            category TEXT NOT NULL,

            price REAL NOT NULL,

            purchase_date TEXT NOT NULL,

            return_window_days INTEGER NOT NULL,

            warranty_months INTEGER NOT NULL,

            FOREIGN KEY (user_id)
            REFERENCES users(id)
            ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            item_id INTEGER NOT NULL,

            service_date TEXT NOT NULL,

            service_type TEXT NOT NULL,

            notes TEXT,

            FOREIGN KEY (item_id)
            REFERENCES purchased_items(id)
            ON DELETE CASCADE
        )
    """)


    connection.commit()

    connection.close()


if __name__ == "__main__":

    create_tables()

    print("Database and tables created successfully.")