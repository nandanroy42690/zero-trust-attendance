
from flask import Flask, jsonify

from app.config import Config
from app.routes.auth import auth_bp
from app.routes.attendance import attendance_bp
from app.database import init_database


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize PostgreSQL connection pool
    init_database(app)

    @app.route("/", methods=["GET"])
    def health_check():
        return jsonify({
            "system": "ZeroTrust Classroom Attendance API",
            "status": "running",
            "version": "1.0.0"
        }), 200

    app.register_blueprint(auth_bp)
    app.register_blueprint(attendance_bp)

    return app
