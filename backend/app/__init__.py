"""Flask application factory for the Smart Resume Analyzer API."""
import logging

from flask import Flask
from flask_cors import CORS

from .config import Config
from .extensions import init_db
from .services import nlp_models
from .utils.errors import register_error_handlers


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if not app.config["SECRET_KEY"] or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("SECRET_KEY must be set (32+ characters) in backend/.env. See .env.example.")

    app.config["UPLOAD_DIR"].mkdir(parents=True, exist_ok=True)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    init_db(app)
    nlp_models.configure(app.config["USE_TRANSFORMERS"], app.config["EMBEDDING_MODEL"], app.config["SPACY_MODEL"])
    register_error_handlers(app)

    from .routes import admin, auth, dashboard, jd, jobs, resumes

    for module in (auth, resumes, jd, jobs, dashboard, admin):
        app.register_blueprint(module.bp)
    return app
