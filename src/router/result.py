from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import get_db
from src.role_checker import require_admin, require_owner_or_admin
from src.schema.result import ResultResponse
from src.security import CurrentUser, get_current_user
from src.service import result_service

router = APIRouter(tags=["results"])


@router.get("/users/me/results", response_model=list[ResultResponse])
def my_results(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Kết quả của CHÍNH MÌNH — luôn lấy id từ token, không bao giờ tin "me" từ URL."""
    return result_service.get_results_for_user(db, current_user.id)


@router.get("/users/{user_id}/results", response_model=list[ResultResponse])
def user_results(
    user_id: int = Depends(require_owner_or_admin),  # Bẫy 4: kiểm tra quyền sở hữu
    db: Session = Depends(get_db),
):
    """Kết quả theo user_id — admin xem được mọi người, user chỉ xem được của mình."""
    return result_service.get_results_for_user(db, user_id)


@router.get("/admin/results", response_model=list[ResultResponse])
def all_results(
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    """Toàn bộ kết quả của mọi user — chỉ admin."""
    return result_service.get_all_results(db)
