"""
Flask 应用初始化
"""
from flask import Flask
from flask_cors import CORS
from .config import Config
from .models import db
from .routes import stream_bp, events_bp, system_bp, camera_bp
from .utils.my_custom_json_encoder import CustomJSONProvider


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(stream_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(system_bp)
    app.register_blueprint(camera_bp)

    CORS(app)

    app.json = CustomJSONProvider(app)

    return app
