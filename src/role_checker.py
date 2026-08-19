"""Role Checker (Authorization - Tầng 2).

RoleChecker kiểm tra role của user (lấy từ token) có nằm trong
danh sách role được phép hay không. Sai role -> 403.

Đây là lớp "phòng thủ theo chiều sâu": AuthMiddleware đã chặn role từ
bảng PROTECTED_ROUTES; dependency này xác nhận lại ngay tại endpoint.

Cách dùng trong endpoint:
    require_admin = RoleChecker("admin")

    @router.get("/admin")
    def admin_only(_admin: CurrentUser = Depends(require_admin)): ...

require_owner_or_admin: kiểm tra QUYỀN SỞ HỮU dữ liệu (Bẫy 4):
    - admin xem được của mọi người
    - user chỉ xem được của chính mình (user_id phải khớp token)
"""
from fastapi import Depends, HTTPException, status

from src.security import CurrentUser, get_current_user


class RoleChecker:
    """Chặn endpoint theo role — factory: mỗi instance là 1 lá chắn khác nhau."""

    def __init__(self, *allowed_roles: str):
        self.allowed_roles = allowed_roles

    def __call__(
        self,
        current_user: CurrentUser = Depends(get_current_user),  # tầng 1 chạy trước
    ) -> CurrentUser:
        # current_user.role là STRING đọc từ token, so sánh trực tiếp
        if current_user.role not in self.allowed_roles:
            # Trả thông báo chung chung, không lộ "role của bạn là gì"
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền truy cập tài nguyên này",
            )
        return current_user


require_admin = RoleChecker("admin")


def require_owner_or_admin(
    user_id: int,
    current_user: CurrentUser = Depends(get_current_user),
) -> int:
    """Bẫy 4: chặn user đổi ID trên URL (VD student01 gọi /users/student02/results).

    Admin xem được mọi người; user chỉ được xem đúng user_id của chính mình.
    """
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền xem kết quả của người dùng khác",
        )
    return user_id
