#!/usr/bin/env python3
"""
Herramienta de gestión estilo Django para PokerPath.
Uso: python manage.py [comando]

Comandos disponibles:
  migrate      - Ejecutar migraciones de base de datos
  reset-db     - Resetear base de datos completamente
  create-user  - Crear un nuevo usuario
  run          - Ejecutar servidor de desarrollo
  shell        - Abrir shell de Flask
"""

import sys
import os
import sqlite3
import hashlib
from datetime import datetime

# Agregar el directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from pokerpath.models import db, Player, Drill, PlayerAttempt, PlayerStats, AnalysisReport, DrillResponse, SimulatorGame, SimulatorOpponent, SimulatorHand
from pokerpath.config import Config


def create_app():
    """Crear la aplicación Flask."""
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    return app


def migrate():
    """Ejecutar migraciones de base de datos."""
    print("🚀 PokerPath - Sistema de Migraciones")
    print("=" * 50)
    
    app = create_app()
    with app.app_context():
        try:
            print("\n📦 Paso 1: Creando/actualizando tablas...")
            
            # Crear todas las tablas (no afecta las existentes)
            db.create_all()
            print("✅ Tablas base creadas/actualizadas")
            print("✅ Tablas del simulador creadas/actualizadas (SimulatorGame, SimulatorOpponent, SimulatorHand)")
            
            print("\n🔧 Paso 2: Agregando columnas faltantes...")
            
            # Conectar directamente para ALTER TABLE
            db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Migrar player_attempt
            cursor.execute('PRAGMA table_info(player_attempt)')
            attempt_columns = [col[1] for col in cursor.fetchall()]
            
            missing_attempt_cols = [
                ('effectiveness_percentage', 'FLOAT'),
                ('hand_strength', 'FLOAT')
            ]
            
            for col_name, col_type in missing_attempt_cols:
                if col_name not in attempt_columns:
                    print(f"  ➕ player_attempt.{col_name}")
                    cursor.execute(f'ALTER TABLE player_attempt ADD COLUMN {col_name} {col_type}')
                else:
                    print(f"  ✅ player_attempt.{col_name}")
            
            # Migrar player
            cursor.execute('PRAGMA table_info(player)')
            player_columns = [col[1] for col in cursor.fetchall()]
            
            missing_player_cols = [
                ('password_hash', 'VARCHAR(128)'),
                ('email', 'VARCHAR(120)'),
                ('created_at', 'DATETIME'),
                ('last_login', 'DATETIME')
            ]
            
            for col_name, col_type in missing_player_cols:
                if col_name not in player_columns:
                    print(f"  ➕ player.{col_name}")
                    cursor.execute(f'ALTER TABLE player ADD COLUMN {col_name} {col_type}')
                else:
                    print(f"  ✅ player.{col_name}")
            
            print("\n🔑 Paso 3: Configurando contraseñas...")
            
            # Configurar contraseñas para usuarios sin contraseña
            cursor.execute('SELECT id, username FROM player WHERE password_hash IS NULL OR password_hash = ""')
            users_without_pass = cursor.fetchall()
            
            if users_without_pass:
                for user_id, username in users_without_pass:
                    password_hash = hashlib.sha256(username.encode()).hexdigest()
                    now = datetime.now().isoformat()
                    
                    cursor.execute('''
                        UPDATE player 
                        SET password_hash = ?, created_at = ?, last_login = ?
                        WHERE id = ?
                    ''', (password_hash, now, now, user_id))
                    
                    print(f"  🔑 {username} (contraseña: {username})")
            else:
                print("  ✅ Todos los usuarios tienen contraseña")
            
            conn.commit()
            conn.close()
            
            print("\n📊 Paso 4: Verificando resultado...")
            
            # Contar registros
            total_players = Player.query.count()
            total_drills = Drill.query.count()
            total_attempts = PlayerAttempt.query.count()
            total_stats = PlayerStats.query.count()
            total_reports = AnalysisReport.query.count()
            total_cache = DrillResponse.query.count()
            
            print(f"  📈 Players: {total_players}")
            print(f"  📈 Drills: {total_drills}")
            print(f"  📈 Attempts: {total_attempts}")
            print(f"  📈 Stats: {total_stats}")
            print(f"  📈 IA reports: {total_reports}")
            print(f"  📈 Cache responses: {total_cache}")
            
            print("\n🎉 Migration completed successfully!")
            
        except Exception as e:
            print(f"\n❌ Error in migration: {e}")
            return False
    
    return True


