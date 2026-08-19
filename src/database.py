import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy_utils import create_database, database_exists

# URL kết nối database — mặc định MySQL, có thể ghi đè bằng biến môi trường
# (test dùng sqlite để chạy độc lập không cần MySQL).
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:23062007@localhost/megamart_db")

# Lưu ý: connect_args={"check_same_thread": False} CHỈ dùng cho SQLite.
# MySQL/PyMySQL không có tham số này -> để trống.
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    connect_args = {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class cho mọi model (bảng) khai báo trong folder model/."""


def get_db():
    """Dependency FastAPI: mỗi request lấy 1 session riêng, xong tự đóng."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if not database_exists(DATABASE_URL):
    create_database(DATABASE_URL)