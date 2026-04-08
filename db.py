from datetime import datetime

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DB_URL

engine = create_engine(
    DB_URL,
    echo=False,
    pool_recycle=280,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Entry(Base):
    __tablename__ = "entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_title = Column(Text, nullable=False)
    question_url = Column(String(2048), nullable=False)
    answer_text = Column(Text)
    answer_url = Column(String(2048))
    account_used = Column(String(255))
    status = Column(String(20), default="pending")  # pending / answered / posted / failed
    created_at = Column(DateTime, default=datetime.utcnow)
    posted_at = Column(DateTime)

    __table_args__ = (UniqueConstraint("question_url", name="uq_entry_url"),)


def init_db():
    Base.metadata.create_all(engine)


def get_session():
    return SessionLocal()
