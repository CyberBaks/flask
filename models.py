import atexit
import os
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, create_engine, func
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "postgres")

PG_DSN = (
    f"postgresql://"
    f"{POSTGRES_USER}:{POSTGRES_PASSWORD}@"
    f"{POSTGRES_HOST}:{POSTGRES_PORT}/"
    f"{POSTGRES_DB}"
)

engine = create_engine(PG_DSN, future=True)
Session = sessionmaker(bind=engine, future=True)


class Base(DeclarativeBase):
    pass


class Ad(Base):
    __tablename__ = "advertisements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), nullable=False
    )
    owner: Mapped[str] = mapped_column(String, nullable=False)

    @property
    def dict(self):
        created = (
            self.created_at.isoformat() + "Z" if self.created_at else None
        )
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "created_at": created,
            "owner": self.owner,
        }


def init_db():
    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError:
        raise


atexit.register(engine.dispose)
