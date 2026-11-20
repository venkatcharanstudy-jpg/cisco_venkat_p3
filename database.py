import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "admin",
    "password": "Admin123",
    "database": "cisco",
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    """Creates the employees table automatically if it does not already exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INT PRIMARY KEY,
            name VARCHAR(30) NOT NULL,
            age INT NOT NULL,
            salary FLOAT NOT NULL,
            desig VARCHAR(30) NOT NULL
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()