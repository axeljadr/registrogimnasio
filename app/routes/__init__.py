from flask import Flask
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    from app.routes.clientes import clientes_bp
    from app.routes.membresias import membresias_bp      # ← agregar

    app.register_blueprint(clientes_bp)
    app.register_blueprint(membresias_bp)                # ← agregar

    return app