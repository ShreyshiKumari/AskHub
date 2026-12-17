from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from app.extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    from app import models  # noqa: F401
    from app.routes.auth import auth_bp
    from app.routes.questions import questions_bp
    from app.routes.answers import answers_bp
    from app.routes.votes import votes_bp
    from app.routes.ml import ml_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(questions_bp)
    app.register_blueprint(answers_bp)
    app.register_blueprint(votes_bp)
    app.register_blueprint(ml_bp)

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok", "service": "askhub-api"}), 200

    with app.app_context():
        db.create_all()

    return app
