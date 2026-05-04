from flask import Flask, redirect, url_for
from config import Config
from datetime import datetime

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    from app.routes.clientes import clientes_bp
    from app.routes.membresias import membresias_bp
    from app.routes.asistencias import asistencias_bp
    from app.routes.ganancias import ganancias_bp
    
    app.register_blueprint(ganancias_bp)
    app.register_blueprint(clientes_bp)
    app.register_blueprint(membresias_bp)
    app.register_blueprint(asistencias_bp)

    @app.route('/')
    def index():
        return redirect(url_for('asistencias.lista')) 
    @app.context_processor
    def inject_today():
        return {'today': datetime.today().strftime('%Y-%m-%d')}

    return app