from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_chat_message_image_columns()


def _ensure_chat_message_image_columns() -> None:
    with engine.begin() as connection:
        rows = connection.exec_driver_sql("PRAGMA table_info(chat_messages)").fetchall()
        columns = {row[1] for row in rows}
        if "image_url" not in columns:
            connection.exec_driver_sql("ALTER TABLE chat_messages ADD COLUMN image_url TEXT")
        if "annotated_image_url" not in columns:
            connection.exec_driver_sql("ALTER TABLE chat_messages ADD COLUMN annotated_image_url TEXT")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