def reset_db():
    """Reset completely the database."""
    print("⚠️  PokerPath - Reset de Base de Datos")
    print("=" * 50)
    
    response = input("\n¿Estás seguro? Esto eliminará TODOS los datos (y/n): ")
    if response.lower() != 'y':
        print("❌ Operation cancelled")
        return
    
    app = create_app()
    with app.app_context():
        try:
            db.drop_all()
            print("🗑️  Tables deleted")
            
            db.create_all()
            print("📦 Tables recreated")
            
            print("\n✅ Database reset successfully!")
            
        except Exception as e:
            print(f"\n❌ Error resetting DB: {e}")


def create_user():
    """Create a new user interactively."""
    print("👤 PokerPath - Crear Usuario")
    print("=" * 40)
    
    username = input("\nUsername: ").strip()
    if not username:
        print("❌ The username is required")
        return
    
    password = input("Password: ").strip()
    if not password:
        print("❌ The password is required")
        return
    
    email = input("Email (optional): ").strip()
    if not email:
        email = None
    
    app = create_app()
    with app.app_context():
        try:
            # Verify if the user exists
            existing = Player.query.filter_by(username=username).first()
            if existing:
                print(f"❌ The user '{username}' already exists")
                return
            
            # Create user
            new_player = Player(
                username=username,
                email=email
            )
            new_player.set_password(password)
            
            db.session.add(new_player)
            db.session.commit()
            
            print(f"\n✅ User '{username}' created successfully!")
            print(f"📧 Email: {email or 'No especificado'}")
            
        except Exception as e:
            print(f"\n❌ Error creating user: {e}")


def run_server():
    """Run the development server."""
    print("🚀 Iniciando servidor de desarrollo...")
    
    # Run migrations automatically
    if migrate():
        print("\n" + "=" * 50)
        os.system("python run.py")
    else:
        print("❌ Error in migrations. Cannot start the server.")


def shell():
    """Open interactive Flask shell."""
    app = create_app()
    with app.app_context():
        print("🐚 Interactive PokerPath shell")
        print("Variables disponibles: app, db, Player, Drill, PlayerAttempt, PlayerStats")
        
        import code
        code.interact(local={
            'app': app,
            'db': db,
            'Player': Player,
            'Drill': Drill,
            'PlayerAttempt': PlayerAttempt,
            'PlayerStats': PlayerStats,
            'AnalysisReport': AnalysisReport,
            'DrillResponse': DrillResponse
        })


def show_help():
    """Show help."""
    print(__doc__)
    print("\nExamples:")
    print("  python manage.py migrate      # Apply migrations")
    print("  python manage.py run          # Migrate + run server")
    print("  python manage.py create-user  # Create new user")
    print("  python manage.py reset-db     # ¡CUIDADO! Delete everything")
    print("  python manage.py shell        # Open interactive shell")
    print("  python manage.py help         # Show help")

def main():
    """Main function."""
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1]
    
    commands = {
        'migrate': migrate,
        'reset-db': reset_db,
        'create-user': create_user,
        'run': run_server,
        'shell': shell,
        'help': show_help,
        '--help': show_help,
        '-h': show_help,
    }
    
    if command in commands:
        commands[command]()
    else:
        print(f"❌ Unknown command: {command}")
        print(f"Available commands: {', '.join(commands.keys())}")
        print("Usa 'python manage.py help' para más información")


if __name__ == '__main__':
    main()
