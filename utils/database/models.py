# utils/database/models.py
from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship

Base = declarative_base()


class Subscription(Base):
    __tablename__ = "subscription"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    link = Column(String(255), nullable=False)
    channel_id = Column(BigInteger, unique=True)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, unique=True)
    username = Column(String(32), nullable=True)
    full_name = Column(String(128), nullable=True)
    phone_number = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    last_active_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_active = Column(Boolean, default=True)
    is_premium = Column(Boolean, default=False)

    # Premium tarixini bog‘laymiz
    premium_history = relationship("PremiumHistory", back_populates="user")

    def __repr__(self):
        return f"User(id={self.id}, user_id={self.user_id}, username={self.username})"

    @property
    def formatted_created_at(self):
        return self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None

    @property
    def formatted_last_active(self):
        return self.last_active_at.strftime("%Y-%m-%d %H:%M:%S") if self.last_active_at else None


class PremiumHistory(Base):
    __tablename__ = "premium_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    action_type = Column(String(32))  # activate / deactivate
    expire_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User", back_populates="premium_history")



# Quiz table
class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)  # Matematika yoki English
    level = Column(String(50), nullable=False)   # easy, middle, difficult
    description = Column(String(500), nullable=True)

    questions = relationship("Question", back_populates="quiz", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"))
    text = Column(String(500), nullable=False)
    level = Column(String(50), nullable=False, default="easy")  # 👈 yangi ustun

    quiz = relationship("Quiz", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")

class Answer(Base):
    __tablename__ = "answers"
    id = Column(Integer, primary_key=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"))
    text = Column(String(500), nullable=False)
    is_correct = Column(Boolean, default=False)

    question = relationship("Question", back_populates="answers")


class UserAnswer(Base):
    __tablename__ = "user_answers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"))
    answer_id = Column(Integer, ForeignKey("answers.id", ondelete="CASCADE"))
    created_at = Column(DateTime, default=datetime.now)
    # ORM relationship
    user = relationship("User", backref="answers")
    question = relationship("Question", backref="user_answers")
    answer = relationship("Answer", backref="user_answers")