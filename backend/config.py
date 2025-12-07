import os
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "")
DB_NAME = os.getenv("DB_NAME", "meli_ordenes")

CLIENT_ID = os.getenv("CLIENT_ID", "4433389462188770")
CLIENT_SECRET = os.getenv("CLIENT_SECRET", "ssd2jXCUkuvglBWqZSW8VAFlEs12caWB")
TOKEN_URL = "https://api.mercadolibre.com/oauth/token"
ML_API_BASE = "https://api.mercadolibre.com"

HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", 5000))
DEBUG = True

REFRESH_TOKENS_HOURS = int(os.getenv("REFRESH_TOKENS_HOURS", 5))
UPDATE_ITEMS_HOURS = int(os.getenv("UPDATE_ITEMS_HOURS", 12))
UPDATE_VISITS_HOURS = int(os.getenv("UPDATE_VISITS_HOURS", 24))

REVIVE_DEFAULT_DAYS_WITHOUT_VISITS = int(os.getenv("REVIVE_DAYS", 12))
REVIVE_DEFAULT_MAX_REPUBLISH = int(os.getenv("REVIVE_MAX", 3))
REVIVE_DEFAULT_DISCOUNT_PERCENT = int(os.getenv("REVIVE_DISCOUNT", 5))

REQUESTS_PER_MINUTE_PER_SELLER = int(os.getenv("RPM", 60))
BULK_CONCURRENCY = int(os.getenv("BULK_CONCURRENCY", 10))

BACKUP_FOLDER = os.getenv("BACKUP_FOLDER", r"C:\backups_meli")
KEEP_BACKUPS = int(os.getenv("KEEP_BACKUPS", 0))

ENABLE_API_LOGS = os.getenv("ENABLE_API_LOGS", "1") == "1"
