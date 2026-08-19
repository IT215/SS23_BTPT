from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from src.database import get_db
from src.schema.token import TokenResponse
from src.service import auth_service

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Đăng nhập -> trả JWT. Endpoint công khai (không có trong PROTECTED_ROUTES)."""
    return auth_service.login(db, username=form_data.username, password=form_data.password)
