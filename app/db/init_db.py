"""
Initialize database and create tables
"""
from app.db.database import engine, Base
from app.db.models import *


def init_db():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully!")


if __name__ == "__main__":
    init_db()

