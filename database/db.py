import sqlite3
from config import DATABASE_PATH, BASE_DIR

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def initialize_database():
    schema_path = BASE_DIR / "database" / "schema.sql"
    schema = schema_path.read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.executescript(schema)
        connection.execute("INSERT OR IGNORE INTO users (id) VALUES (1)")
        connection.execute("INSERT OR IGNORE INTO search_preferences (id) VALUES (1)")
        connection.commit()
