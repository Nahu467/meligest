import mysql.connector
from config import DB_HOST, DB_USER, DB_PASS, DB_NAME

def conectar_db():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        charset="utf8mb4"
    )
