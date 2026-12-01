from unittest.mock import patch

from app import create_app
from app.services import firebase_service
from app.services import identity_service


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, rows):
        self.rows = rows
        self.closed = False
        self.statement = None
        self.parameters = None
        self.rolled_back = False

    def execute(self, statement, parameters):
        self.statement = str(statement)
        self.parameters = parameters
        return FakeResult(self.rows)

    def close(self):
        self.closed = True

    def rollback(self):
        self.rolled_back = True


def test_resolves_only_active_memberships_without_tenant_context():
    rows = [
        {
            "user_id": "user-1", "user_email": "person@example.com",
            "full_name": "Person", "account_status": "ACTIVE",
            "membership_id": "membership-1", "institution_id": "inst-1",
            "institution_name": "Alpha College", "role": "STUDENT",
        },
        {
            "user_id": "user-1", "user_email": "person@example.com",
            "full_name": "Person", "account_status": "ACTIVE",
            "membership_id": "membership-2", "institution_id": "inst-2",
            "institution_name": "Beta College", "role": "TEACHER",
        },
    ]
    session = FakeSession(rows)

    with patch.object(identity_service, "get_db_session", return_value=session):
        user, memberships = identity_service.resolve_firebase_user("firebase-uid")

    assert user == {"id": "user-1", "email": "person@example.com", "full_name": "Person"}
    assert [membership["institution_name"] for membership in memberships] == [
        "Alpha College", "Beta College"
    ]
    assert memberships[0]["role"] == "STUDENT"
    assert session.parameters == {"firebase_uid": "firebase-uid"}
    assert "set_config" not in session.statement.lower()
    assert "m.status = 'ACTIVE'" in session.statement
    assert "i.status = 'ACTIVE'" in session.statement
    assert session.closed


def test_no_matching_user_returns_none_and_closes_session():
    session = FakeSession([])
    with patch.object(identity_service, "get_db_session", return_value=session):
        assert identity_service.resolve_firebase_user("unknown") is None
    assert session.closed


def test_resolves_membership_only_for_active_firebase_user():
    rows = [{
        "membership_id": "membership-1", "institution_id": "inst-1",
        "institution_name": "Alpha College", "role": "STUDENT",
    }]
    session = FakeSession(rows)

    with patch.object(identity_service, "get_db_session", return_value=session):
        membership = identity_service.resolve_active_membership(
            "firebase-uid", "membership-1"
        )

    assert membership == {
        "id": "membership-1", "institution_id": "inst-1",
        "institution_name": "Alpha College", "role": "STUDENT",
    }
    assert session.parameters == {
        "firebase_uid": "firebase-uid", "membership_id": "membership-1",
    }
    assert "u.firebase_uid = :firebase_uid" in session.statement
    assert "m.status = 'ACTIVE'" in session.statement
    assert "i.status = 'ACTIVE'" in session.statement
    assert session.closed


def test_institution_selection_rejects_missing_membership_id():
    with patch("app.middleware.authentication.verify_firebase_token", return_value={"uid": "firebase-uid"}):
        response = create_app().test_client().post(
            "/auth/institution",
            headers={"Authorization": "Bearer test-token"},
            json={},
        )

    assert response.status_code == 400


def test_institution_selection_rejects_unowned_membership():
    with patch("app.middleware.authentication.verify_firebase_token", return_value={"uid": "firebase-uid"}), \
         patch("app.routes.auth.get_institution_profile", return_value=None):
        response = create_app().test_client().post(
            "/auth/institution",
            headers={"Authorization": "Bearer test-token"},
            json={"membership_id": "membership-other"},
        )

    assert response.status_code == 403


def test_institution_selection_reads_profile_in_rls_transaction():
    membership = {
        "id": "membership-1", "institution_id": "inst-1",
        "institution_name": "Alpha College", "role": "STUDENT",
    }
    membership_session = FakeSession([{
        "membership_id": membership["id"],
        "institution_id": membership["institution_id"],
        "institution_name": membership["institution_name"],
        "role": membership["role"],
    }])
    tenant_session = FakeSession([{"id": "inst-1", "name": "Alpha College"}])

    with patch("app.middleware.authentication.verify_firebase_token", return_value={"uid": "firebase-uid"}), \
         patch.object(identity_service, "get_db_session", return_value=membership_session), \
         patch("app.database.get_tenant_session", return_value=tenant_session) as get_tenant_session:
        response = create_app().test_client().post(
            "/auth/institution",
            headers={"Authorization": "Bearer test-token"},
            json={"membership_id": "membership-1"},
        )

    assert response.status_code == 200
    assert response.json == {
        "selected": True,
        "institution": {"id": "inst-1", "name": "Alpha College"},
        "membership": {"id": "membership-1", "role": "STUDENT"},
    }
    get_tenant_session.assert_called_once_with("inst-1")
    assert "FROM institutions" in tenant_session.statement
    assert tenant_session.parameters == {"institution_id": "inst-1"}
    assert tenant_session.rolled_back
    assert tenant_session.closed


def test_auth_me_returns_profile_and_active_memberships():
    app = create_app()
    app.config["TESTING"] = True
    user_and_memberships = (
        {"id": "user-1", "email": "person@example.com", "full_name": "Person"},
        [{"id": "membership-1", "institution_id": "inst-1",
          "institution_name": "Alpha College", "role": "STUDENT"}],
    )

    with patch("app.middleware.authentication.verify_firebase_token", return_value={"uid": "firebase-uid"}), \
         patch("app.routes.auth.resolve_firebase_user", return_value=user_and_memberships):
        response = app.test_client().get(
            "/auth/me", headers={"Authorization": "Bearer test-token"}
        )

    assert response.status_code == 200
    assert response.json["user"]["id"] == "user-1"
    assert response.json["memberships"] == user_and_memberships[1]
