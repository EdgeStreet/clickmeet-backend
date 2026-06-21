from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Updated with your actual password: root0099
DATABASE_URL = "postgresql://postgres:root0099@localhost:5432/postgres"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency: Database session injector for API endpoints
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()