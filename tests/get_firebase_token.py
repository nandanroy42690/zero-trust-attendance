import os
import sys
import getpass
from pathlib import Path

import requests
from dotenv import load_dotenv

# Add backend project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env", override=True)
api_key = os.getenv("FIREBASE_WEB_API_KEY")

if not api_key:
    raise RuntimeError("Firebase Web API key is missing.")

email = input("Testing account email: ")
password = getpass.getpass("Testing account password: ")

response = requests.post(
    "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
    params={"key": api_key},
    json={
        "email": email,
        "password": password,
        "returnSecureToken": True
    },
    timeout=15
)

if response.status_code != 200:
    print("Firebase login failed.")
    print("HTTP status:", response.status_code)
    print("Response:", response.json())
    raise SystemExit(1)

token = response.json()["idToken"]


from app import create_app
from app.services.firebase_service import verify_firebase_token

flask_app = create_app()

with flask_app.app_context():
    claims = verify_firebase_token(token)


print("\nFirebase login: PASSED")
print("Firebase Admin verification: PASSED")

# Test the actual protected Flask endpoint.
with flask_app.test_client() as client:
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    print("Flask /auth/me HTTP status:", response.status_code)

    assert response.status_code == 200, response.get_json()

    result = response.get_json()

    assert result["authenticated"] is True
    assert result["user"]["id"]
    assert result["user"]["email"] == claims.get("email")
    assert result["memberships"]

    print("Protected Flask endpoint: PASSED")
    print("Resolved PostgreSQL user:", result["user"]["id"])
    print("Authenticated email:", result["user"]["email"])

    membership_id = result["memberships"][0]["id"]
    selection_response = client.post(
        "/auth/institution",
        headers={"Authorization": f"Bearer {token}"},
        json={"membership_id": membership_id},
    )
    print("Flask /auth/institution HTTP status:", selection_response.status_code)
    assert selection_response.status_code == 200, selection_response.get_json()

    selection = selection_response.get_json()
    assert selection["selected"] is True
    assert selection["membership"]["id"] == membership_id
    assert selection["institution"]["id"] == result["memberships"][0]["institution_id"]

    print("Institution selection endpoint: PASSED")

    courses_response = client.get(
        "/attendance/courses",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Institution-Membership-ID": membership_id,
        },
    )
    print("Flask /attendance/courses HTTP status:", courses_response.status_code)
    assert courses_response.status_code == 200, courses_response.get_json()

    courses = courses_response.get_json()["courses"]
    assert any(course["code"] == "DEMO-MATH-01" for course in courses)
    print("Course visibility endpoint: PASSED")
    print("Visible courses:")
    for course in courses:
        print(f"- {course['name']} ({course['code']})")

print("\nAll real Firebase authentication tests passed.")
print("Token itself was not displayed.")
