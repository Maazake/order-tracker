from fastapi import HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

DATABASE_URL = settings.database_url
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


_readonly_engine = None


def get_readonly_db():
    global _readonly_engine

    if settings.readonly_database_url is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Questions about orders are not available right now",
        )

    if _readonly_engine is None:
        _readonly_engine = create_engine(
            settings.readonly_database_url.get_secret_value()
        )

    db = Session(_readonly_engine)
    try:
        yield db
    finally:
        db.close()
