from flask import Flask, render_template

from app.config import config
from app.extensions import db, migrate
from app.api.routes import api


def create_app(config_name="default"):
    """Application factory for RuralConnect6g"""
    
    app = Flask(__name__)
    
    app.config.from_object(
        config.get(config_name, config["default"])
    )
    
    db.init_app(app)
    migrate.init_app(app, db)
    
    #registers api blueprint
    app.register_blueprint(api, url_prefix="/api")
    
    #web interface
    @app.route("/")
    def index():
        return render_template("coverage_map.html")
    
    return app