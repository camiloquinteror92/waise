from flask import Flask
import json
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

from .config import Config
from .models import db
from .routes import main as main_blueprint

def create_app(config_class=Config):
    """
    Fábrica de la aplicación Flask.
    Crea y configura una instancia de la aplicación.
    """
    app = Flask(__name__)
    
    # Cargar la configuración desde el objeto Config
    app.config.from_object(config_class)
    
    # Inicializar extensiones
    db.init_app(app)
    
    # Agregar filtro personalizado para JSON
    @app.template_filter('from_json')
    def from_json_filter(json_string):
        """Convierte JSON string a objeto Python para usar en templates."""
        try:
            if json_string:
                return json.loads(json_string)
            return []
        except (json.JSONDecodeError, TypeError):
            return []
    
    # Registrar blueprints (conjuntos de rutas)
    app.register_blueprint(main_blueprint)
    
    # Crear las tablas de la base de datos si no existen
    with app.app_context():
        db.create_all()
        
    return app
