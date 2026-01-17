"""
Setup script for Medication Adherence Platform
"""
import os
import subprocess
import sys


def setup_directories():
    """Create necessary directories"""
    directories = [
        "uploads/reports",
        "uploads/ids",
        "data/models",
        "data/training"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ Created directory: {directory}")


def setup_database():
    """Initialize database"""
    try:
        from app.db.init_db import init_db
        init_db()
        print("✓ Database initialized")
    except Exception as e:
        print(f"⚠ Database initialization failed: {e}")
        print("  You may need to set up the database manually")


def train_models():
    """Train ML models"""
    try:
        from app.ml.train import train_models
        print("Training ML models...")
        train_models()
        print("✓ ML models trained")
    except Exception as e:
        print(f"⚠ Model training failed: {e}")
        print("  You can train models later by running: python -m app.ml.train")


def main():
    """Main setup function"""
    print("=" * 50)
    print("Medication Adherence Platform - Setup")
    print("=" * 50)
    
    print("\n1. Creating directories...")
    setup_directories()
    
    print("\n2. Initializing database...")
    setup_database()
    
    print("\n3. Training ML models...")
    train_models()
    
    print("\n" + "=" * 50)
    print("Setup complete!")
    print("=" * 50)
    print("\nNext steps:")
    print("1. Create a .env file with your configuration")
    print("2. Start the backend: uvicorn app.main:app --reload")
    print("3. Start the frontend: streamlit run frontend/main.py")
    print("\nFor Docker deployment:")
    print("  docker-compose up -d")


if __name__ == "__main__":
    main()

