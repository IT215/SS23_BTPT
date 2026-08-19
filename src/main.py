from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src import model  # noqa: F401  # nạp các model để create_all tạo bảng
from src.database import Base, SessionLocal, engine
from src.exception import AppException
from src.middleware.auth_middleware import AuthMiddleware
from src.router import auth, exam, health, result
from src.seed import seed


def create_app() -> FastAPI:
    """Factory tạo ứng dụng — dễ test (tách app khỏi quá trình import)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Khởi động: tạo bảng nếu chưa có + nạp dữ liệu demo."""
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed(db)
        yield

    app = FastAPI(
        title="BT2 - RBAC Hệ thống thi trực tuyến",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Quy tắc LIFO: middleware khai báo SAU -> chạy TRƯỚC.
    # AuthMiddleware khai báo trước, CORSMiddleware sau -> CORS ở ngoài cùng,
    # xử lý preflight OPTIONS trước khi AuthMiddleware thấy request.
    app.add_middleware(AuthMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Đăng ký các router vào app
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(exam.router)
    app.include_router(result.router)

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """Bắt mọi lỗi nghiệp vụ -> trả JSON chuẩn, không lộ stack trace."""
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    return app


app = create_app()
