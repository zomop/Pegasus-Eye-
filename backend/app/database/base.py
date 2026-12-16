"""Database base module for Pegasus Eye.

Provides SQLAlchemy base and session management.
Compatible with SQLite for development and PostgreSQL for production.
"""

from __future__ import annotations

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from ...core.config import get_settings

settings = get_settings()

# Create engine
# SQLite for development, configurable via DATABASE_URL
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}
    if "sqlite" in settings.database_url else {},
    pool_pre_ping=True,
    pool_size=5,
    max_pool_size=10,
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create declarative base
Base = declarative_base()

# Metadata for reflection
metadata = MetaData()


def create_db_and_tables() -> None:
    """Create database tables if they don't exist.

    Uses Base.metadata.create_all to create all tables
    defined in the application's SQLAlchemy models.
    """
    Base.metadata.create_all(bind=engine)


def get_session():
    """Dependency to get database session.

    Yields:
        Database session object.
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()