"""Seed dữ liệu mẫu: roles, users, ca thi, kết quả.

Chạy một lần lúc khởi động (lifespan) nếu chưa có dữ liệu.
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from src.model.exam import Exam
from src.model.result import Result
from src.model.role import Role
from src.model.user import User
from src.security import hash_password


def seed(db: Session) -> None:
    """Tạo dữ liệu demo nếu bảng roles đang rỗng."""
    if db.query(Role).count() > 0:
        return

    role_user = Role(role="user")
    role_admin = Role(role="admin")
    db.add_all([role_user, role_admin])
    db.commit()

    admin = User(
        username="admin",
        password=hash_password("admin123"),
        full_name="Quản trị viên",
        role_id=role_admin.id,
    )
    student01 = User(
        username="student01",
        password=hash_password("student123"),
        full_name="Sinh viên 01",
        role_id=role_user.id,
    )
    student02 = User(
        username="student02",
        password=hash_password("student123"),
        full_name="Sinh viên 02",
        role_id=role_user.id,
    )
    db.add_all([admin, student01, student02])
    db.commit()

    now = datetime.now()
    exam1 = Exam(title="Kiểm tra giữa kỳ IT215", subject="IT215", scheduled_at=now + timedelta(days=3), locked=False)
    exam2 = Exam(title="Kiểm tra cuối kỳ IT215", subject="IT215", scheduled_at=now + timedelta(days=30), locked=False)
    db.add_all([exam1, exam2])
    db.commit()

    db.add_all(
        [
            Result(user_id=student01.id, exam_id=exam1.id, score=8.5, submitted_at=now - timedelta(days=1)),
            Result(user_id=student02.id, exam_id=exam1.id, score=7.0, submitted_at=now - timedelta(days=1)),
            Result(user_id=student01.id, exam_id=exam2.id, score=9.0, submitted_at=now),
        ]
    )
    db.commit()
