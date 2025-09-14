#!/usr/bin/env python3
"""
Database initialization script for waise application.
"""
from pokerpath import create_app
from pokerpath.models import db

def init_database():
    """Initialize the database with required tables."""
    app = create_app()

    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("✅ Database initialized successfully!")

if __name__ == '__main__':
    init_database()
