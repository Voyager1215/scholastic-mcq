"""
Creates all tables. Run before the app starts.

Usage:
    python db/init_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db.database import engine, Base
import models.models  # noqa: F401 — registers all models against Base


def init():
    Base.metadata.create_all(bind=engine)
    print("✓ All tables created.")


if __name__ == "__main__":
    init()