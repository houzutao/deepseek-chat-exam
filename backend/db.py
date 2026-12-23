import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, ForeignKey, String, Text, JSON, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.dialects.mysql import LONGTEXT

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
data = Path(__file__).parent / "data"
data.mkdir(exist_ok=True)
engine = create_engine(
    os.getenv("DATABASE_URL") or f"sqlite:///{data.as_posix()}/deepseek_chat.db",
    pool_pre_ping=True,
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(160))
    version: Mapped[int] = mapped_column(default=0)


class Chat(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(100))


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("ix_history", "session_id", "id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE")
    )
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text().with_variant(LONGTEXT(), "mysql"))
    thinking: Mapped[str] = mapped_column(
        Text().with_variant(LONGTEXT(), "mysql"), default=""
    )
    sources: Mapped[list] = mapped_column(JSON, default=list)
    model: Mapped[str] = mapped_column(String(64), default="")


Base.metadata.create_all(engine)


def database():
    with Session(engine, expire_on_commit=False) as db:
        yield db
