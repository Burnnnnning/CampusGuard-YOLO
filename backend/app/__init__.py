"""
Flask 应用初始化
"""
from flask import Flask
from flask_cors import CORS
from .config import Config
from .models import db
from .routes import stream_bp, events_bp, system_bp
from .utils.my_custom_json_encoder import CustomJSONProvider


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(stream_bp, url_prefix='/stream')
    app.register_blueprint(events_bp, url_prefix='/events')
    app.register_blueprint(system_bp, url_prefix='/system')

    CORS(app)

    app.json = CustomJSONProvider(app)

    return app
