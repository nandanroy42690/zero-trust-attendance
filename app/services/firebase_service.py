
from pathlib import Path
import json

import firebase_admin
from firebase_admin import auth, credentials
from flask import current_app


_firebase_app = None


def initialize_firebase():
    """Initialize Firebase Admin once for this backend process."""
    global _firebase_app

    if _firebase_app is not None:
        return _firebase_app

    project_id = current_app.config.get("FIREBASE_PROJECT_ID")
    service_account_json = current_app.config.get("FIREBASE_SERVICE_ACCOUNT_JSON")
    credential_setting = current_app.config.get("FIREBASE_SERVICE_ACCOUNT")

    if not project_id:
        raise RuntimeError("FIREBASE_PROJECT_ID is not configured.")

    try:
        _firebase_app = firebase_admin.get_app()
    except ValueError:
        if service_account_json:
            try:
                service_account_info = json.loads(service_account_json)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    "FIREBASE_SERVICE_ACCOUNT_JSON must contain valid JSON."
                ) from exc
            firebase_credential = credentials.Certificate(service_account_info)
        else:
            if not credential_setting:
                raise RuntimeError(
                    "Configure FIREBASE_SERVICE_ACCOUNT_JSON or FIREBASE_SERVICE_ACCOUNT."
                )

            credential_path = Path(credential_setting)
            if not credential_path.is_absolute():
                project_root = Path(__file__).resolve().parents[2]
                credential_path = project_root / credential_path

            if not credential_path.is_file():
                raise FileNotFoundError(
                    f"Firebase service-account file not found: {credential_path}"
                )
            firebase_credential = credentials.Certificate(str(credential_path))

        _firebase_app = firebase_admin.initialize_app(
            firebase_credential,
            options={"projectId": project_id}
        )

    return _firebase_app


def verify_firebase_token(id_token: str) -> dict:
    """Verify a Firebase ID token and return its decoded claims."""
    firebase_app = initialize_firebase()

    return auth.verify_id_token(
        id_token,
        app=firebase_app,
        check_revoked=True
    )
