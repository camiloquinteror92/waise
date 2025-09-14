#!/usr/bin/env python3
"""
Script para ejecutar la aplicación PokerPath localmente.
Configura automáticamente las variables de entorno necesarias para desarrollo.
"""

import os
import sys
from pathlib import Path

# Agregar el directorio raíz al path
root_dir = Path(__file__).parent
sys.path.insert(0, str(root_dir))

def setup_development_env():
    """Configura las variables de entorno para desarrollo local."""

    # Variables de entorno para desarrollo
    env_vars = {
        'FLASK_ENV': 'development',
        'SECRET_KEY': 'poker-path-development-secret-key-2025-local',
        'DATABASE_URL': 'sqlite:///poker_path.db',
        # Mantener la API key existente si está configurada
        'GEMINI_API_KEY': os.environ.get('GEMINI_API_KEY', 'AIzaSyC14VOH4g_b2F1ykUCl8k93ovb0FWgV1OA')
    }

    # Configurar variables de entorno
    for key, value in env_vars.items():
        os.environ[key] = value

    print("🔧 Variables de entorno configuradas para desarrollo:")
    for key in env_vars:
        if 'SECRET' not in key.upper() and 'KEY' not in key.upper():
            print(f"   {key}: {os.environ[key]}")
        else:
            print(f"   {key}: [CONFIGURADO]")

def run_development_server():
    """Ejecuta el servidor de desarrollo Flask."""
    from pokerpath import create_app

    setup_development_env()

    print("\n🚀 Iniciando servidor de desarrollo...")
    print("📱 URL local: http://localhost:8080")
    print("⏹️  Presiona Ctrl+C para detener")

    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=8080)

if __name__ == '__main__':
    run_development_server()
