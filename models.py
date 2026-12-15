
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime

from database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    description = Column(String(500), nullable=True)

    priority = Column(String(20), default="Medium")

    deadline = Column(DateTime, nullable=True)

    completed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    event_date = Column(DateTime, nullable=False)

    description = Column(String(500), nullable=True)

    status = Column(String(20), default="Pending")

    confirmed = Column(Boolean, default=False)
