"""Standalone seed script for APIx reference data and reproducible demonstration observations."""
import os
import sys

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

from app.database.session import Base, SessionLocal, engine
from app.services.seed import seed_initial_database


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_database(db, days_history=35)
        print("APIx database seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

