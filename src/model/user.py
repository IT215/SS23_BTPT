from sqlalchemy import ForeignKey, Integer, String

from src.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship

class User(Base):
    """Bảng users: mỗi user thuộc về đúng 1 role (quan hệ 1-N)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    # password lưu dạng hash (bcrypt), KHÔNG lưu plain text
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # KHÓA NGOẠI: bên "nhiều" (user) giữ cột FK trỏ tới bảng roles
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)

    # Bên "nhiều" khai relationship trỏ về 1 object Role
    role: Mapped["Role"] = relationship(back_populates="users")

    # Bên "một" (user) khai relationship dạng danh sách tới kết quả thi
    results: Mapped[list["Result"]] = relationship(back_populates="user")
