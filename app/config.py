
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

    SECURITY_LIBRARY_PATH = os.environ.get("SECURITY_LIBRARY_PATH")
