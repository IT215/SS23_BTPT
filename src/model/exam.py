from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Exam(Base):
    """Bảng exams: một ca thi do admin tạo, có thể bị khóa (locked)."""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    results: Mapped[list["Result"]] = relationship(back_populates="exam")
