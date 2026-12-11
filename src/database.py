from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# Database connection URL read from environment variable.
# Falls back to the Docker service name (participant-db) for local development.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@participant-db:5432/participant_modul"
)

# SQLAlchemy engine — manages the connection pool to the database.
engine = create_engine(DATABASE_URL)

# Session factory — creates new sessions for each request.
# autocommit=False: changes must be committed explicitly.
# autoflush=False: changes are not flushed to the database before queries automatically.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all ORM models.
# Each model that inherits from Base will be mapped to a database table.
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a database session per request.
    The session is always closed after the request, even if an error occurs.
    Used via dependency injection: db: Annotated[Session, Depends(get_db)]
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()