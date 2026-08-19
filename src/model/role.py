from sqlalchemy import Integer, String

from src.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Role(Base):
    """Bảng roles: 1 role có thể gán cho nhiều user (quan hệ 1-N)."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # String() phải có độ dài khi dùng MySQL (VARCHAR bắt buộc length)
    role: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    # Bên "một" khai relationship dạng danh sách (list)
    users: Mapped[list["User"]] = relationship(back_populates="role")
