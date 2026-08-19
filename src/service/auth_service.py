"""Dịch vụ đăng nhập: xác minh user + cấp JWT."""
import bcrypt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.model.user import User
from src.security import create_access_token
from src.schema.token import TokenResponse


def login(db: Session, username: str, password: str) -> TokenResponse:
    """Tìm user theo username, kiểm tra mật khẩu (bcrypt), cấp JWT.

    Lỗi user/mật khẩu trả cùng 1 thông báo 401 (chống dò tài khoản).
    """
    user = db.query(User).filter(User.username == username).first()
    if user is None or not bcrypt.checkpw(password.encode(), user.password.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tài khoản hoặc mật khẩu",
        )

    role = user.role.role  # role lấy từ DB khi đăng nhập, sau đó "đóng dấu" vào token
    token = create_access_token(subject=str(user.id), role=role, username=user.username)
    return TokenResponse(access_token=token, role=role, username=user.username)
