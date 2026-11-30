
from app import create_app
from app.services.firebase_service import initialize_firebase


def test_firebase_admin_initializes():
    app = create_app()

    with app.app_context():
        firebase_app = initialize_firebase()

        assert firebase_app.project_id == app.config["FIREBASE_PROJECT_ID"]

        print("Firebase Admin initialized successfully.")
        print("Project ID:", firebase_app.project_id)
