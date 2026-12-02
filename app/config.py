
import os
from pathlib import Path
from dotenv import load_dotenv

# Load the backend's .env file.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")

    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    FIREBASE_PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID")

    FIREBASE_SERVICE_ACCOUNT = os.environ.get(
        "FIREBASE_SERVICE_ACCOUNT",
        "secrets/firebase-service-account.json"
    )
    FIREBASE_SERVICE_ACCOUNT_JSON = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")

    SECURITY_LIBRARY_PATH = os.environ.get("SECURITY_LIBRARY_PATH")

    DATABASE_URL = os.environ.get("DATABASE_URL")
    DB_USER = os.environ.get("DB_USER")
    DB_PASSWORD = os.environ.get("DB_PASSWORD")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "5432")
    DB_NAME = os.environ.get("DB_NAME", "zero_trust_attendance_dev")
