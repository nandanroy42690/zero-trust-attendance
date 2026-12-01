"""Manually exercise teacher, student, and admin attendance permissions."""

import getpass
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env", override=True)


def sign_in(label):
    api_key = os.getenv("FIREBASE_WEB_API_KEY")
    if not api_key:
        raise RuntimeError("Firebase Web API key is missing from .env")

    email = input(f"{label} Firebase email: ").strip()
    password = getpass.getpass(f"{label} Firebase password: ")
    response = requests.post(
        "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
        params={"key": api_key},
        json={
            "email": email,
            "password": password,
            "returnSecureToken": True,
        },
        timeout=15,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Firebase sign-in failed for {label} (HTTP {response.status_code})")
    return response.json()["idToken"]


def require_status(response, expected, label):
    if response.status_code != expected:
        raise RuntimeError(
            f"{label}: expected HTTP {expected}, got {response.status_code}: "
            f"{response.get_json(silent=True)}"
        )


def main():
    teacher_token = sign_in("Teacher")
    student1_token = sign_in("Student 1")
    student2_token = sign_in("Student 2")
    admin_token = sign_in("Administrator")

    from app import create_app
    from app.services.firebase_service import verify_firebase_token

    app = create_app()
    with app.app_context():
        for token in (teacher_token, student1_token, student2_token, admin_token):
            verify_firebase_token(token)
    print("Firebase token verification: PASSED for teacher, both students, and admin")

    client = app.test_client()

    teacher_me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {teacher_token}"}
    )
    require_status(teacher_me, 200, "Teacher /auth/me")
    teacher_membership = next(
        (m for m in teacher_me.get_json()["memberships"] if m["role"] == "TEACHER"),
        None,
    )
    if teacher_membership is None:
        raise RuntimeError("The signed-in teacher has no active TEACHER membership")

    teacher_headers = {
        "Authorization": f"Bearer {teacher_token}",
        "X-Institution-Membership-ID": teacher_membership["id"],
    }
    courses_response = client.get("/attendance/courses", headers=teacher_headers)
    require_status(courses_response, 200, "Teacher course list")
    course = next(
        (c for c in courses_response.get_json()["courses"] if c["code"] == "DEMO-MATH-01"),
        None,
    )
    if course is None:
        raise RuntimeError("Teacher cannot see the seeded Demo Mathematics course")
    print("Teacher sees assigned Demo Mathematics course: PASSED")

    session_response = client.post(
        "/attendance/sessions",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "membership_id": teacher_membership["id"],
            "course_id": course["id"],
            "duration_minutes": 5,
        },
    )
    require_status(session_response, 201, "Teacher session creation")
    attendance_session = session_response.get_json()["session"]
    print("Teacher creates a five-minute attendance session: PASSED")

    student_me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {student1_token}"}
    )
    require_status(student_me, 200, "Student /auth/me")
    student_membership = next(
        (m for m in student_me.get_json()["memberships"] if m["role"] == "STUDENT"),
        None,
    )
    if student_membership is None:
        raise RuntimeError("The signed-in student has no active STUDENT membership")

    student_headers = {
        "Authorization": f"Bearer {student1_token}",
        "X-Institution-Membership-ID": student_membership["id"],
    }
    student_courses = client.get("/attendance/courses", headers=student_headers)
    require_status(student_courses, 200, "Student course list")
    if not any(c["id"] == course["id"] for c in student_courses.get_json()["courses"]):
        raise RuntimeError("Student cannot see the course they are enrolled in")
    print("Student sees enrolled Demo Mathematics course: PASSED")

    forbidden_session = client.post(
        "/attendance/sessions",
        headers={"Authorization": f"Bearer {student1_token}"},
        json={
            "membership_id": student_membership["id"],
            "course_id": course["id"],
            "duration_minutes": 5,
        },
    )
    require_status(forbidden_session, 403, "Student session creation denial")
    print("Student is denied session creation: PASSED")

    mark_body = {
        "membership_id": student_membership["id"],
        "session_id": attendance_session["id"],
        "code": attendance_session["code"],
        "device_id": "manual-integration-test-device",
    }
    mark_response = client.post(
        "/attendance/mark",
        headers={"Authorization": f"Bearer {student1_token}"},
        json=mark_body,
    )
    require_status(mark_response, 201, "Student attendance mark")
    print("Enrolled student marks attendance: PASSED")

    duplicate_response = client.post(
        "/attendance/mark",
        headers={"Authorization": f"Bearer {student1_token}"},
        json=mark_body,
    )
    require_status(duplicate_response, 409, "Duplicate attendance denial")
    print("Duplicate attendance is rejected: PASSED")

    student2_me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {student2_token}"}
    )
    require_status(student2_me, 200, "Student 2 /auth/me")
    student2_membership = next(
        (m for m in student2_me.get_json()["memberships"] if m["role"] == "STUDENT"),
        None,
    )
    if student2_membership is None:
        raise RuntimeError("Student 2 has no active STUDENT membership")

    student2_headers = {
        "Authorization": f"Bearer {student2_token}",
        "X-Institution-Membership-ID": student2_membership["id"],
    }
    student2_courses = client.get("/attendance/courses", headers=student2_headers)
    require_status(student2_courses, 200, "Student 2 course list")
    if not any(c["id"] == course["id"] for c in student2_courses.get_json()["courses"]):
        raise RuntimeError("Student 2 cannot see the course they are enrolled in")
    print("Student 2 sees enrolled Demo Mathematics course: PASSED")

    student2_mark = client.post(
        "/attendance/mark",
        headers={"Authorization": f"Bearer {student2_token}"},
        json={
            "membership_id": student2_membership["id"],
            "session_id": attendance_session["id"],
            "code": attendance_session["code"],
            "device_id": "manual-integration-test-device-2",
        },
    )
    require_status(student2_mark, 201, "Student 2 attendance mark")
    print("Student 2 marks attendance in the same session: PASSED")

    teacher_mark = client.post(
        "/attendance/mark",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "membership_id": teacher_membership["id"],
            "session_id": attendance_session["id"],
            "code": attendance_session["code"],
            "device_id": "manual-integration-test-device",
        },
    )
    require_status(teacher_mark, 403, "Teacher attendance-mark denial")
    print("Teacher is denied student attendance marking: PASSED")

    admin_me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {admin_token}"}
    )
    require_status(admin_me, 200, "Administrator /auth/me")
    admin_membership = next(
        (m for m in admin_me.get_json()["memberships"] if m["role"] == "ADMIN"),
        None,
    )
    if admin_membership is None:
        raise RuntimeError("The signed-in user has no active ADMIN membership")
    admin_headers = {
        "Authorization": f"Bearer {admin_token}",
        "X-Institution-Membership-ID": admin_membership["id"],
    }
    admin_courses = client.get("/attendance/courses", headers=admin_headers)
    require_status(admin_courses, 200, "Administrator course list")
    if not any(c["id"] == course["id"] for c in admin_courses.get_json()["courses"]):
        raise RuntimeError("Administrator cannot see the institution course")
    print("Administrator sees institution course: PASSED")

    admin_session = client.post(
        "/attendance/sessions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "membership_id": admin_membership["id"],
            "course_id": course["id"],
            "duration_minutes": 5,
        },
    )
    require_status(admin_session, 201, "Administrator session creation")
    print("Administrator can create an institution session: PASSED")

    print("\nAttendance role-flow checks all passed.")
    print("Firebase tokens and attendance code were not displayed.")


if __name__ == "__main__":
    main()
