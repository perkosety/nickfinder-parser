import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID", 30961664))
API_HASH = os.getenv("API_HASH", "67db2f3eca4e9c211917844a3b662238")

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

DB_FILE = os.path.join(DATA_DIR, "usernames.db")
SESSION_NAME = os.path.join(DATA_DIR, "session")
EXPORT_FILE = os.path.join(DATA_DIR, "free_usrnames.txt")

CHECK_DELAY = float(os.getenv("CHECK_DELAY", 3.0))
MAX_CHECKS = int(os.getenv("MAX_CHECKS", 5000))