"""Lớp bảo mật: JWT + Authentication (Tầng 1 - "bạn là ai?").

Chỉ lo việc tạo token và xác thực:
    create_access_token: tạo JWT chứa `sub` (id user) + `role` + `username`
    decode_token:        decode JWT -> CurrentUser (không cần query DB, stateless)
    get_current_user:    dependency đọc user đã được AuthMiddleware đặt vào request.state

Phân quyền (Tầng 2 - "được làm gì?") nằm ở:
    src/middleware/auth_middleware.py -> AuthMiddleware (chặn theo bảng PROTECTED_ROUTES)
    src/role_checker.py              -> RoleChecker (dependency xác nhận role tại endpoint)
"""
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import HTTPException, Request, status

# --- Cấu hình JWT ---
# SECRET_KEY phải đặt trong biến môi trường (.env) khi deploy — không được hardcode.
# Lưu ý: HS256 yêu cầu key >= 32 bytes (PyJWT sẽ cảnh báo nếu ngắn hơn).
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-thay-doi-truoc-khi-deploy-123456")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


@dataclass
class CurrentUser:
    """User hiện tại — role đọc TRỰC TIẾP từ token (không query DB)."""

    id: int
    username: str
    role: str


def hash_password(plain: str) -> str:
    """Băm mật khẩu bằng bcrypt trước khi lưu DB (không lưu plain text)."""
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def create_access_token(
    subject: str,
    role: str,
    username: str = "",
    expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES,
) -> str:
    """Tạo JWT: payload chứa `sub` (id user) + `role` + `username` + thời hạn `exp`.

    Vì role/username nằm trong token nên middleware không cần query DB.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {"sub": subject, "role": role, "username": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str | None) -> CurrentUser:
    """Tầng 1 (Authentication): decode token -> CurrentUser.

    Token thiếu / hết hạn / sai chữ ký / thiếu claim -> HTTP 401.
    Không tin client: role phải nằm trong chữ ký của server, không phải header do client tự đặt.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Không thể xác thực thông tin đăng nhập",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        role = payload.get("role")            # ⭐ role lấy từ token
        username = payload.get("username", "") or ""
    except (jwt.PyJWTError, TypeError, ValueError):
        # token hết hạn / sai chữ ký / thiếu sub -> lỗi chung chung (chống dò)
        raise credentials_exception

    return CurrentUser(id=user_id, username=username, role=role)


def get_current_user(request: Request) -> CurrentUser:
    """Dependency trả user hiện tại.

    AuthMiddleware đã decode token và đặt vào `request.state.current_user`.
    Nếu không có (gọi thẳng endpoint trong test) -> 401.
    """
    user = getattr(request.state, "current_user", None)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không thể xác thực thông tin đăng nhập",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
