"""AuthMiddleware — "lá chắn" toàn cục của hệ thống (Authorization Middleware).

Vai trò trong phương án KẾT HỢP:
    1. Bỏ qua OPTIONS / CORS preflight  (Bẫy 2)
    2. Tìm route thực tế qua request.app.routes -> khớp ĐƯỜNG DẪN CÓ path param (Bẫy 1)
    3. Tra bảng PROTECTED_ROUTES:
       - Không có quy tắc -> endpoint công khai (VD /health), cho đi tiếp.
       - Có quy tắc -> phải có JWT hợp lệ (401 nếu sai/hết hạn).
    4. Kiểm tra role -> sai role trả 403 (chặn sớm, kể cả khi endpoint quên dependency — Bẫy 3).
    5. Đặt user đã xác thực vào request.state -> endpoint dùng cho quyền sở hữu (Bẫy 4).
"""
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Route

from src.security import CurrentUser, decode_token

# Bảng phân quyền tập trung: (method, pattern route) -> danh sách role được phép.
# Key dùng ĐÚNG pattern của FastAPI (có {exam_id}/{user_id}) chứ không phải URL thô,
# nên PATCH /admin/exams/10/lock vẫn khớp với ("PATCH", "/admin/exams/{exam_id}/lock").
PROTECTED_ROUTES: dict[tuple[str, str], list[str]] = {
    ("GET", "/exams"): ["user", "admin"],
    ("GET", "/users/me/results"): ["user", "admin"],
    ("GET", "/users/{user_id}/results"): ["user", "admin"],
    ("POST", "/admin/exams"): ["admin"],
    ("PATCH", "/admin/exams/{exam_id}/lock"): ["admin"],
    ("GET", "/admin/results"): ["admin"],
}

PUBLIC_ERROR_MESSAGE = "Bạn không có quyền truy cập tài nguyên này"


def _extract_token(request: Request) -> str | None:
    """Lấy token từ header `Authorization: Bearer <token>`."""
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return None


class AuthMiddleware(BaseHTTPMiddleware):
    """Middleware xác thực + phân quyền theo route."""

    async def dispatch(self, request: Request, call_next):
        # Bẫy 2: OPTIONS preflight của CORS không có JWT -> bỏ qua ngay.
        if request.method == "OPTIONS":
            return await call_next(request)

        route = self._match_route(request)
        # Bẫy 1: rule được tra bằng PATTERN route (có path param), không phải chuỗi URL.
        rule = PROTECTED_ROUTES.get((request.method, route.path)) if route else None

        # Endpoint công khai (VD /health) -> không cần đăng nhập.
        if rule is None:
            return await call_next(request)

        # Endpoint nhạy cảm -> bắt buộc JWT hợp lệ (401).
        try:
            user: CurrentUser = decode_token(_extract_token(request))
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=getattr(exc, "headers", None),
            )

        # Bẫy 3: chặn sai role NGAY tại middleware (dù endpoint có quên dependency).
        if user.role not in rule:
            return JSONResponse(
                status_code=403,
                content={"detail": PUBLIC_ERROR_MESSAGE},
            )

        # Đặt user vào state để endpoint kiểm tra quyền sở hữu (Bẫy 4).
        request.state.current_user = user
        return await call_next(request)

    @staticmethod
    def _iter_routes(router):
        """Duyệt tất cả Route thực tế (FastAPI gói include_router trong _IncludedRouter)."""
        for route in router.routes:
            if type(route).__name__ == "_IncludedRouter":
                nested = getattr(route, "original_router", None)
                if nested is not None:
                    yield from AuthMiddleware._iter_routes(nested)
            elif isinstance(route, Route):
                yield route

    @classmethod
    def _match_route(cls, request: Request) -> Route | None:
        """Tìm Route mà request sẽ rơi vào (dùng path_regex của chính FastAPI).

        Path regex của route đã được biên dịch từ pattern có path param,
        nên khớp đúng {exam_id} / {user_id} mà không phụ thuộc chuỗi URL.
        """
        for route in cls._iter_routes(request.app):
            methods = getattr(route, "methods", None)
            if methods and request.method not in methods:
                continue
            path_regex = getattr(route, "path_regex", None)
            if path_regex is None:
                continue
            if path_regex.match(request.url.path):
                return route
        return None
