from sqlalchemy import text

from app.database import get_db_session


_ACTIVE_MEMBERSHIPS_SQL = text("""
    SELECT
        u.id AS user_id,
        u.email AS user_email,
        u.full_name,
        u.account_status,
        m.id AS membership_id,
        i.id AS institution_id,
        i.name AS institution_name,
        m.role
    FROM users AS u
    LEFT JOIN institution_memberships AS m
        ON m.user_id = u.id
       AND m.status = 'ACTIVE'
    LEFT JOIN institutions AS i
        ON i.id = m.institution_id
       AND i.status = 'ACTIVE'
    WHERE u.firebase_uid = :firebase_uid
      AND u.account_status = 'ACTIVE'
    ORDER BY i.name, i.id
""")

_SELECT_ACTIVE_MEMBERSHIP_SQL = text("""
    SELECT
        m.id AS membership_id,
        i.id AS institution_id,
        i.name AS institution_name,
        m.role
    FROM users AS u
    JOIN institution_memberships AS m
        ON m.user_id = u.id
       AND m.status = 'ACTIVE'
    JOIN institutions AS i
        ON i.id = m.institution_id
       AND i.status = 'ACTIVE'
    WHERE u.firebase_uid = :firebase_uid
      AND u.account_status = 'ACTIVE'
      AND m.id = :membership_id
""")

_INSTITUTION_PROFILE_SQL = text("""
    SELECT id, name
    FROM institutions
    WHERE id = :institution_id
      AND status = 'ACTIVE'
""")


def resolve_firebase_user(firebase_uid):
    """Resolve an active global user and their active institution memberships.

    These are bootstrap tables intentionally queried without tenant context.
    Tenant-scoped work must wait until the client selects a returned membership.
    """
    session = get_db_session()
    try:
        rows = session.execute(
            _ACTIVE_MEMBERSHIPS_SQL,
            {"firebase_uid": firebase_uid},
        ).mappings().all()
    finally:
        session.close()

    if not rows:
        return None

    first = rows[0]
    memberships = [
        {
            "id": str(row["membership_id"]),
            "institution_id": str(row["institution_id"]),
            "institution_name": row["institution_name"],
            "role": row["role"],
        }
        for row in rows
        if row["membership_id"] is not None and row["institution_id"] is not None
    ]

    return {
        "id": str(first["user_id"]),
        "email": first["user_email"],
        "full_name": first["full_name"],
    }, memberships


def resolve_active_membership(firebase_uid, membership_id):
    """Resolve a membership only when it belongs to the active Firebase user."""
    session = get_db_session()
    try:
        rows = session.execute(
            _SELECT_ACTIVE_MEMBERSHIP_SQL,
            {"firebase_uid": firebase_uid, "membership_id": membership_id},
        ).mappings().all()
    finally:
        session.close()

    if not rows:
        return None

    row = rows[0]
    return {
        "id": str(row["membership_id"]),
        "institution_id": str(row["institution_id"]),
        "institution_name": row["institution_name"],
        "role": row["role"],
    }


def get_institution_profile(firebase_uid, membership_id):
    """Read an institution profile in an RLS-scoped transaction."""
    membership = resolve_active_membership(firebase_uid, membership_id)
    if membership is None:
        return None

    from app.database import get_tenant_session

    session = get_tenant_session(membership["institution_id"])
    try:
        rows = session.execute(
            _INSTITUTION_PROFILE_SQL,
            {"institution_id": membership["institution_id"]},
        ).mappings().all()
        if not rows:
            return None

        row = rows[0]
        return {
            "id": str(row["id"]),
            "name": row["name"],
            "membership_id": membership["id"],
            "role": membership["role"],
        }
    finally:
        session.rollback()
        session.close()
