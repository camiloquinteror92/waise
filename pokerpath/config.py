import os

# --- Configuración de la Aplicación Flask y Base de Datos ---
# Obtener la ruta absoluta del directorio del script para asegurar que la BBDD se crea en el lugar correcto.
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Clase de configuración base."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'poker-path-secret-key-super-secure-2024'

    # Configuración de base de datos con compatibilidad para PostgreSQL de Heroku
    database_url = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, '..', 'poker_path.db')

    # Heroku usa 'postgres://' pero SQLAlchemy necesita 'postgresql://'
    if database_url and database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    SQLALCHEMY_DATABASE_URI = database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Configuración de sesiones
    SESSION_COOKIE_SECURE = False  # True en producción con HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # --- Configuración de la API de Gemini ---
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent?key={GEMINI_API_KEY}" if GEMINI_API_KEY else None
