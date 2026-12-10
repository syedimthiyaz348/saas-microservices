from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# 1. Create the main connection bridge to PostgreSQL (auth_db)
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
)

# 2. Create a session factory (gives each API request its own DB workspace)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Create the master blueprint class for your tables (models.py)
Base = declarative_base()

# 4. Dependency function: opens a DB session for a request and closes it after
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()