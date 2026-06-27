from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Boolean,
    ForeignKey, DateTime, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum

from db.database import Base


# ── Enums ──────────────────────────────────────────────────────────────────────

class DifficultyEnum(str, enum.Enum):
    easy   = "easy"
    medium = "medium"
    hard   = "hard"


class CorrectOptionEnum(str, enum.Enum):
    option_a = "option_a"
    option_b = "option_b"
    option_c = "option_c"
    option_d = "option_d"


class TestStatusEnum(str, enum.Enum):
    pending     = "pending"
    in_progress = "in_progress"
    completed   = "completed"


# ── Content tables ─────────────────────────────────────────────────────────────

class Chapter(Base):
    __tablename__ = "chapters"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    name       = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    topics = relationship("Topic", back_populates="chapter", cascade="all, delete-orphan")


class Topic(Base):
    __tablename__ = "topics"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    name       = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    chapter   = relationship("Chapter", back_populates="topics")
    questions = relationship("Question", back_populates="topic", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "questions"

    id             = Column(Integer, primary_key=True, autoincrement=True)
    topic_id       = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    text           = Column(Text, nullable=False)
    option_a       = Column(Text, nullable=False)
    option_b       = Column(Text, nullable=False)
    option_c       = Column(Text, nullable=False)
    option_d       = Column(Text, nullable=False)
    correct_option = Column(SAEnum(CorrectOptionEnum), nullable=False)
    difficulty     = Column(SAEnum(DifficultyEnum), default=DifficultyEnum.medium)
    created_at     = Column(DateTime, default=datetime.utcnow)

    topic     = relationship("Topic", back_populates="questions")
    responses = relationship("TestResponse", back_populates="question")


# ── Student ────────────────────────────────────────────────────────────────────

class Student(Base):
    __tablename__ = "students"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    name            = Column(String(255), nullable=False)
    roll_number     = Column(String(100), nullable=False, unique=True)
    hashed_password = Column(String(255), nullable=False)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime, default=datetime.utcnow)

    attempts = relationship("TestAttempt", back_populates="student", cascade="all, delete-orphan")


# ── Test tables ────────────────────────────────────────────────────────────────

class Test(Base):
    __tablename__ = "tests"

    id               = Column(Integer, primary_key=True, autoincrement=True)
    title            = Column(String(255), nullable=False)
    description      = Column(Text)
    duration_minutes = Column(Integer, default=30)
    created_at       = Column(DateTime, default=datetime.utcnow)

    questions = relationship("TestQuestion", back_populates="test", cascade="all, delete-orphan")
    attempts  = relationship("TestAttempt",  back_populates="test",  cascade="all, delete-orphan")


class TestQuestion(Base):
    """Ordered questions within a test."""
    __tablename__ = "test_questions"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    test_id     = Column(Integer, ForeignKey("tests.id",     ondelete="CASCADE"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    order       = Column(Integer, nullable=False)

    test     = relationship("Test",     back_populates="questions")
    question = relationship("Question")


class TestAttempt(Base):
    """One attempt by a student on a test."""
    __tablename__ = "test_attempts"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    student_id  = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    test_id     = Column(Integer, ForeignKey("tests.id",    ondelete="CASCADE"), nullable=False)
    status      = Column(SAEnum(TestStatusEnum), default=TestStatusEnum.pending)
    score       = Column(Integer)
    started_at  = Column(DateTime)
    finished_at = Column(DateTime)
    created_at  = Column(DateTime, default=datetime.utcnow)

    student   = relationship("Student",      back_populates="attempts")
    test      = relationship("Test",         back_populates="attempts")
    responses = relationship("TestResponse", back_populates="attempt", cascade="all, delete-orphan")


class TestResponse(Base):
    """A student's answer to one question within an attempt."""
    __tablename__ = "test_responses"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    attempt_id    = Column(Integer, ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False)
    question_id   = Column(Integer, ForeignKey("questions.id",     ondelete="CASCADE"), nullable=False)
    chosen_option = Column(SAEnum(CorrectOptionEnum), nullable=True)   # None = skipped
    is_correct    = Column(Boolean)
    is_skipped    = Column(Boolean, default=False)
    answered_at   = Column(DateTime, default=datetime.utcnow)

    attempt  = relationship("TestAttempt", back_populates="responses")
    question = relationship("Question",    back_populates="responses")